"""Tests for tools/deploy_dsh.py: project-local DSH deployment with uv."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys

import pytest

from forge_testutils import REPO_ROOT, run_cli

SCRIPT = REPO_ROOT / "tools" / "deploy_dsh.py"

pytestmark = pytest.mark.skipif(os.name == "nt", reason="the fake uv shim is POSIX-only")


FAKE_UV = """#!{python}
import json
import os
import sys
from pathlib import Path

args = sys.argv[1:]
log = os.environ.get("FAKE_UV_LOG")
if log:
    with open(log, "a", encoding="utf-8") as stream:
        stream.write(json.dumps(args) + "\\n")
if args and args[0] == "venv":
    target = Path(args[-1])
    python = target / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    python.parent.mkdir(parents=True, exist_ok=True)
    python.write_text("#!/bin/sh\\nexit 0\\n", encoding="utf-8")
    python.chmod(0o755)
elif args and args[0] == "pip":
    if "--python" in args:
        python = Path(args[args.index("--python") + 1])
        if not python.is_file():
            sys.exit("fake uv: venv interpreter is missing")
raise SystemExit(0)
"""


def fake_uv(tmp_path: Path) -> tuple[Path, Path]:
    bin_dir = tmp_path / "fake-bin"
    bin_dir.mkdir()
    uv = bin_dir / "uv"
    uv.write_text(FAKE_UV.format(python=sys.executable), encoding="utf-8")
    uv.chmod(uv.stat().st_mode | stat.S_IXUSR)
    log = tmp_path / "uv-calls.jsonl"
    return bin_dir, log


def deploy_env(bin_dir: Path, log: Path, home: Path) -> dict[str, str]:
    return {
        "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
        "FAKE_UV_LOG": str(log),
        "HOME": str(home),
        "DSH_HOME": "",
        "AGENTS_HOME": "",
    }


def calls(log: Path) -> list[list[str]]:
    if not log.exists():
        return []
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_project_path_is_required():
    result = run_cli([SCRIPT])
    assert result.returncode == 2 and "usage:" in result.stderr
    assert "project" in result.stderr


def test_global_paths_are_refused(tmp_path):
    bin_dir, log = fake_uv(tmp_path)
    home = tmp_path / "home"
    home.mkdir()
    for target in (home, home / ".dsh", home / ".agents"):
        target.mkdir(exist_ok=True)
        result = run_cli([SCRIPT, target], env=deploy_env(bin_dir, log, home))
        assert result.returncode == 1
        assert "refusing to deploy" in result.stderr
        assert calls(log) == []
    assert not (home / ".dsh" / "skills").exists()


def test_a_project_under_the_home_directory_is_allowed(tmp_path):
    bin_dir, log = fake_uv(tmp_path)
    home = tmp_path / "home"
    project = home / "workspace" / "swarm-demo"
    project.mkdir(parents=True)
    result = run_cli([SCRIPT, project], env=deploy_env(bin_dir, log, home))
    assert result.returncode == 0, result.stderr
    summary = json.loads(result.stdout)
    assert summary["dest"] == str((project / ".dsh" / "skills").resolve())
    assert (project / ".dsh" / "skills" / "generate2dsprite" / "SKILL.md").is_file()


def test_deploys_into_project_dsh_with_a_local_uv_venv(tmp_path):
    bin_dir, log = fake_uv(tmp_path)
    home = tmp_path / "home"
    home.mkdir()
    project = tmp_path / "game-project"
    project.mkdir()
    result = run_cli([SCRIPT, project], env=deploy_env(bin_dir, log, home))
    assert result.returncode == 0, result.stderr
    summary = json.loads(result.stdout)
    dest = project / ".dsh" / "skills"
    venv = project / ".dsh" / "venv"
    python = venv / "bin" / "python"
    assert summary["status"] == "deployed" and summary["project"] == str(project.resolve())
    assert summary["dest"] == str(dest.resolve()) and summary["venv"] == str(venv.resolve())
    assert summary["python"] == str(python.resolve())
    assert summary["skills"] == ["codeart2d", "generate2dsprite"] and summary["files"] > 0
    assert (dest / "codeart2d" / "SKILL.md").is_file()
    assert (dest / "generate2dsprite" / "SKILL.md").is_file()
    assert (dest / ".agent-sprite-forge.deploy.json").is_file()
    assert not (home / ".dsh").exists(), "nothing was installed globally"
    assert not (home / ".agents").exists(), "nothing was installed globally"

    recorded = calls(log)
    assert recorded[0][:2] == ["venv", "--clear"] and recorded[0][-1] == str(venv.resolve())
    pip = recorded[1]
    assert pip[:4] == ["pip", "install", "--python", str(python.resolve())]
    assert "--system" not in pip and "--user" not in pip
    assert pip[4:] == ["-r", str(REPO_ROOT / "requirements.txt"),
                       "-r", str(REPO_ROOT / "requirements-codeart.txt")]

    for skill in ("codeart2d", "generate2dsprite"):
        text = (dest / skill / "SKILL.md").read_text(encoding="utf-8")
        assert f'"{python}" "<skill-dir>/scripts/' in text
        assert 'python "<skill-dir>/' not in text
    manifest = json.loads((dest / ".agent-sprite-forge.deploy.json").read_text(encoding="utf-8"))
    assert manifest["venv"] == str(venv.resolve()) and manifest["backup"] is None
    assert {entry["path"].split("/")[0] for entry in manifest["files"]} == {"codeart2d", "generate2dsprite"}


def test_deploy_can_select_skills_and_skip_svg_dependencies(tmp_path):
    bin_dir, log = fake_uv(tmp_path)
    home = tmp_path / "home"
    home.mkdir()
    project = tmp_path / "selected"
    project.mkdir()
    result = run_cli([SCRIPT, project, "--skills", "generate2dsprite", "--without-svg"],
                     env=deploy_env(bin_dir, log, home))
    assert result.returncode == 0, result.stderr
    summary = json.loads(result.stdout)
    assert summary["skills"] == ["generate2dsprite"]
    dest = project / ".dsh" / "skills"
    assert (dest / "generate2dsprite" / "SKILL.md").is_file() and not (dest / "codeart2d").exists()
    pip = calls(log)[1]
    assert pip[4:] == ["-r", str(REPO_ROOT / "requirements.txt")]


def test_redeploy_backs_up_the_previous_copy(tmp_path):
    bin_dir, log = fake_uv(tmp_path)
    home = tmp_path / "home"
    home.mkdir()
    project = tmp_path / "repeat"
    project.mkdir()
    env = deploy_env(bin_dir, log, home)
    first = run_cli([SCRIPT, project], env=env)
    assert first.returncode == 0, first.stderr
    dest = project / ".dsh" / "skills"
    (dest / "generate2dsprite" / "local-edit.txt").write_text("old", encoding="utf-8")
    second = run_cli([SCRIPT, project], env=env)
    assert second.returncode == 0, second.stderr
    summary = json.loads(second.stdout)
    backup = Path(summary["backup"])
    assert backup.is_dir() and (backup / "generate2dsprite" / "local-edit.txt").read_text(encoding="utf-8") == "old"
    assert not (dest / "generate2dsprite" / "local-edit.txt").exists()


def test_git_subdirectory_is_refused_with_the_project_root(tmp_path):
    git = shutil.which("git")
    if not git:
        pytest.skip("git is not on PATH")
    bin_dir, log = fake_uv(tmp_path)
    home = tmp_path / "home"
    home.mkdir()
    repo = tmp_path / "repo"
    sub = repo / "packages" / "game"
    sub.mkdir(parents=True)
    subprocess.run([git, "init", "-q", str(repo)], check=True)
    result = run_cli([SCRIPT, sub], env=deploy_env(bin_dir, log, home))
    assert result.returncode == 1
    assert "project root" in result.stderr and str(repo.resolve()) in result.stderr
    assert not (sub / ".dsh").exists() and calls(log) == []
