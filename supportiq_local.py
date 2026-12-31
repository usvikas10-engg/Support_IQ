"""SupportIQ local launcher. No venv creation or system-wide package installation."""
import hashlib
import os
from pathlib import Path
import runpy
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory


def project_root():
    folder = Path(__file__).resolve().parent
    if folder.is_dir():
        if all((folder / part).is_file() for part in (
            "run.py", "backend/main.py", "backend/ml.py", "backend/requirements.txt",
            "backend/static/index.html", "backend/data/examples.txt"
        )):
            return folder
    raise SystemExit("Could not locate SupportIQ. Extract the entire project ZIP and try again.")


def prepare(folder):
    requirements = folder / "backend" / "requirements.txt"
    cache = folder / ".supportiq-local"
    cache.mkdir(exist_ok=True)
    ignore = cache / ".gitignore"
    if not ignore.exists():
        ignore.write_text("*\n", encoding="ascii")
    version = hashlib.sha256(requirements.read_bytes()).hexdigest()[:12]
    packages = cache / (sys.implementation.cache_tag + "-" + sysconfig.get_platform() + "-" + version)
    if packages.is_dir():
        return packages
    print("First run: installing SupportIQ packages locally. Keep this window open.", flush=True)
    pip = [sys.executable, "-I", "-m", "pip"]
    if subprocess.run(pip + ["--version"], capture_output=True).returncode:
        import ensurepip
        bundled = Path(ensurepip.__file__).parent / "_bundled"
        wheel = next(bundled.glob("pip-*.whl"), None)
        if not wheel:
            raise SystemExit("Python cannot find pip or its bundled copy. Check the Python installation.")
        pip = [sys.executable, "-I", "-c",
               "import sys,runpy; sys.path.insert(0,sys.argv.pop(1)); runpy.run_module('pip',run_name='__main__')", str(wheel)]
    with TemporaryDirectory(dir=cache) as temp:
        staged = Path(temp) / "libs"
        subprocess.run(pip + ["install", "--disable-pip-version-check", "--no-cache-dir",
                               "--only-binary=:all:", "--target", str(staged), "-r", str(requirements)], check=True)
        subprocess.run([sys.executable, "-I", "-S", "-c",
                        "import sys;sys.path.append(sys.argv[1]);import uvicorn,fastapi,sklearn,joblib,sqlite3",
                        str(staged)], check=True)
        staged.rename(packages)
    return packages


if __name__ == "__main__":
    root = project_root()
    print("SupportIQ | Python", sys.version.split()[0], "|", root, flush=True)
    os.chdir(root)
    try:
        libs = prepare(root)
    except subprocess.CalledProcessError as exc:
        raise SystemExit("Setup stopped. See the error above.") from exc
    sys.path.extend([str(libs), str(root)])
    if sys.argv[1:] == ["--test"]:
        import unittest
        suite = unittest.defaultTestLoader.discover(str(root / "tests"))
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        raise SystemExit(0 if result.wasSuccessful() else 1)
    runpy.run_path(str(root / "run.py"), run_name="__main__")
