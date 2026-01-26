import json
import ssl
import imaplib
import email
from email.header import decode_header
import pathlib
import sys
from datetime import datetime
import xml.etree.ElementTree as ET
import shutil
from pathlib import Path
import hashlib
from datetime import date
import re


XML_CTYPES = {
    "application/xml",
    "text/xml",
    "application/rss+xml",
    "application/atom+xml",
}

def safe_filename(name: str, default: str = "file.xml") -> str:
    if not name:
        return default

    # kontrolni karakteri (\r, \n, \t, itd.)
    name = re.sub(r"[\x00-\x1f\x7f]+", " ", name)

    #zabranjeni znakovi
    name = re.sub(r'[<>:"/\\|?*]+', "_", name)

    # skupi razmake
    name = re.sub(r"\s+", " ", name).strip()

    #tačka/razma
    name = name.strip(". ").strip()

    #limit dužine
    if len(name) > 150:
        name = name[:150].rstrip()

    return name or default



def imap_date(dt: datetime) -> str:
    return dt.strftime("%d-%b-%Y")  # 25-Jan-2026


def imap_or_from(addresses):

    if not addresses:
        return None
    terms = [f'FROM "{a}"' for a in addresses]
    expr = terms[0]
    for t in terms[1:]:
        expr = f'OR {expr} {t}'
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
    """

    """
    mid = (msg.get("Message-ID") or "").strip()
    name = (fname or "no_name").strip().lower()
    h = hashlib.sha256(content).hexdigest()
    return f"{mid}|{name}|{h}"

def app_dir() -> Path:
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).parent
    try:
        return Path(__file__).resolve().parent
    except NameError:
        # fallback
        return Path.cwd()
def is_html_bytes(b: bytes) -> bool:
    if not b:
        return False
    s = b.lstrip().lower()
    # tipični HTML
    return s.startswith(b"<!doctype html") or s.startswith(b"<html")

def try_parse_xml(b: bytes) -> bool:
    if not b:
        return False
    # guard protiv html-a
    if is_html_bytes(b):
        return False

    try:
        ET.fromstring(b.decode("utf-8"))
        return True
    except Exception:
        return False


def load_config():
    base = app_dir()
    cfg_path = base / "config.json"
    if cfg_path.exists():
        with cfg_path.open("r", encoding="utf-8") as f:
            return json.load(f)

    # ako nema config.json
    tmpl = base / "config_template.json"
    if tmpl.exists():
        shutil.copy(tmpl, cfg_path)
        print("Prvi start: kreiran je config.json. Otvori ga i popuni svoje podatke.")
    else:
        print("Nema config.json. Napravi ga pored exe-a.")
    sys.exit(0)

def dec(s):
    if not s:
        return ""
    parts = decode_header(s)
    out = ""
    for p,enc in parts:
        out+=(p.decode(enc or "utf-8",errors="ignore")if isinstance(p,bytes)else p)
    return out


def ensure_unique(dest:pathlib.Path):
    i = 1
    orig = dest
    while dest.exists():
        dest = orig.with_name(f"{orig.stem} ({i}){orig.suffix}")
        i+=1
    return dest

def looks_like_xml_bytes(b: bytes) -> bool:

    if not b:
        return False
    s = b.lstrip()
    if not (s.startswith(b'<?xml') or s.startswith(b'<')):
        return False
    try:
        ET.fromstring(b.decode('utf-8', errors='replace'))
        return True
    except Exception:
        return False




