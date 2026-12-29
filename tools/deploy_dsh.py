#!/usr/bin/env python3
"""Deploy the static pixel-art skills into ONE DSH project (project-local only).

Usage (run from this repository with uv):
  uv run --no-project python tools/deploy_dsh.py /path/to/your/project
  uv run --no-project python tools/deploy_dsh.py /path/to/your/project --skills generate2dsprite

What it does:
  1. Requires an explicit project path.  It refuses the user's home and global skill
     roots (~/.dsh, ~/.agents, $DSH_HOME, $AGENTS_HOME) so nothing is installed globally.
  2. Creates <project>/.dsh/venv with uv and installs this repository's runtime
     requirements (requirements.txt + requirements-codeart.txt) into that venv only.
     No global Python packages are touched.
  3. Copies the selected skills to <project>/.dsh/skills/<skill>, replacing an older
     copy after backing it up beside the skills folder.  The deployed Markdown files
     point their command examples at the project-local venv interpreter so the skills
     run inside the target project without activating anything.

DSH discovers project skills in <projectRoot>/.dsh/skills (nearest ancestor with .git,
or the current directory when there is no repository).  Passing a subdirectory of a
git repository is refused with the project root to use instead.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid

REPO = Path(__file__).resolve().parents[1]
SOURCE = REPO / "skills"
MANIFEST_NAME = ".agent-sprite-forge.deploy.json"
DEPLOY_SCHEMA = "agent-sprite-forge.dsh_deploy.v1"
SKIP_DIRS = frozenset({"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".git", "node_modules"})
SKIP_FILES = frozenset({"Thumbs.db", "desktop.ini"})
SKIP_SUFFIXES = frozenset({".pyc", ".pyo"})
DSH_SKILL_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
REQUIREMENT_FILES = ("requirements.txt", "requirements-codeart.txt")


class DeployError(Exception):
    """A request this script refuses; nothing was deployed."""


def ascii_text(value: object) -> str:
    return str(value).encode("ascii", "backslashreplace").decode("ascii")


def _local_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def shipped(relative: Path) -> bool:
    if any(part in SKIP_DIRS or part.startswith(".") for part in relative.parts[:-1]):
        return False
    name = relative.name
    return not (name.startswith(".") or name in SKIP_FILES or Path(name).suffix.lower() in SKIP_SUFFIXES)


def skill_files(folder: Path) -> dict[str, str]:
    return {
        (Path(folder.name) / path.relative_to(folder)).as_posix(): sha256_file(path)
        for path in sorted(folder.rglob("*"))
        if path.is_file() and shipped(path.relative_to(folder))
    }


def source_skills(wanted: list[str] | None) -> list[str]:
    available = sorted(p.name for p in SOURCE.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())
    if not available:
        raise DeployError(f"no skill folders with a SKILL.md in {SOURCE}")
    if wanted is None:
        return available
    unknown = sorted(set(wanted) - set(available))
    if unknown:
        raise DeployError(f"not a skill of this checkout: {', '.join(unknown)} (have {', '.join(available)})")
    return sorted(set(wanted))


def global_roots() -> list[Path]:
    home = Path.home().resolve()
    dsh_home = Path(os.environ.get("DSH_HOME") or home / ".dsh").expanduser().resolve()
    agents_home = Path(os.environ.get("AGENTS_HOME") or home / ".agents").expanduser().resolve()
    roots = {home, dsh_home, agents_home, dsh_home / "skills", agents_home / "skills"}
    roots.add(home / ".dsh")
    roots.add(home / ".agents")
    return sorted(roots)


def validate_project(raw: str) -> Path:
    project = Path(raw).expanduser()
    if not project.exists():
        raise DeployError(f"project path does not exist: {project}")
    project = project.resolve()
    if not project.is_dir():
        raise DeployError(f"project path is not a directory: {project}")
    home = Path.home().resolve()
    dsh_home = Path(os.environ.get("DSH_HOME") or home / ".dsh").expanduser().resolve()
    agents_home = Path(os.environ.get("AGENTS_HOME") or home / ".agents").expanduser().resolve()
    # Refuse the home directory itself and the global DSH / agent configuration trees,
    # but allow ordinary projects that happen to live under the home directory.
    if project == home:
        raise DeployError(
            f"refusing to deploy into a global/user directory ({home}); pass a project directory instead")
    for root in (dsh_home, agents_home):
        if project == root or project.is_relative_to(root):
            raise DeployError(
                f"refusing to deploy into a global/user directory ({root}); pass a project directory instead")
    git = shutil.which("git")
    if git:
        try:
            result = subprocess.run([git, "-C", str(project), "rev-parse", "--show-toplevel"],
                                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                                    timeout=10, stdin=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError):
            result = None
        if result is not None and result.returncode == 0 and result.stdout.strip():
            root = Path(result.stdout.strip()).resolve()
            if root != project:
                raise DeployError(
                    f"{project} is inside the git project {root}; DSH looks for .dsh/skills at the project root, "
                    f"so pass {root} instead")
    return project


def venv_python(venv: Path) -> Path:
    return venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def require_uv() -> str:
    uv = shutil.which("uv")
    if not uv:
        raise DeployError("uv is required but was not found on PATH")
    return uv


def run_uv(argv: list[str], *, cwd: Path) -> None:
    environment = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    result = subprocess.run(argv, cwd=cwd, env=environment, capture_output=True, text=True,
                            encoding="utf-8", errors="replace", check=False)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip().splitlines()
        raise DeployError(f"uv command failed ({result.returncode}): {' '.join(argv)}\n"
                          + "\n".join(detail[-8:]))


def install_environment(project: Path, uv: str, *, install_svg: bool) -> tuple[Path, Path]:
    venv = project / ".dsh" / "venv"
    python = venv_python(venv)
    run_uv([uv, "venv", "--clear", str(venv)], cwd=project)
    requirements = [REPO / name for name in REQUIREMENT_FILES if install_svg or name == "requirements.txt"]
    command = [uv, "pip", "install", "--python", str(python)]
    for requirement in requirements:
        command += ["-r", str(requirement)]
    run_uv(command, cwd=project)
    if not python.is_file():
        raise DeployError(f"uv reported success but the project venv interpreter is missing: {python}")
    return venv, python


def patch_command_examples(skill_dir: Path, python: Path) -> None:
    """Point the deployed command examples at the project-local venv interpreter."""
    replacement = f'"{python}" "<skill-dir>/'
    for path in sorted(skill_dir.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        updated = text.replace('python "<skill-dir>/', replacement)
        updated = updated.replace('python -m pip', f'"{python}" -m pip')
        if updated != text:
            path.write_text(updated, encoding="utf-8")


def deploy_skills(project: Path, skills: list[str], python: Path) -> dict:
    dest_root = project / ".dsh" / "skills"
    dest_root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup = project / ".dsh" / f"skills-backup-{stamp}"
    while os.path.lexists(backup):
        backup = project / ".dsh" / f"skills-backup-{stamp}-{uuid.uuid4().hex[:6]}"
    existing = [skill for skill in skills if os.path.lexists(dest_root / skill)]
    if existing:
        backup.mkdir(parents=True)
        for skill in existing:
            source_path = dest_root / skill
            if source_path.is_symlink():
                os.symlink(os.readlink(source_path), backup / skill)
            else:
                shutil.copytree(source_path, backup / skill, symlinks=True)
    stage = project / ".dsh" / f".skills-stage-{uuid.uuid4().hex[:8]}"
    stage.mkdir()
    swapped: list[str] = []
    try:
        for skill in skills:
            source_dir = SOURCE / skill
            target_dir = stage / skill
            shutil.copytree(source_dir, target_dir, symlinks=False,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", ".pytest_cache"))
            patch_command_examples(target_dir, python)
        old_dir = stage / ".old"
        old_dir.mkdir()
        for skill in skills:
            target = dest_root / skill
            if os.path.lexists(target):
                os.replace(target, old_dir / skill)
            swapped.append(skill)
            os.replace(stage / skill, target)
        files = []
        for skill in skills:
            for relative, digest in skill_files(dest_root / skill).items():
                files.append({"path": relative, "sha256": digest,
                              "bytes": (dest_root / relative).stat().st_size})
        manifest = {
            "schema": DEPLOY_SCHEMA,
            "tool": "deploy_dsh/1.0",
            "deployedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "project": str(project),
            "dest": str(dest_root),
            "venv": str(project / ".dsh" / "venv"),
            "python": str(python),
            "skills": skills,
            "files": files,
            "backup": str(backup) if existing else None,
        }
        temporary = dest_root / f".{MANIFEST_NAME}.{uuid.uuid4().hex[:8]}.tmp"
        temporary.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, dest_root / MANIFEST_NAME)
    except BaseException:
        for skill in reversed(swapped):
            target = dest_root / skill
            if os.path.lexists(target):
                if target.is_symlink():
                    os.unlink(target)
                else:
                    shutil.rmtree(target)
            old = stage / ".old" / skill
            if old.exists() or old.is_symlink():
                os.replace(old, target)
        if existing:
            shutil.rmtree(backup, ignore_errors=True)
        raise
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    return {"dest": str(dest_root), "skills": skills, "files": len(files),
            "backup": str(backup) if existing else None, "manifest": str(dest_root / MANIFEST_NAME)}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", help="target DSH project directory (required; never a global path)")
    parser.add_argument("--skills", help="comma list of skill names (default: every skill of the checkout)")
    parser.add_argument("--without-svg", action="store_true",
                        help="skip requirements-codeart.txt (resvg-py) in the project venv")
    return parser


def main(argv: list[str] | None = None) -> int:
    _local_utf8_stdio()
    args = build_parser().parse_args(argv)
    try:
        project = validate_project(args.project)
        skills = source_skills([s.strip() for s in args.skills.split(",") if s.strip()] if args.skills else None)
        for skill in skills:
            if not DSH_SKILL_NAME.match(skill):
                raise DeployError(f"skill name {skill!r} is not a valid DSH kebab-case name")
        uv = require_uv()
        venv, python = install_environment(project, uv, install_svg=not args.without_svg)
        deployed = deploy_skills(project, skills, python)
        summary = {
            "status": "deployed",
            "project": str(project),
            "dest": deployed["dest"],
            "venv": str(venv),
            "python": str(python),
            "skills": deployed["skills"],
            "files": deployed["files"],
            "backup": deployed["backup"],
            "manifest": deployed["manifest"],
        }
    except (DeployError, OSError) as error:
        print(f"error: {ascii_text(error)}", file=sys.stderr)
        return 1
    except Exception as error:  # noqa: BLE001 — no traceback for the user
        print(f"error: internal error ({type(error).__name__}: {ascii_text(error)})", file=sys.stderr)
        return 1
    print(json.dumps(summary, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
