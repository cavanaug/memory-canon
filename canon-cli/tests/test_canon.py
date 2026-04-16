"""Tests for canon CLI."""

import importlib.util
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CANON = Path(__file__).parent.parent / "canon"


def run(*args, env=None):
    """Run canon with given args, return (returncode, stdout, stderr)."""
    result = subprocess.run(
        [sys.executable, str(CANON)] + list(args),
        capture_output=True,
        text=True,
        env=env,
    )
    return result.returncode, result.stdout, result.stderr


# ---------------------------------------------------------------------------
# Task 2: Config tests
# ---------------------------------------------------------------------------


def test_default_config():
    """Config returns defaults when no config file exists."""
    with tempfile.TemporaryDirectory() as tmpdir:
        env = {**os.environ, "XDG_CONFIG_HOME": tmpdir}
        code, out, err = run("--help", env=env)
        assert code == 0


def test_config_memory_dir_override(tmp_path):
    """memory_dir in config overrides default storage location."""
    config_dir = tmp_path / "memory-canon"
    config_dir.mkdir()
    config_file = config_dir / "config.yml"
    custom_mem = tmp_path / "custom-mem"
    config_file.write_text(f"memory_dir: {custom_mem}\n")

    env = {**os.environ, "XDG_CONFIG_HOME": str(tmp_path)}
    code, out, err = run(
        "remember",
        "test memory",
        "--project",
        "testproject",
        "--type",
        "context",
        "--scope",
        "project",
        env=env,
    )
    assert code == 0, err
    files = list(custom_mem.glob("testproject/*.logfmt"))
    assert len(files) == 1


# ---------------------------------------------------------------------------
# Task 3: logfmt utilities tests
# ---------------------------------------------------------------------------


