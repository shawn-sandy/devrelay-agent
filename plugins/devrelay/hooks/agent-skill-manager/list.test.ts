import { expect, test } from 'claude-code/testing'

import { computer } from '../../tests/fixtures/computer'
import { commands, files, HOME, LIST, OLD_SETTINGS } from '../../tests/fixtures/machine'
import { readList } from './list'
import { same } from './status'

const save = (args: string) => ({ command: 'agent-skill-manager', args, origin: { kind: 'composer' }, presentation: { isFullscreen: true, columns: 120 } }) as const

const from = (repo: string, marketplace: string, plugin: string) => ({ source: { repo, marketplace, plugin } })

test('the saved list holds every plugin and skill, with its source', async ($, on) => {
  const disk = computer(on)

  const answer = await $.command.run(save(`save ${OLD_SETTINGS}`))

  expect(answer.text).toContain(`Saved 14 items to ${LIST}.`)
  const list = readList(disk[LIST]!)!
  expect(list.saved).toBe('2030-01-02')
  const got = Object.fromEntries(list.items.map(item => [`${item.tool} ${item.kind} ${item.name}`, item.source ? { source: item.source } : item.manual]))
  expect(got).toEqual({
    'claude plugin directory-one': 'from the Anthropic directory; add it on claude.ai',
    'claude plugin folder': 'its marketplace is a folder on one computer',
    'claude plugin here': from('acme/plugins', 'acme', 'here'),
    'claude plugin labelled': from('pat/tools-agent', 'tools', 'labelled'),
    'claude plugin matched': from('pat/matched', 'matched-market', 'matched-plugin'),
    'claude plugin older': from('pat/tools-agent', 'tools', 'older'),
    'claude plugin unknown': 'no repository is recorded for the marketplace "nowhere"',
    'claude plugin uploaded': 'uploaded to your account; download it from claude.ai',
    'claude skill account-only': 'comes with your claude.ai account',
    'claude skill mine': 'a local skill: copy its folder',
    'claude skill ours': 'a project skill: copy its folder',
    'claude skill pdf': from('anthropics/skills', 'anthropic-agent-skills', 'document-skills'),
    'codex plugin bundled': 'Codex records no repository for it',
    'codex plugin here': from('https://github.com/acme/plugins.git', 'acme', 'here'),
  })
  const here = list.items.find(item => item.tool === 'claude' && item.name === 'here')!
  expect(here.inCodex).toBe(true)
  expect(here.from).toEqual(['this computer'])
})

test('a later save keeps what the old settings added', async ($, on) => {
  const disk = computer(on)
  await $.command.run(save(`save ${OLD_SETTINGS}`))

  await $.command.run(save('save'))

  const older = readList(disk[LIST]!)!.items.find(item => item.name === 'older')!
  expect(older.from).toEqual(['old settings'])
  expect(older.source?.repo).toBe('pat/tools-agent')
})

test('an account list in an unknown layout saves nothing', async ($, on) => {
  const disk = files()
  disk[`${HOME}/.claude/plugins/synced/a1/manifest.json`] = JSON.stringify({ items: [] })
  disk[LIST] = 'earlier'
  computer(on, disk)

  const answer = await $.command.run(save('save'))

  expect(answer.text).toContain('Nothing was saved')
  expect(disk[LIST]).toBe('earlier')
})

test('the list opened without the mod shows the commands to copy', async ($, on) => {
  const disk = computer(on)

  await $.command.run(save(`save ${OLD_SETTINGS}`))

  const page = disk[LIST]!
  expect(page).toContain('### here (plugin, also used in Codex)\n\n```bash\nclaude plugin marketplace add acme/plugins\nclaude plugin install here@acme\n```')
  expect(page).toContain('codex plugin marketplace add https://github.com/acme/plugins.git\ncodex plugin add here@acme\n')
  expect(page).toContain('- uploaded (plugin), Claude Code: uploaded to your account; download it from claude.ai')
  expect(page).toContain('- mine (skill), Claude Code: a local skill: copy its folder')
})

test('the saved list holds no secret, email address or home path', async ($, on) => {
  // Put together here so that no scanner takes the source file to hold a key.
  const key = `sk-${'a1'.repeat(12)}`
  const email = 'pat.doe@corp.io'
  const disk = files()
  disk[`${HOME}/.claude/plugins/synced/a1/manifest.json`] = JSON.stringify({
    plugins: [key, email, `${HOME}/private/market`, '/home/sam/market'].map((marketplaceName, at) => ({
      name: `planted-${at}`,
      marketplaceName,
      marketplaceKind: 'account_marketplace',
    })),
  })
  disk[`${HOME}/.claude/settings.json`] = JSON.stringify({
    enabledPlugins: { 'signed@closed': true, [`${email}@closed`]: true, 'token@keyed': true },
    extraKnownMarketplaces: {
      closed: { source: { source: 'git', url: 'https://pat:hunter2hunter2@git.example/a.git' } },
      keyed: { source: { source: 'github', repo: `pat/${key}` } },
    },
  })
  computer(on, disk)

  await $.command.run(save('save'))

  const page = disk[LIST]!
  for (const planted of [key, email, HOME, '/home/sam', 'hunter2']) expect(page).not.toContain(planted)
  expect(page).toContain('planted-3')
  expect(readList(page)!.items.filter(item => item.name === 'signed' || item.name === 'token').map(item => item.source)).toEqual([undefined, undefined])
})

