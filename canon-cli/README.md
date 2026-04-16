# canon-cli

`canon` is an agent-friendly CLI for storing and retrieving structured memory notes across projects.

## Install

```sh
npm install -g @cavanaug/canon-cli
```

Or run directly from source:

```sh
bun run index.ts   # or python3 canon
```

---

## Storage

Memories are stored as logfmt files:

```
~/.local/share/memory-canon/<project-id>/YYYY-MM-DD.logfmt
```

Deletions are audited to:

```
~/.local/share/memory-canon/<project-id>/deletions.logfmt
```

---

## Configuration

Optional config file: `~/.config/memory-canon/config.yml`

Respects `$XDG_CONFIG_HOME` if set.

```yaml
# Command used by --infer to classify memories via an LLM
infer_cmd: llm

# Base directory for memory storage (default shown)
memory_dir: ~/.local/share/memory-canon

# Maximum memories returned by `canon list` (default: 50)
default_limit: 50
```

All keys are optional. The file uses simple `key: value` YAML (no nesting, no lists).

---

## Project ID Resolution

Every memory is stored under a stable **project ID** derived from the working directory.  
Resolution order:

1. **Git root commit hash** — the SHA of the very first commit of the repo containing `cwd`. Works across worktrees and branches.
2. **`.memory-canon` file** — walks up from `cwd` to `$HOME` looking for a `.memory-canon` file containing `id: <uuid>`.
3. **Auto-create** — if neither of the above exists, a `.memory-canon` file is created in `cwd` with a new UUID.

You can always override the project ID with `--project <id>`.

---

## Memory Types

| Type         | When to use |
|--------------|-------------|
| `decision`   | Architectural or design choices made |
| `learning`   | Things discovered about the codebase or domain |
| `preference` | Personal or team workflow preferences |
| `blocker`    | Known blockers or issues to be aware of |
| `context`    | General background context (default) |
| `pattern`    | Recurring patterns worth repeating |

---

## logfmt Format

Each memory is a single logfmt line:

```
ts=2024-01-15T10:30:00Z type=decision scope=project content="Use snake_case for DB columns" issue=#42 tags=db,schema
```

Fields:

| Field     | Required | Description |
|-----------|----------|-------------|
| `ts`      | yes      | ISO 8601 UTC timestamp |
| `type`    | yes      | Memory type (see above) |
| `scope`   | yes      | Scope string (`user`, `project`, or custom) |
| `content` | yes      | The memory text (double-quoted, backslash-escaped) |
| `issue`   | no       | Related issue reference (e.g. `#42`) |
| `tags`    | no       | Comma-separated tags (no spaces) |

---

## Commands

### `canon remember <text>`

Store a new memory.

```sh
canon remember "Always use snake_case for DB column names"
canon remember "Prefer async/await over callbacks" --type preference --scope user
canon remember "Auth uses JWT with 24h expiry" --type decision --scope project --issue "#88" --tags auth,security
canon remember "This approach is faster than the naive loop" --infer
```

| Flag | Description |
|------|-------------|
| `--project <id>` | Project ID (default: cwd-derived) |
| `--type <type>` | One of: `decision`, `learning`, `preference`, `blocker`, `context`, `pattern` |
| `--scope <scope>` | Scope string, e.g. `user`, `project`, `auth` (default: `project`) |
| `--issue <ref>` | Related issue reference, e.g. `#42` |
| `--tags <tags>` | Comma-separated tags, e.g. `auth,security` |
| `--infer` | Use `infer_cmd` (LLM) to auto-classify type and scope |

---

### `canon list`

List stored memories for the current project.

```sh
canon list
canon list --type decision
canon list --scope user
canon list --global
canon list --all --format json
```

| Flag | Description |
|------|-------------|
| `--project <id>` | Project ID (default: cwd-derived) |
| `--global` | Include memories stored under the `global` project ID |
| `--all` | List memories across **all** projects |
| `--type <type>` | Filter by type |
| `--scope <scope>` | Filter by scope |
| `--format text\|json` | Output format (default: `text`) |

Output is sorted by timestamp, newest last. At most `default_limit` entries are shown (configurable).

---

### `canon forget <hint>`

Remove a memory by searching for it with a text hint.

```sh
canon forget "snake_case"
canon forget "jwt" --type decision
canon forget "callbacks" --scope user
```

The hint is matched against the memory's type, scope, content, and tags. If exactly one memory matches, it is removed and logged to `deletions.logfmt`. If multiple memories match, they are listed and you must narrow the search.

| Flag | Description |
|------|-------------|
| `--project <id>` | Project ID (default: cwd-derived) |
| `--type <type>` | Narrow search by type |
| `--scope <scope>` | Narrow search by scope |
| `--interactive` | Interactively select from multiple matches |

---

### `canon projects`

List all known projects with their memory counts and resolved paths.

```sh
canon projects
```

Output includes the project ID, memory count, resolved directory path (if available), and a `[stale]` marker if the directory no longer exists.

---

## Examples

```sh
# Remember a project decision
canon remember "We use Postgres 16; no MongoDB" --type decision

# Remember a personal preference for all projects
canon remember "I prefer explicit return types in TypeScript" --type preference --scope user

# List only decisions
canon list --type decision

# Export all memories as JSON
canon list --all --format json

# Remove a memory
canon forget "MongoDB"

# Show all projects
canon projects
```
