import subprocess
import sys
from pathlib import Path

TASK_PREFIX = "XMLMailDownloader_Auto_"


def get_launch_command() -> tuple[str, str]:
    """Vraća (putanja_do_izvrsnog_fajla, argumenti) za Windows Task Scheduler."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"', "--auto"
    script_path = Path(__file__).resolve().parent / "app_web.py"
    return f'"{sys.executable}"', f'"{script_path}" --auto'


def sync_windows_tasks(enabled: bool, times: list[str]) -> tuple[bool, str]:
    """Briše stare zadatke aplikacije i kreira nove za izabrana vremena (npr. ['08:00', '17:00'])."""
    # 1. Obriši postojeće zadatke ove aplikacije
    try:
        res = subprocess.run(
            ["schtasks", "/Query", "/FO", "LIST"],
            capture_output=True,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        for line in res.stdout.splitlines():
            if "TaskName:" in line and TASK_PREFIX in line:
                task_name = line.split("TaskName:")[1].strip()
                subprocess.run(
                    ["schtasks", "/Delete", "/TN", task_name, "/F"],
                    capture_output=True,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
    except Exception as e:
        return False, f"Greška pri čišćenju starih zadataka: {e}"

    if not enabled or not times:
        return True, "Automatsko pokretanje je isključeno."

    exe_path, args = get_launch_command()
    created = []

    for t in times:
        t_clean = t.strip()
        if not t_clean:
            continue
        safe_id = t_clean.replace(":", "")
        task_name = f"{TASK_PREFIX}{safe_id}"
        tr_value = f"{exe_path} {args}".strip()

        cmd = [
            "schtasks",
            "/Create",
            "/SC", "DAILY",
            "/TN", task_name,
            "/TR", tr_value,
            "/ST", t_clean,
            "/F",
        ]
        res = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        if res.returncode != 0:
            err = res.stderr.strip() or res.stdout.strip()
            return False, f"Greška za {t_clean}: {err}"
        created.append(t_clean)

    return True, f"Zakazano automatsko pokretanje u: {', '.join(created)}"