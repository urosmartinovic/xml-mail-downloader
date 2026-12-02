from pathlib import Path
import PyInstaller.__main__

project_dir = Path(__file__).resolve().parent
script = project_dir / "app_web.py"
name = "XMLMailDownloader"

args = [
    "--onefile",
    "--name", name,
    "--noconsole",
    str(script),
]

PyInstaller.__main__.run(args)

dist = project_dir / "dist" / f"{name}.exe"
print("\nBuild gotovo!")
print("Exe:", dist if dist.exists() else "(pogledaj folder dist/)")