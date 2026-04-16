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
