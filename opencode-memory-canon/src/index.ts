import type { Plugin } from "@opencode-ai/plugin"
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
// Plugin
// ---------------------------------------------------------------------------

export const MemoryCanonPlugin: Plugin = async (_ctx) => {
  await bootstrapConfig()
  return {
    tool: {},
  }
}

export default MemoryCanonPlugin
