import json
import ssl
import imaplib
import email
from email.header import decode_header
import pathlib
import sys
from datetime import datetime
import xml.etree.ElementTree as ET
from pathlib import Path
import hashlib
import re

XML_CTYPES = {
    "application/xml",
    "text/xml",
    "application/rss+xml",
    "application/atom+xml",
}


def app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    try:
        return Path(__file__).resolve().parent
    except NameError:
        return Path.cwd()


def safe_filename(name: str, default: str = "file.xml") -> str:
    if not name:
        return default
    name = re.sub(r"[\x00-\x1f\x7f]+", " ", name)
    name = re.sub(r'[<>:"/\\|?*]+', "_", name)
    name = re.sub(r"\s+", " ", name).strip().strip(". ").strip()
    if len(name) > 150:
        name = name[:150].rstrip()
    return name or default


def imap_date(dt: datetime) -> str:
    return dt.strftime("%d-%b-%Y")


def imap_or_from(addresses):
    if not addresses:
        return None
    terms = [f'FROM "{a}"' for a in addresses]
    expr = terms[0]
    for t in terms[1:]:
        expr = f"OR {expr} {t}"
    return expr


def state_path() -> Path:
    return app_dir() / "downloaded.json"


def load_state() -> set:
    p = state_path()
    if p.exists():
        try:
            return set(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            return set()
    return set()


def save_state(state: set) -> None:
    state_path().write_text(json.dumps(sorted(state), ensure_ascii=False, indent=2), encoding="utf-8")


def file_key(msg, fname: str, content: bytes) -> str:
    mid = (msg.get("Message-ID") or "").strip()
    name = (fname or "no_name").strip().lower()
    h = hashlib.sha256(content).hexdigest()
    return f"{mid}|{name}|{h}"


def is_html_bytes(b: bytes) -> bool:
    if not b:
        return False
    s = b.lstrip().lower()
    return s.startswith(b"<!doctype html") or s.startswith(b"<html")


def try_parse_xml(b: bytes) -> bool:
    if not b or is_html_bytes(b):
        return False
    try:
        ET.fromstring(b)
        return True
    except Exception:
        return False


def dec(s):
    if not s:
        return ""
    parts = decode_header(s)
    out = ""
    for p, enc in parts:
        out += p.decode(enc or "utf-8", errors="ignore") if isinstance(p, bytes) else p
    return out


def ensure_unique(dest: pathlib.Path):
    i = 1
    orig = dest
    while dest.exists():
        dest = orig.with_name(f"{orig.stem} ({i}){orig.suffix}")
        i += 1
    return dest


def run_download(cfg: dict, log=print):
    base_dir = app_dir()
    save_root = pathlib.Path(cfg.get("SAVE_DIR", "xml"))
    downloaded = load_state()

    if not save_root.is_absolute():
        save_root = base_dir / save_root
    save_root.mkdir(parents=True, exist_ok=True)

    ONLY_UNSEEN = bool(cfg.get("ONLY_UNSEEN", True))
    MARK_SEEN = bool(cfg.get("MARK_SEEN", True))
    accounts = cfg.get("ACCOUNTS", [])

    if not accounts:
        log("Nema podešenih email naloga.")
        return

    ctx = ssl.create_default_context()
    total_saved = 0

    for acc in accounts:
        IMAP_HOST = acc.get("IMAP_HOST", "imap.gmail.com").strip()
        IMAP_USER = acc.get("IMAP_USER", "").strip()
        IMAP_PASS = acc.get("IMAP_PASS", "").strip()
        IMAP_FOLDER = acc.get("IMAP_FOLDER", "INBOX").strip() or "INBOX"

        if not IMAP_USER or not IMAP_PASS:
            log("Preskačem nalog: nedostaje email ili lozinka.")
            continue

        log(f"\n=== Nalog: {IMAP_USER} | Folder: {IMAP_FOLDER} ===")

        try:
            with imaplib.IMAP4_SSL(IMAP_HOST, 993, ssl_context=ctx) as M:
                try:
                    M.login(IMAP_USER, IMAP_PASS)
                except imaplib.IMAP4.error as err:
                    log(f"Greška pri prijavi ({IMAP_USER}): {err}")
                    continue

                typ, _ = M.select(IMAP_FOLDER)
                if typ != "OK":
                    log(f"Ne mogu da otvorim folder: {IMAP_FOLDER}")
                    continue

                from_date_str = cfg.get("FROM_DATE", "").strip()
                try:
                    from_dt = datetime.strptime(from_date_str, "%Y-%m-%d") if from_date_str else datetime.now()
                except ValueError:
                    log(f"Neispravan format datuma '{from_date_str}', koristim današnji datum.")
                    from_dt = datetime.now()

                since = imap_date(from_dt)
                allowed = [a.strip().lower() for a in acc.get("ALLOWED_SENDERS", []) if a.strip()]

                crit_parts = [f"SINCE {since}", "UNSEEN" if ONLY_UNSEEN else "ALL"]
                from_expr = imap_or_from(allowed)
                if from_expr:
                    crit_parts.append(from_expr)

                typ, data = M.search(None, " ".join(crit_parts))
                if typ != "OK":
                    log("Greška pri pretrazi poruka.")
                    continue

                ids = data[0].split()
                if not ids:
                    log("Nema novih poruka za preuzimanje.")
                    continue

                saved = 0
                for mid in ids:
                    typ, raw = M.fetch(mid, "(BODY.PEEK[])")
                    if typ != "OK" or not raw or raw[0] is None:
                        continue

                    msg = email.message_from_bytes(raw[0][1])
                    subj = dec(msg.get("Subject"))
                    from_ = dec(msg.get("From"))

                    if allowed and not any(a in from_.lower() for a in allowed):
                        continue

                    log(f"— Poruka: {subj} ({from_})")
                    msg_saved_count = 0
                    part_idx = 0

                    for part in msg.walk():
                        part_idx += 1
                        if part.is_multipart():
                            continue

                        ctype = (part.get_content_type() or "").lower()
                        fname = dec(part.get_filename()) or ""
                        content = part.get_payload(decode=True) or b""
                        if not content:
                            continue

                        target_name = None
                        if fname and fname.lower().endswith(".xml"):
                            target_name = safe_filename(fname, "file.xml")
                        elif fname and not fname.lower().endswith(".xml") and try_parse_xml(content):
                            target_name = safe_filename(fname, "file") + ".xml"
                        elif (not fname) and (ctype in XML_CTYPES) and try_parse_xml(content):
                            base = (subj or "message").strip()
                            safe = "".join(ch for ch in base if ch.isalnum() or ch in (" ", "_", "-")).strip()[:40] or "message"
                            target_name = f"{safe}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{part_idx}.xml"

                        if target_name:
                            k = file_key(msg, target_name, content)
                            if k in downloaded:
                                continue

                            dest = ensure_unique(save_root / target_name)
                            dest.write_bytes(content)

                            downloaded.add(k)
                            save_state(downloaded)
                            log(f"  ✔ Sačuvano: {dest.name}")
                            saved += 1
                            msg_saved_count += 1

                    if MARK_SEEN and msg_saved_count > 0:
                        M.store(mid, "+FLAGS", r"(\Seen)")

                log(f"Završeno za {IMAP_USER}: sačuvano {saved} fajlova.")
                total_saved += saved
        except Exception as e:
            log(f"Greška u konekciji ({IMAP_USER}): {e}")

    save_state(downloaded)
    log(f"\nGotovo! Ukupno sačuvano: {total_saved} XML fajlova u '{save_root.resolve()}'.")