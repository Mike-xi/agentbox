#!/usr/bin/env python3
"""build-agensi-zip.py — sync readable AgentBox files into the self-contained
Agensi skill package, run validation checks, and build the upload zip.

Usage:
  python3 scripts/build-agensi-zip.py [output_zip_path]
"""
import os
import py_compile
import shutil
import stat
import subprocess
import sys
import time
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILL_ROOT = REPO / "skills" / "agentbox-server-setup"
DEFAULT_OUT = Path.home() / "work" / "agentbox-agensi-upload" / "agentbox-server-setup.zip"

BIN_COMMANDS = [
    "agentbox",
    "agent-runner",
    "agent-sync",
    "boxcheck",
    "boxlive",
    "btw",
    "heavy",
    "waitfor",
]


def sync_files() -> None:
    (SKILL_ROOT / "scripts" / "bin").mkdir(parents=True, exist_ok=True)
    (SKILL_ROOT / "assets" / "systemd").mkdir(parents=True, exist_ok=True)
    (SKILL_ROOT / "assets" / "workspace" / "memory").mkdir(parents=True, exist_ok=True)

    shutil.copy2(REPO / "LICENSE", SKILL_ROOT / "LICENSE")
    shutil.copy2(REPO / "scripts" / "privacy-audit.py", SKILL_ROOT / "scripts" / "privacy-audit.py")
    os.chmod(SKILL_ROOT / "scripts" / "privacy-audit.py", 0o755)

    for cmd in BIN_COMMANDS:
        dst = SKILL_ROOT / "scripts" / "bin" / cmd
        shutil.copy2(REPO / "bin" / cmd, dst)
        os.chmod(dst, 0o755)

    os.chmod(SKILL_ROOT / "scripts" / "install.sh", 0o755)

    shutil.copy2(REPO / "config.example.toml", SKILL_ROOT / "assets" / "config.example.toml")
    for unit in sorted((REPO / "examples" / "systemd").iterdir()):
        if unit.is_file():
            shutil.copy2(unit, SKILL_ROOT / "assets" / "systemd" / unit.name)

    shutil.copy2(REPO / "examples" / "workspace" / "AGENTS.md", SKILL_ROOT / "assets" / "workspace" / "AGENTS.md")
    shutil.copy2(
        REPO / "examples" / "workspace" / "memory" / "MEMORY.md",
        SKILL_ROOT / "assets" / "workspace" / "memory" / "MEMORY.md",
    )

    for pc in SKILL_ROOT.rglob("__pycache__"):
        shutil.rmtree(pc)


def validate_package() -> None:
    # 1. Privacy & secret scan
    r = subprocess.run(
        [sys.executable, str(SKILL_ROOT / "scripts" / "privacy-audit.py"), str(SKILL_ROOT)],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        raise SystemExit(f"privacy-audit failed:\n{r.stdout}\n{r.stderr}")

    # 2. Syntax checks for bundled scripts
    for sh in [SKILL_ROOT / "scripts" / "install.sh", SKILL_ROOT / "scripts" / "bin" / "heavy"]:
        r = subprocess.run(["bash", "-n", str(sh)], capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit(f"bash syntax error in {sh}:\n{r.stderr}")

    for py in list((SKILL_ROOT / "scripts" / "bin").iterdir()) + [SKILL_ROOT / "scripts" / "privacy-audit.py"]:
        first = py.read_text(encoding="utf-8").splitlines()[0]
        if "python" in first:
            py_compile.compile(str(py), doraise=True)

    for pc in SKILL_ROOT.rglob("__pycache__"):
        shutil.rmtree(pc)

    # 3. Verify all text, no git clone, no cache/binary artifacts
    for p in sorted(SKILL_ROOT.rglob("*")):
        if not p.is_file():
            continue
        raw = p.read_bytes()
        if b"\x00" in raw[:4096]:
            raise SystemExit(f"Binary file not allowed in skill package: {p}")
        if "__pycache__" in p.parts or p.suffix == ".pyc":
            raise SystemExit(f"Cache file not allowed in skill package: {p}")
        txt = raw.decode("utf-8")
        if "git clone" in txt:
            raise SystemExit(f"External git clone found in {p}")


def build_zip(out_zip: Path) -> None:
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    skills_parent = SKILL_ROOT.parent
    file_count = 0
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in sorted(SKILL_ROOT.rglob("*")):
            if p.is_dir() or "__pycache__" in p.parts or p.suffix == ".pyc":
                continue
            arcname = p.relative_to(skills_parent).as_posix()
            st = p.stat()
            t = time.localtime(st.st_mtime)
            dt = (max(1980, t.tm_year), t.tm_mon, t.tm_mday, t.tm_hour, t.tm_min, t.tm_sec)
            zi = zipfile.ZipInfo(arcname, date_time=dt)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = (stat.S_IMODE(st.st_mode) | stat.S_IFREG) << 16
            zf.writestr(zi, p.read_bytes())
            file_count += 1
    print(f"Built {out_zip} ({file_count} readable files, {out_zip.stat().st_size:,} bytes)")


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    out_zip = Path(argv[0]).expanduser().resolve() if argv else DEFAULT_OUT
    sync_files()
    validate_package()
    build_zip(out_zip)
    return 0


if __name__ == "__main__":
    sys.exit(main())