test('without Codex the list is saved and says so', async ($, on) => {
  const run = commands()
  delete run['codex plugin list --json']
  const disk = computer(on, files(), run)

  const answer = await $.command.run(save('save'))

  expect(answer.text).toContain('Codex was not found')
  expect(readList(disk[LIST]!)!.items.filter(item => item.tool === 'codex')).toEqual([])
})

test('a source found through the old settings stays on the next save', async ($, on) => {
  const disk = computer(on)
  await $.command.run(save(`save ${OLD_SETTINGS}`))

  await $.command.run(save('save'))

  const labelled = readList(disk[LIST]!)!.items.filter(item => item.name === 'labelled')
  expect(labelled.map(item => item.source?.repo)).toEqual(['pat/tools-agent'])
})

const noAccount = () => Object.fromEntries(Object.entries(files()).filter(([path]) => !path.includes('/synced/')))

test('a computer with no account list still saves what it has, and says so', async ($, on) => {
  const disk = computer(on, noAccount())

  const answer = await $.command.run(save('save'))

  expect(answer.text).toContain('No account list of plugins is on this computer')
  expect(readList(disk[LIST]!)!.items.map(item => item.name)).toContain('mine')
})

test('an account list that has gone since the last save saves nothing', async ($, on) => {
  const disk = files()
  computer(on, disk)
  await $.command.run(save('save'))
  const earlier = disk[LIST]
  for (const path of Object.keys(disk)) if (path.includes('/synced/')) delete disk[path]

  const answer = await $.command.run(save('save'))

  expect(answer.text).toContain('Nothing was saved')
  expect(disk[LIST]).toBe(earlier)
})

test('an address that holds a sign-in is not saved, wherever it was recorded', async ($, on) => {
  const signed = 'https://tok3nvalue@git.example/a.git'
  const disk = files()
  disk[`${HOME}/.claude/agent-skill-manager.json`] = JSON.stringify({ matches: { matched: { repo: signed, marketplace: 'm', plugin: 'matched' } } })
  const run = commands()
  run['codex plugin list --json'] = JSON.stringify({
    installed: [{ name: 'here', marketplaceName: 'acme', marketplaceSource: { sourceType: 'git', source: signed } }],
  })
  computer(on, disk, run)

  await $.command.run(save('save'))

  expect(disk[LIST]).not.toContain('tok3nvalue')
})

test('same-named plugins from two marketplaces stay two entries', async ($, on) => {
  const disk = files()
  disk[`${HOME}/.claude/settings.json`] = JSON.stringify({ enabledPlugins: { 'twin@one': true, 'twin@two': true } })
  computer(on, disk)

  await $.command.run(save('save'))

  expect(readList(disk[LIST]!)!.items.filter(item => item.name === 'twin').length).toBe(2)
})

test('an account folder without its list saves nothing', async ($, on) => {
  const disk = files()
  disk[`${HOME}/.claude/plugins/synced/a2/manifest.json`] = '{}'
  disk[LIST] = 'earlier'
  computer(on, disk)

  const answer = await $.command.run(save('save'))

  expect(answer.text).toContain('Nothing was saved')
  expect(disk[LIST]).toBe('earlier')
})

test('a hidden file beside the account folders is not an account', async ($, on) => {
  const disk = files()
  disk[`${HOME}/.claude/plugins/synced/.DS_Store`] = 'x'
  computer(on, disk)

  const answer = await $.command.run(save('save'))

  expect(answer.text).toContain('Saved ')
})

test('letter case matters in a repository address only off GitHub', () => {
  expect(same('https://github.com/Pat/Tools.git')).toBe(same('pat/tools'))
  expect(same('https://git.example/Team/Tools.git') === same('https://git.example/team/tools.git')).toBe(false)
})

test('a list saved under the old fence is still read, and the next save renames it', async ($, on) => {
  const disk = computer(on)
  await $.command.run(save(`save ${OLD_SETTINGS}`))
  disk[LIST] = disk[LIST]!.replace('```json agent-skill-manager', '```json your-skills')

  await $.command.run(save('save'))

  expect(disk[LIST]).toContain('```json agent-skill-manager\n')
  expect(readList(disk[LIST]!.replace('```json agent-skill-manager', '```json your-skills'))!.items.map(item => item.name)).toContain('older')
  expect(readList(disk[LIST]!)!.items.map(item => item.name)).toContain('older')
})

test('matches are still read from the earlier file name, and the new name wins', async ($, on) => {
  const disk = files()
  const matches = (plugin: string) => JSON.stringify({ matches: { matched: { repo: 'pat/matched', marketplace: 'm', plugin } } })
  delete disk[`${HOME}/.claude/agent-skill-manager.json`]
  disk[`${HOME}/.claude/your-skills.json`] = matches('earlier')
  computer(on, disk)
  const found = () => readList(disk[LIST]!)!.items.find(item => item.name === 'matched')!.source?.plugin

  await $.command.run(save('save'))
  expect(found()).toBe('earlier')

  disk[`${HOME}/.claude/agent-skill-manager.json`] = matches('newer')
  await $.command.run(save('save'))
  expect(found()).toBe('newer')
})