def _load_canon_module():
    """Load canon script as a module for unit testing internal functions."""
    from importlib.machinery import SourceFileLoader

    loader = SourceFileLoader("canon", str(CANON))
    spec = importlib.util.spec_from_loader("canon", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def test_parse_line_basic():
    mod = _load_canon_module()
    line = 'ts=2026-04-15T10:00:00Z type=preference scope=user content="Preferred language is Elixir"'
    m = mod.parse_line(line)
    assert m["ts"] == "2026-04-15T10:00:00Z"
    assert m["type"] == "preference"
    assert m["scope"] == "user"
    assert m["content"] == "Preferred language is Elixir"
    assert m.get("issue") is None
    assert m.get("tags") is None


def test_parse_line_with_optional_fields():
    mod = _load_canon_module()
    line = 'ts=2026-04-15T10:00:00Z type=blocker scope=project content="CI broken" issue=#42 tags=ci,infra'
    m = mod.parse_line(line)
    assert m["issue"] == "#42"
    assert m["tags"] == ["ci", "infra"]


def test_parse_line_escaped_quotes():
    mod = _load_canon_module()
    line = r'ts=2026-04-15T10:00:00Z type=context scope=project content="He said \"hello\""'
    m = mod.parse_line(line)
    assert m["content"] == 'He said "hello"'


def test_parse_line_invalid_returns_none():
    mod = _load_canon_module()
    assert mod.parse_line("") is None
    assert mod.parse_line("not logfmt") is None


def test_format_line_roundtrip():
    mod = _load_canon_module()
    memory = {
        "ts": "2026-04-15T10:00:00Z",
        "type": "preference",
        "scope": "user",
        "content": "Preferred language is Elixir",
    }
    line = mod.format_line(memory)
    parsed = mod.parse_line(line)
    assert parsed["content"] == memory["content"]
    assert parsed["type"] == memory["type"]


def test_format_memory_text():
    mod = _load_canon_module()
    memory = {
        "ts": "2026-04-15T10:00:00Z",
        "type": "preference",
        "scope": "user",
        "content": "Preferred language is Elixir",
    }
    text = mod.format_memory_text(memory)
    assert "[2026-04-15]" in text
    assert "preference/user" in text
    assert "Preferred language is Elixir" in text


# ---------------------------------------------------------------------------
# Task 4: Storage layer tests
# ---------------------------------------------------------------------------


def test_read_memories_empty(tmp_path):
    mod = _load_canon_module()
    memories = mod.read_memories(tmp_path / "nonexistent")
    assert memories == []


def test_write_and_read_memory(tmp_path):
    mod = _load_canon_module()
    project_dir = tmp_path / "testproject"
    memory = {
        "ts": "2026-04-15T10:00:00Z",
        "type": "preference",
        "scope": "user",
        "content": "Preferred language is Elixir",
    }
    mod.write_memory(project_dir, memory)
    memories = mod.read_memories(project_dir)
    assert len(memories) == 1
    assert memories[0]["content"] == "Preferred language is Elixir"


def test_write_memory_creates_directory(tmp_path):
    mod = _load_canon_module()
    project_dir = tmp_path / "new" / "nested" / "project"
    memory = {
        "ts": "2026-04-15T10:00:00Z",
        "type": "context",
        "scope": "project",
        "content": "test",
    }
    mod.write_memory(project_dir, memory)
    assert project_dir.exists()


def test_read_memories_skips_deletions(tmp_path):
    mod = _load_canon_module()
    project_dir = tmp_path / "proj"
    project_dir.mkdir()
    (project_dir / "2026-04-15.logfmt").write_text(
        'ts=2026-04-15T10:00:00Z type=context scope=project content="real"\n'
    )
    (project_dir / "deletions.logfmt").write_text(
        'ts=2026-04-15T10:01:00Z action=deleted original_ts=x type=context scope=project content="deleted"\n'
    )
    memories = mod.read_memories(project_dir)
    assert len(memories) == 1
    assert memories[0]["content"] == "real"


def test_log_deletion(tmp_path):
    mod = _load_canon_module()
    project_dir = tmp_path / "proj"
    project_dir.mkdir()
    memory = {
        "ts": "2026-04-15T10:00:00Z",
        "type": "context",
        "scope": "project",
        "content": "test",
    }
    mod.log_deletion(project_dir, memory, "user requested")
    deletions = (project_dir / "deletions.logfmt").read_text()
    assert "action=deleted" in deletions
    assert "user requested" in deletions


# ---------------------------------------------------------------------------
# Task 5: Project ID resolution tests
# ---------------------------------------------------------------------------

import uuid as _uuid


def test_resolve_project_id_git(tmp_path, monkeypatch):
    """Git repo returns root commit hash as project ID."""
    mod = _load_canon_module()
    import subprocess

    subprocess.run(["git", "init"], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "test@test.com"],
        cwd=tmp_path,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test"],
        cwd=tmp_path,
        check=True,
        capture_output=True,
    )
    (tmp_path / "README.md").write_text("hi")
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "init"], cwd=tmp_path, check=True, capture_output=True
    )
    monkeypatch.chdir(tmp_path)
    pid = mod.resolve_project_id(tmp_path)
    assert len(pid) == 40  # git SHA is 40 hex chars
    assert all(c in "0123456789abcdef" for c in pid)


def test_resolve_project_id_memory_canon_file(tmp_path, monkeypatch):
    """Non-git dir with .memory-canon file returns its id."""
    mod = _load_canon_module()
    uid = str(_uuid.uuid4())
    (tmp_path / ".memory-canon").write_text(f"id: {uid}\nname: myproject\n")
    monkeypatch.chdir(tmp_path)
    pid = mod.resolve_project_id(tmp_path)
    assert pid == uid


def test_resolve_project_id_auto_creates_file(tmp_path, monkeypatch):
    """Non-git dir with no .memory-canon auto-creates one and returns UUID."""
    mod = _load_canon_module()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path.parent))  # ensure tmp_path is under HOME
    pid = mod.resolve_project_id(tmp_path)
    assert (tmp_path / ".memory-canon").exists()
    content = (tmp_path / ".memory-canon").read_text()
    assert pid in content
    _uuid.UUID(pid)  # raises if invalid


def test_resolve_project_id_walks_up(tmp_path, monkeypatch):
    """Finds .memory-canon in parent directory."""
    mod = _load_canon_module()
    uid = str(_uuid.uuid4())
    (tmp_path / ".memory-canon").write_text(f"id: {uid}\n")
    subdir = tmp_path / "a" / "b" / "c"
    subdir.mkdir(parents=True)
    monkeypatch.chdir(subdir)
    monkeypatch.setenv("HOME", str(tmp_path.parent))
    pid = mod.resolve_project_id(subdir)
    assert pid == uid


