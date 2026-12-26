"""Optional, local-only integrated demo: built React + Django + SQLite."""
import argparse, os, sys, subprocess
from pathlib import Path
root = Path(__file__).resolve().parent
py = root / (".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python")
if not py.exists():
    py = Path(sys.executable)
env = dict(os.environ, DB_ENGINE="sqlite", DJANGO_SETTINGS_MODULE="config.preview_settings")
backend = root / "backend"
def manage(*args):
    subprocess.run([str(py), "manage.py", *args], cwd=backend, env=env, check=True)
if not (root / "frontend/dist/index.html").exists():
    subprocess.run(["npm.cmd" if os.name=="nt" else "npm", "run", "build"], cwd=root/"frontend", check=True)
manage("migrate", "--noinput")
if not (backend / ".demo-seeded").exists():
    manage("seed_demo")
    (backend / ".demo-seeded").touch()
parser = argparse.ArgumentParser()
parser.add_argument("--host", default="127.0.0.1")
parser.add_argument("--port", default=os.getenv("PORT", "5173"))
parser.add_argument("--strictPort", action="store_true")
args = parser.parse_args()
manage("runserver", f"{args.host}:{args.port}", "--noreload")
