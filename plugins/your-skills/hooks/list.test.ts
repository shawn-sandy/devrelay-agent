import type { On } from 'claude-code'
import { expect, test } from 'claude-code/testing'

import { commands, files, HOME, LIST, OLD_SETTINGS } from '../tests/fixtures/machine'
import { readList } from './list'

/** Stands for the computer beneath the mod: files in memory, and each command answered from a table. */
function computer(on: On, disk = files(), run = commands()) {
  const under = (folder: string) => Object.keys(disk).filter(path => path.startsWith(`${folder}/`))
  on('env.get', (_, e) => ({ value: e.name === 'HOME' ? HOME : undefined }))
  on('session.cwd', () => ({ value: `${HOME}/work` }))
  on('clock.now', () => ({ value: Date.UTC(2030, 0, 2) }))
  on('fs.exists', (_, e) => ({ value: e.path in disk || under(e.path).length > 0 }))
  on('fs.read', (_, e) => ({ value: disk[e.path]! }))
  on('fs.list', (_, e) => {
    const names = new Set(under(e.path).map(path => path.slice(e.path.length + 1).split('/')[0]!))
    return {
      value: [...names].map(name => ({ name, kind: `${e.path}/${name}` in disk ? ('file' as const) : ('dir' as const), size: 0, mtimeMs: 0, isLink: false })),
    }
  })
  on('fs.write', (_, e) => {
    disk[e.path] = e.text
    return { value: { isSet: true, version: 1 } }
  })
  on('process.run', (_, e) => {
    const stdout = run[e.argv.join(' ')]
    return { value: { exitCode: stdout === undefined ? 1 : 0, stdout: stdout ?? '', stderr: '', isStdoutTruncated: false, isStderrTruncated: false } }
  })
  return disk
}

const save = (args: string) => ({ command: 'your-skills', args, origin: { kind: 'composer' }, presentation: { isFullscreen: true, columns: 120 } }) as const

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