def test_resolve_project_id_stops_at_home(tmp_path, monkeypatch):
    """Does not walk above $HOME."""
    mod = _load_canon_module()
    above_home = tmp_path
    uid = str(_uuid.uuid4())
    (above_home / ".memory-canon").write_text(f"id: {uid}\n")
    home = tmp_path / "home"
    cwd = home / "project"
    cwd.mkdir(parents=True)
    monkeypatch.chdir(cwd)
    monkeypatch.setenv("HOME", str(home))
    pid = mod.resolve_project_id(cwd)
    # should NOT find the .memory-canon above home — creates new one in cwd
    assert pid != uid
    assert (cwd / ".memory-canon").exists()


# ---------------------------------------------------------------------------
# Task 6: canon remember tests
# ---------------------------------------------------------------------------


def test_remember_basic(tmp_path):
    env = {**os.environ, "XDG_CONFIG_HOME": str(tmp_path / "config")}
    config_dir = tmp_path / "config" / "memory-canon"
    config_dir.mkdir(parents=True)
    mem_dir = tmp_path / "memories"
    (config_dir / "config.yml").write_text(f"memory_dir: {mem_dir}\n")

    code, out, err = run(
        "remember",
        "Preferred language is Elixir",
        "--project",
        "testproject",
        "--type",
        "preference",
        "--scope",
        "user",
        env=env,
    )
    assert code == 0, err
    files = list(mem_dir.glob("testproject/*.logfmt"))
    assert len(files) == 1
    content = files[0].read_text()
    assert "Preferred language is Elixir" in content
    assert "type=preference" in content
    assert "scope=user" in content


def test_remember_defaults_to_cwd_project(tmp_path):
    env = {**os.environ, "XDG_CONFIG_HOME": str(tmp_path / "config")}
    config_dir = tmp_path / "config" / "memory-canon"
    config_dir.mkdir(parents=True)
    mem_dir = tmp_path / "memories"
    (config_dir / "config.yml").write_text(f"memory_dir: {mem_dir}\n")

    code, out, err = run(
        "remember", "test memory", "--type", "context", "--scope", "project", env=env
    )
    assert code == 0, err
    assert any(mem_dir.iterdir())


def test_remember_with_issue_and_tags(tmp_path):
    env = {**os.environ, "XDG_CONFIG_HOME": str(tmp_path / "config")}
    config_dir = tmp_path / "config" / "memory-canon"
    config_dir.mkdir(parents=True)
    mem_dir = tmp_path / "memories"
    (config_dir / "config.yml").write_text(f"memory_dir: {mem_dir}\n")

    code, out, err = run(
        "remember",
        "CI pipeline broken",
        "--project",
        "proj",
        "--type",
        "blocker",
        "--scope",
        "project",
        "--issue",
        "#42",
        "--tags",
        "ci,infra",
        env=env,
    )
    assert code == 0, err
    content = next((mem_dir / "proj").glob("*.logfmt")).read_text()
    assert "issue=#42" in content
    assert "tags=ci,infra" in content


# ---------------------------------------------------------------------------
# Task 7: canon list tests
# ---------------------------------------------------------------------------


def _setup_memories(tmp_path, project="testproject"):
    """Helper: write sample memories and return (env, mem_dir)."""
    config_dir = tmp_path / "config" / "memory-canon"
    config_dir.mkdir(parents=True)
    mem_dir = tmp_path / "memories"
    (config_dir / "config.yml").write_text(f"memory_dir: {mem_dir}\n")
    proj_dir = mem_dir / project
    proj_dir.mkdir(parents=True)
    (proj_dir / "2026-04-15.logfmt").write_text(
        'ts=2026-04-15T10:00:00Z type=preference scope=user content="Preferred language is Elixir"\n'
        'ts=2026-04-15T10:01:00Z type=decision scope=project content="Using logfmt for storage"\n'
    )
    env = {**os.environ, "XDG_CONFIG_HOME": str(tmp_path / "config")}
    return env, mem_dir


def test_list_project(tmp_path):
    env, mem_dir = _setup_memories(tmp_path)
    code, out, err = run("list", "--project", "testproject", env=env)
    assert code == 0, err
    assert "Preferred language is Elixir" in out
    assert "Using logfmt for storage" in out


