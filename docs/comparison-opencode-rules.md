# memory-canon vs opencode-rules: Capability Comparison

## TL;DR

| Dimension | memory-canon | opencode-rules |
|---|---|---|
| **Mental model** | Agent's long-term memory | Static/conditional rules |
| **Content authored by** | Agent (and human via CLI) | Human only |
| **Content changes** | Every session, dynamically | When files are edited |
| **Condition system** | None (always injected) | Rich: globs, keywords, model, branch, OS, CI, tools… |
| **Context cost** | Low (recent/relevant memories) | Low-to-medium (filtered rules) |
| **Granularity** | Per-item (typed, dated, tagged) | Per-file |
| **Project isolation** | Yes (git root hash) | Yes (project vs global dirs) |
| **CLI / human interface** | Yes (`canon` CLI, full CRUD) | No (edit files directly) |
| **TUI sidebar** | No | Yes |

---

## What Each Tool Does

### memory-canon

Gives the agent **persistent, structured memory** across sessions. The agent writes memories during a session (decisions made, things learned, preferences discovered, blockers hit, patterns noticed). Those memories are injected back into the system prompt on every future turn. The human can also read, write, and delete memories via the `canon` CLI.

Key characteristics:
- **Agent-writable**: the agent calls `memory_remember` / `memory_forget` / `memory_update` tools
- **Typed entries**: `decision`, `learning`, `preference`, `blocker`, `context`, `pattern`
- **Dated logfmt files** on disk — auditable, diffable, human-readable
- **Stable project ID** from git root commit hash — works across branches and worktrees
- **Global memories** for cross-project preferences

### opencode-rules

Injects **pre-authored markdown rules** into the system prompt based on runtime conditions. Rules are static files written by the human (or the `crafting-rules` skill). The agent never writes rules; it just receives them.

Key characteristics:
- **Human-writable only**: rules are `.md` / `.mdc` files edited by hand
- **Rich conditional logic**: include a rule only when certain files are in context, a keyword appears in the prompt, a specific model is active, the branch matches a glob, etc.
- **`match: any` / `match: all`** for combining conditions
- **TUI sidebar** shows which rules are currently active
- **Zero-configuration** — drop a file in `~/.config/opencode/rules/` and it works

---

## Where They Overlap

Both tools inject text into the system prompt and both support a project vs global scope. That's where the similarity ends — the overlap is superficial.

The real overlap risk is **"should I put this in a rule or a memory?"** when the information is stable and human-authored:

- Coding standards, style guides, team conventions → **rule**
- "We decided to use snake_case for DB columns on 2024-01-15" → **memory** (decision)
- "Always prefer Elixir over Erlang" (personal preference) → could be either; see below

---

## Decision Guide

### Use memory-canon when…

| Situation | Why |
|---|---|
| The agent learned something during a session that should persist | Agent writes it; it's recalled next time |
| A decision was made mid-session (architecture, naming, approach) | Typed as `decision`; carries rationale |
| Something blocked progress and needs to be avoided again | Typed as `blocker` |
| You want the AI to remember *your* preferences without re-explaining each session | `global` scope memories |
| You need the memory system to work across branches / worktrees | Project ID from git root hash handles this |
| You want a CRUD interface to manage what the agent knows | `canon list / forget / remember` |

### Use opencode-rules when…

| Situation | Why |
|---|---|
| You have standing coding standards that always apply | Unconditional rule, zero overhead |
| You have language/framework-specific rules (TypeScript, React, etc.) | `globs: ['**/*.ts']` activates only when relevant |
| You want to inject guidance only when certain MCP tools are available | `tools:` condition |
| You want CI-specific or branch-specific instructions | `ci:`, `branch:` conditions |
| You want a team-shareable, version-controlled rule set | Files live in `.opencode/rules/`, committed to the repo |
| You want to visually see which rules are active in the TUI | Sidebar shows live rule status |

### Use both together when…

This is the recommended production setup:

- **opencode-rules** carries your stable, human-curated instructions (style guides, team conventions, conditional best practices)
- **memory-canon** carries dynamic, evolving agent knowledge (decisions made, things learned, current blockers)

They don't conflict. Each injects its content under a separate section of the system prompt.

---

## Context Budget Considerations

Both tools inject into the system prompt, which is paid on every LLM turn. If context is tight:

**memory-canon**
- Only injects memories that exist (starts at zero, grows as the agent learns)
- No memories = zero injection cost
- Use `canon forget` to prune stale entries
- `canon list --global` is what gets injected; scope to project for separation

**opencode-rules**
- Rules without conditions are always injected — keep unconditional rules concise
- Use `globs` / `keywords` / runtime conditions to avoid injecting irrelevant rules
- Large rule files with no conditions will be paid every turn regardless

**Practical guidance**: If you are hitting context limits, audit both:
1. Run `canon list` — remove memories that are no longer relevant
2. Check unconditional rules in `~/.config/opencode/rules/` — add conditions or trim content

---

## Anti-patterns to Avoid

| Anti-pattern | Problem | Fix |
|---|---|---|
| Putting volatile, session-specific knowledge in a rule file | Rules are static; editing them per-session is brittle | Use memory-canon for anything the agent writes |
| Writing team conventions as memories | Memories are per-agent-session; not version-controlled | Put team conventions in `.opencode/rules/` (committed) |
| Unconditional rules that are only relevant for one language | Injected on every turn regardless | Add `globs` condition |
| Never pruning memories | Stale memories pollute every future session | Run `canon list` periodically; use `canon forget` |
| Duplicating a fact in both a rule and a memory | Injected twice; confusing | Pick one home based on who authors it and how stable it is |

---

## Summary

| | memory-canon | opencode-rules |
|---|---|---|
| **Author** | Agent (or human via CLI) | Human (file editing) |
| **Lifecycle** | Dynamic — grows/shrinks as agent learns | Static — changes only when files change |
| **Best for** | Things the agent discovers | Things the human specifies in advance |
| **Version control** | Not typically committed (personal knowledge) | Yes — `.opencode/rules/` is project-local and committable |
| **Conditions** | None (all memories always injected) | Rich (globs, keywords, model, branch, tools, CI…) |
