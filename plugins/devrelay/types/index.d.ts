export type Tab = 'installable' | 'installed' | 'manual'

export type PanelItem = {
  tool: 'claude' | 'codex'
  kind: 'plugin' | 'skill'
  name: string
  from: string[]
  source?: { repo: string; marketplace: string; plugin: string }
  manual?: string
  inCodex?: true
}

export type Panel = {
  phase: 'loading' | 'ready' | 'missing' | 'unreadable'
  path: string
  saved: string
  rows: { item: PanelItem; status: Tab; note: string }[]
  notes: string[]
  tab: Tab
  page: number
  /** What Confirm will run, shown before anything does. */
  asking: { item: PanelItem; commands: string[][]; added: boolean } | null
  running: string
  outcome: { ok: boolean; title: string; output: string } | null
}

declare module 'claude-code' {
  interface PluginState {
    devrelay: { agentSkillManager: Shaped<Panel> }
  }
}