def main():
    cfg = load_config()
    base_dir = app_dir()  # <— radi i u .exe i u .py

    save_root = pathlib.Path(cfg.get("SAVE_DIR", "./xml-downloads"))
    downloaded = load_state()

    if not save_root.is_absolute():
        save_root = base_dir / save_root
    save_root.mkdir(parents=True, exist_ok=True)

    # --- IMAP podešavanja ---

    ONLY_UNSEEN = bool(cfg.get("ONLY_UNSEEN", True))
    MARK_SEEN = bool(cfg.get("MARK_SEEN", True))

    accounts = cfg.get("ACCOUNTS")
    if not accounts:
        # fallback (jedan nalog)
        accounts = [{
            "IMAP_HOST": cfg.get("IMAP_HOST", "imap.gmail.com"),
            "IMAP_USER": cfg.get("IMAP_USER", "<EMAIL>"),
            "IMAP_PASS": cfg.get("IMAP_PASS", "<PASSWORD>"),
            "IMAP_FOLDER": cfg.get("IMAP_FOLDER", "INBOX")
        }]

    # --- konekcija ---
    ctx = ssl.create_default_context()
    for acc in accounts:
        IMAP_HOST = acc.get("IMAP_HOST", "imap.gmail.com")
        IMAP_USER = acc.get("IMAP_USER", "")
        IMAP_PASS = acc.get("IMAP_PASS", "")
        IMAP_FOLDER = acc.get("IMAP_FOLDER", "INBOX")

        if not IMAP_USER or not IMAP_PASS:
            print("Preskacem nalog: fali IMAP_USER/IMAP_PASS")
            continue

        print(f"\n=== Nalog: {IMAP_USER} | Folder: {IMAP_FOLDER} ===")

        with imaplib.IMAP4_SSL(IMAP_HOST, 993, ssl_context=ctx) as M:
            try:
                M.login(IMAP_USER, IMAP_PASS)
            except imaplib.IMAP4.error as err:
                print("Login failed", IMAP_USER, err)
                continue

            typ, _ = M.select(IMAP_FOLDER)
            if typ != "OK":
                print("Ne mogu da selektujem folder:", IMAP_FOLDER)
                continue


            from_date_str = cfg.get("FROM_DATE", "").strip()

            if from_date_str:
                from_dt = datetime.strptime(from_date_str, "%Y-%m-%d")
            else:
                from_dt = datetime.now()

            since = imap_date(from_dt)

            crit_parts = []
            crit_parts.append(f"SINCE {since}")
            crit_parts.append("UNSEEN" if ONLY_UNSEEN else "ALL")

            search_crit = " ".join(crit_parts)
            typ, data = M.search(None, search_crit)

            if typ != "OK":
                print("Greška pri pretrazi poruka")
                continue  # <-- ne return

            ids = data[0].split()
            if not ids:
                print("Nema poruka za preuzimanje")
                continue  # <-- ne return

            saved = 0
            for mid in ids:
                typ, raw = M.fetch(mid, "(RFC822)")
                if typ != "OK" or not raw or raw[0] is None:
                    continue

                msg = email.message_from_bytes(raw[0][1])
                subj = dec(msg.get("Subject"))
                from_ = dec(msg.get("From"))
                print("— Poruka — From:", from_, "| Subject:", subj)

                allowed = [a.strip().lower() for a in acc.get("ALLOWED_SENDERS", []) if a.strip()]
                if allowed:
                    from_lower = from_.lower()
                    if not any(a in from_lower for a in allowed):
                        continue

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

                    if fname and fname.lower().endswith(".xml"):
                        safe_name = safe_filename(fname, "file.xml")
                        k = file_key(msg, safe_name, content)
                        if k in downloaded:
                            continue

                        dest = ensure_unique(save_root / safe_name)
                        with open(dest, "wb") as f:
                            f.write(content)

                        downloaded.add(k)
                        save_state(downloaded)
                        print(f"Saved: {dest.resolve()}  [fname]")
                        saved += 1
                        continue

                    if fname and not fname.lower().endswith(".xml") and try_parse_xml(content):
                        safe_name = safe_filename(fname, "file") + ".xml"
                        k = file_key(msg, safe_name, content)
                        if k in downloaded:
                            continue

                        dest = ensure_unique(save_root / safe_name)
                        with open(dest, "wb") as f:
                            f.write(content)

                        downloaded.add(k)
                        save_state(downloaded)
                        print(f"Saved: {dest.resolve()}  [no-ext xml]")
                        saved += 1
                        continue

                    if (not fname) and (ctype in XML_CTYPES) and try_parse_xml(content):
                        base = (subj or "message").strip()
                        safe = "".join(ch for ch in base if ch.isalnum() or ch in (" ", "_", "-")).strip()[
                               :40] or "message"
                        genname = f"{safe}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{part_idx}.xml"

                        k = file_key(msg, genname, content)
                        if k in downloaded:
                            continue

                        dest = ensure_unique(save_root / genname)
                        with open(dest, "wb") as f:
                            f.write(content)

                        downloaded.add(k)
                        save_state(downloaded)
                        print(f"Saved: {dest.resolve()}  [ctype={ctype}]")
                        saved += 1
                        continue

                if MARK_SEEN:
                    M.store(mid, "+FLAGS", r"(\Seen)")

            print(f"Kraj. Sačuvano {saved} .xml fajlova u {save_root.resolve()}")
            save_state(downloaded)



if __name__ == "__main__":
    main()

