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
}

declare module 'claude-code' {
  interface PluginState {
    'your-skills': { panel: Shaped<Panel> }
  }
}
