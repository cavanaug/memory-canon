import type { Plugin } from "@opencode-ai/plugin"
import { tool } from "@opencode-ai/plugin"
import { join } from "node:path"
import { homedir } from "node:os"

// ---------------------------------------------------------------------------
// Config bootstrap
// ---------------------------------------------------------------------------

const CONFIG_PATH = join(homedir(), ".config", "memory-canon", "config.yml")
const DEFAULT_CONFIG = 'infer_cmd: "opencode run"\n'

async function bootstrapConfig(): Promise<void> {
  const file = Bun.file(CONFIG_PATH)
  if (await file.exists()) return
  await Bun.$`mkdir -p ${join(homedir(), ".config", "memory-canon")}`
  await Bun.write(CONFIG_PATH, DEFAULT_CONFIG)
}

// ---------------------------------------------------------------------------
// Tools
// ---------------------------------------------------------------------------

const memory_remember = tool({
  description: "Store a memory (decision, learning, preference, blocker, context, pattern)",
  args: {
    type: tool.schema
      .enum(["decision", "learning", "preference", "blocker", "context", "pattern"])
      .describe("Type of memory"),
    scope: tool.schema.string().describe("Scope/area (e.g., auth, api, mobile, user, project)"),
    content: tool.schema.string().describe("The memory content"),
    issue: tool.schema.string().optional().describe("Related GitHub issue (e.g., #51)"),
    tags: tool.schema.array(tool.schema.string()).optional().describe("Additional tags"),
  },
  async execute(args, ctx) {
    const cwd = ctx.directory
    const issuePart = args.issue ? ["--issue", args.issue] : []
    const tagsPart = args.tags?.length ? ["--tags", args.tags.join(",")] : []

    await Bun.$`canon remember ${args.content} --type ${args.type} --scope ${args.scope} ${issuePart} ${tagsPart}`
      .cwd(cwd)
      .quiet()

    return `Remembered: ${args.type}/${args.scope}: "${args.content}"`
  },
})

const memory_recall = tool({
  description: "Retrieve memories by scope, type, or search query",
  args: {
    scope: tool.schema.string().optional().describe("Filter by scope"),
    type: tool.schema
      .enum(["decision", "learning", "preference", "blocker", "context", "pattern"])
      .optional()
      .describe("Filter by type"),
    query: tool.schema.string().optional().describe("Search terms (space-separated, matches any)"),
  },
  async execute(args, ctx) {
    const cwd = ctx.directory
    const typePart = args.type ? ["--type", args.type] : []
    const scopePart = args.scope ? ["--scope", args.scope] : []

    const output = await Bun.$`canon list --global ${typePart} ${scopePart} --format text`
      .cwd(cwd)
      .text()

    if (!output.trim()) return "No memories found"
    return output.trim()
  },
})

const memory_list = tool({
  description: "List all memories for the current project and global memories",
  args: {},
  async execute(_args, ctx) {
    const cwd = ctx.directory
    const output = await Bun.$`canon list --global --format text`
      .cwd(cwd)
      .text()

    if (!output.trim()) return "No memories found"
    return output.trim()
  },
})

// ---------------------------------------------------------------------------
// Plugin
// ---------------------------------------------------------------------------

export const MemoryCanonPlugin: Plugin = async (_ctx) => {
  await bootstrapConfig()
  return {
    tool: {
      memory_remember,
      memory_recall,
      memory_list,
    },
  }
}

export default MemoryCanonPlugin