def test_list_format_json(tmp_path):
    env, mem_dir = _setup_memories(tmp_path)
    code, out, err = run(
        "list", "--project", "testproject", "--format", "json", env=env
    )
    assert code == 0, err
    import json

    data = json.loads(out)
    assert isinstance(data, list)
    assert len(data) == 2
    assert data[0]["type"] == "preference"


def test_list_global(tmp_path):
    env, mem_dir = _setup_memories(tmp_path)
    global_dir = mem_dir / "global"
    global_dir.mkdir()
    (global_dir / "2026-04-15.logfmt").write_text(
        'ts=2026-04-15T10:00:00Z type=preference scope=user content="Global pref"\n'
    )
    code, out, err = run("list", "--project", "testproject", "--global", env=env)
    assert code == 0, err
    assert "Global pref" in out
    assert "Preferred language is Elixir" in out


def test_list_filter_by_type(tmp_path):
    env, mem_dir = _setup_memories(tmp_path)
    code, out, err = run(
        "list", "--project", "testproject", "--type", "preference", env=env
    )
    assert code == 0, err
    assert "Preferred language is Elixir" in out
    assert "Using logfmt for storage" not in out


def test_list_empty(tmp_path):
    env, _ = _setup_memories(tmp_path, project="other")
    code, out, err = run("list", "--project", "nonexistent", env=env)
    assert code == 0, err
    assert "No memories" in out


# ---------------------------------------------------------------------------
# Task 8: canon forget tests
# ---------------------------------------------------------------------------


def test_forget_removes_memory(tmp_path):
    env, mem_dir = _setup_memories(tmp_path)
    code, out, err = run(
        "forget",
        "Preferred language",
        "--project",
        "testproject",
        env=env,
    )
    assert code == 0, err
    memories = list((mem_dir / "testproject").glob("*.logfmt"))
    content = memories[0].read_text()
    assert "Preferred language is Elixir" not in content


def test_forget_logs_deletion(tmp_path):
    env, mem_dir = _setup_memories(tmp_path)
    run("forget", "Preferred language", "--project", "testproject", env=env)
    deletions = (mem_dir / "testproject" / "deletions.logfmt").read_text()
    assert "action=deleted" in deletions


def test_forget_no_match_exits_nonzero(tmp_path):
    env, mem_dir = _setup_memories(tmp_path)
    code, out, err = run(
        "forget", "nonexistent memory xyz", "--project", "testproject", env=env
    )
    assert code != 0


def test_forget_multiple_matches_exits_nonzero(tmp_path):
    env, mem_dir = _setup_memories(tmp_path)
    # Both memories share common words — search for something broad
    code, out, err = run("forget", "scope", "--project", "testproject", env=env)
    assert code != 0


# ---------------------------------------------------------------------------
# Task 9: canon projects tests
# ---------------------------------------------------------------------------


def test_projects_lists_all(tmp_path):
    env, mem_dir = _setup_memories(tmp_path, project="proj-one")
    # Also create proj-two in same mem_dir
    proj_two = mem_dir / "proj-two"
    proj_two.mkdir(parents=True)
    (proj_two / "2026-04-15.logfmt").write_text(
        'ts=2026-04-15T10:00:00Z type=context scope=project content="proj two"\n'
    )
    code, out, err = run("projects", env=env)
    assert code == 0, err
    assert "proj-one" in out
    assert "proj-two" in out


def test_projects_shows_memory_count(tmp_path):
    env, mem_dir = _setup_memories(tmp_path)
    code, out, err = run("projects", env=env)
    assert code == 0, err
    assert "2" in out  # 2 memories in testproject


def test_projects_empty(tmp_path):
    env = {**os.environ, "XDG_CONFIG_HOME": str(tmp_path / "config")}
    config_dir = tmp_path / "config" / "memory-canon"
    config_dir.mkdir(parents=True)
    mem_dir = tmp_path / "memories"
    (config_dir / "config.yml").write_text(f"memory_dir: {mem_dir}\n")
    code, out, err = run("projects", env=env)
    assert code == 0, err
    assert "No projects" in out or out.strip() == "" or "0" in out
