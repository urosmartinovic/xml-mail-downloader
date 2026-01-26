
from pathlib import Path
import PyInstaller.__main__

project_dir = Path(__file__).resolve().parent
script = project_dir / "download_xml_from_config.py"  #ime glavne skripte
template = project_dir / "config_template.json"
name = "XMLMailDownloader"

if not template.exists():

    template.write_text(
        '{\n'
        '  "IMAP_HOST": "imap.gmail.com",\n'
        '  "IMAP_FOLDER": "INBOX",\n'
        '  "IMAP_USER": "vas_email@gmail.com",\n'
        '  "IMAP_PASS": "Vas_16_karakterni_APP_PASSWORD_bez_razmaka",\n'
        '  "SAVE_DIR": "XML_fajl",\n'
        '  "ONLY_UNSEEN": true,\n'
        '  "MARK_SEEN": true\n'
        '}\n',
        encoding="utf-8"
    )


args = [
    "--onefile",
    "--name", name,
    "--add-data", f"{template};.",

    "--noconsole",
    str(script),
]

PyInstaller.__main__.run(args)

dist = project_dir / "dist" / f"{name}.exe"
print("\nBuild gotovo!")
print("Exe:", dist if dist.exists() else "(pogledaj folder dist/)")