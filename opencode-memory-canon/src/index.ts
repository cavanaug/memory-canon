import type { Plugin } from "@opencode-ai/plugin"

export const MemoryCanonPlugin: Plugin = async (_ctx) => {
  return {
    tool: {},
  }
}

export default MemoryCanonPlugin
