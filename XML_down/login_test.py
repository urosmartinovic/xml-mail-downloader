import json
import ssl
import imaplib
from pathlib import Path

cfg_path = Path(__file__).resolve().parent / "config.json"
if not cfg_path.exists():
    print("Napravi config.json pre pokretanja testa.")
    exit(1)

cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
acc = cfg.get("ACCOUNTS", [cfg])[0]

server = acc.get("IMAP_HOST", "imap.gmail.com")
port = 993
context = ssl.create_default_context()

with imaplib.IMAP4_SSL(server, port, ssl_context=context) as mail:
    mail.login(acc["IMAP_USER"], acc["IMAP_PASS"])
    mail.select(acc.get("IMAP_FOLDER", "INBOX"))
    print(f"Uspešno povezivanje na {acc['IMAP_USER']}")