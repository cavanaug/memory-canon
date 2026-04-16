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

// ---------------------------------------------------------------------------
// Plugin
// ---------------------------------------------------------------------------

export const MemoryCanonPlugin: Plugin = async (_ctx) => {
  await bootstrapConfig()
  return {
    tool: {
      memory_remember,
    },
  }
}

export default MemoryCanonPlugin
