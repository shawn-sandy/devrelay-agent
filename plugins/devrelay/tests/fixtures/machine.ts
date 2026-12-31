// An invented computer: no name, address or plugin here is anyone's real one.
export const HOME = '/Users/pat'
const C = `${HOME}/.claude`
export const LIST = `${C}/reference/my-skills.md`
export const OLD_SETTINGS = `${HOME}/old/settings.json`

const plugin = (name: string, marketplaceName: string, marketplaceKind: string) => ({ name, marketplaceName, marketplaceKind })

export const files = (): Record<string, string> => ({
  [`${C}/settings.json`]: JSON.stringify({ enabledPlugins: { 'here@acme': true, 'off@acme': false } }),
  [`${C}/agent-skill-manager.json`]: JSON.stringify({ matches: { matched: { repo: 'pat/matched', marketplace: 'matched-market', plugin: 'matched-plugin' } } }),
  [OLD_SETTINGS]: JSON.stringify({
    enabledPlugins: { 'older@tools': true, 'folder@desk': true },
    extraKnownMarketplaces: {
      tools: { source: { source: 'github', repo: 'pat/tools-agent' } },
      desk: { source: { source: 'directory', path: `${HOME}/desk` } },
    },
  }),
  [`${C}/plugins/synced/a1/manifest.json`]: JSON.stringify({
    plugins: [
      plugin('uploaded', 'My Uploads', 'account_uploads'),
      plugin('matched', 'My Uploads', 'account_uploads'),
      plugin('labelled', 'tools-agent', 'account_marketplace'),
      plugin('unknown', 'nowhere', 'account_marketplace'),
      plugin('directory-one', 'anthropic-plugin-directory', 'other_catalog'),
    ],
  }),
  [`${C}/skills/synced/a1/manifest.json`]: JSON.stringify({
    skills: [
      { name: 'pdf', source: 'anthropic' },
      { name: 'account-only', source: 'anthropic-example' },
    ],
  }),
  [`${C}/skills/mine/SKILL.md`]: 'local',
  [`${HOME}/work/.claude/skills/ours/SKILL.md`]: 'project',
})

const CLAUDE = {
  'claude plugin list --json': JSON.stringify([{ id: 'here@acme' }, { id: 'cc-plugin-x@builtin' }]),
  'claude plugin marketplace list --json': JSON.stringify([{ name: 'acme', source: 'github', repo: 'acme/plugins' }]),
}

export const commands = (): Record<string, string> => ({
  ...CLAUDE,
  'curl -fsSL --max-time 30 https://raw.githubusercontent.com/anthropics/skills/main/.claude-plugin/marketplace.json':
    JSON.stringify({ name: 'anthropic-agent-skills', plugins: [{ name: 'document-skills', skills: ['./skills/pdf'] }] }),
  'codex plugin list --json': JSON.stringify({
    installed: [
      { name: 'here', marketplaceName: 'acme', marketplaceSource: { sourceType: 'git', source: 'https://github.com/acme/plugins.git' } },
      { name: 'bundled', marketplaceName: 'openai', marketplaceSource: { sourceType: 'local', source: '/x' } },
    ],
  }),
})
