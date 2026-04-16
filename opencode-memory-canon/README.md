# @cavanaug/opencode-memory-canon

OpenCode plugin for [memory-canon](https://github.com/cavanaug/memory-canon) — delegates all storage to the `canon` CLI.

## Prerequisites

Install the `canon` CLI first:

```bash
npm install -g @cavanaug/canon-cli
```

## Install

Add to your OpenCode config (`.opencode/config.json` or `~/.config/opencode/config.json`):

```json
{
  "plugins": ["@cavanaug/opencode-memory-canon"]
}
```

## What it does

- **Session injection**: At every turn, injects your project and global memories into the system prompt
- **AI tools**: 5 tools for the agent to read and write memories
- **Slash command**: `/memory remember <text>`, `/memory list`, `/memory forget <hint>`

## Tools

| Tool | Description |
|------|-------------|
| `memory_remember` | Store a memory with type and scope |
| `memory_recall` | Search memories by type, scope, or query |
| `memory_list` | List all project + global memories |
| `memory_forget` | Remove a memory by hint |
| `memory_update` | Replace a memory with new content |

## Storage

Memories are stored by the `canon` CLI at `~/.local/share/memory-canon/<project-id>/`.

Project ID is resolved automatically from the current directory:
1. Git root commit hash (stable across worktrees)
2. `.memory-canon` file id (walk up to `$HOME`)
3. Auto-created UUID in cwd

## Config

`~/.config/memory-canon/config.yml` is auto-created on first run:

```yaml
infer_cmd: "opencode run"
memory_dir: ~/.local/share/memory-canon
default_limit: 50
```

## Migration from opencode-plugin-simple-memory

Existing memories in `.opencode/memory/*.logfmt` can be moved to
`~/.local/share/memory-canon/<project-id>/` — the logfmt format is identical.
