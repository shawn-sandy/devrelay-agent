import { expect, mock, test } from 'claude-code/testing'
import type { Engine } from 'claude-code/testing'

import { computer } from '../../tests/fixtures/computer'
import { commands, files, HOME, LIST } from '../../tests/fixtures/machine'
import { renderList } from './list'
import type { Item } from './list'

export const PANE = {
  plugin: 'devrelay',
  component: 'Pane',
  requestId: 'agent-skill-manager',
  props: { title: 'Agent Skill Manager', isFocused: true, bodyColumns: 80, placement: 'dock', scroll: { offset: 0, bodyRows: 40 }, view: {} },
} as const

const TYPED = { wait: false, origin: { kind: 'composer' } } as const
export const OPEN = { command: 'agent-skill-manager', args: '', origin: { kind: 'composer' }, presentation: { isFullscreen: true, columns: 120 } } as const

const source = (repo: string, marketplace: string, plugin: string) => ({ source: { repo, marketplace, plugin } })
const item = (name: string, rest: Partial<Item>): Item => ({ tool: 'claude', kind: 'plugin', name, from: ['this computer'], ...rest })

/** One item of each kind. */
export const ITEMS: Item[] = [
  item('fresh', source('acme/fresh', 'fresh-market', 'fresh')),
  item('here', source('acme/plugins', 'acme', 'here')),
  item('clash', source('someone/else', 'acme', 'clash')),
  item('elsewhere', { manual: 'uploaded to your account; download it from claude.ai' }),
  item('mine', { kind: 'skill', manual: 'a local skill: copy its folder' }),
  item('theirs', { kind: 'skill', manual: 'a project skill: copy its folder' }),
  item('codex-fresh', { tool: 'codex', ...source('acme/fresh', 'fresh-market', 'codex-fresh') }),
]

export const disk = (items: Item[] = ITEMS) => ({ ...files(), [LIST]: renderList({ version: 1, saved: '2030-01-02', items, notes: [] }) })

export const answers = (): Record<string, string> => ({
  ...commands(),
  'codex --version': 'codex-cli 1.0',
  'codex plugin marketplace list --json': JSON.stringify({ marketplaces: [] }),
})

test('the phrase opens the panel, empties the prompt and is not sent on', async ($, on) => {
  const opened: string[] = []
  const filled: string[] = []
  computer(on, disk(), answers(), false)
  const clock = mock.clock(on)
  on('ui.open', (_, e) => {
    opened.push(e.id)
    return { value: { isPlaced: true } }
  })
  on('prompt.read', () => ({ value: { text: 'show me skills', cursor: 14 } }))
  on('prompt.fill', (_, e) => {
    filled.push(e.text)
    return { isFilled: true }
  })
  on('prompt.submit', (_, e) => ({ text: e.text }))

  expect((await $.prompt.submit({ ...TYPED, text: ' Show me my skills. ' })).drop).toBe('Opened Agent Skill Manager.')
  await clock.advance(200)

  expect(filled).toEqual([''])
  expect(opened).toEqual(['agent-skill-manager', 'agent-skill-manager'])
})

test('another prompt passes through', async ($, on) => {
  let opened = 0
  on('ui.open', () => {
    opened += 1
    return { value: { isPlaced: true } }
  })
  on('prompt.submit', (_, e) => ({ text: e.text }))

  for (const text of ['show me the logs', 'show me skills for writing tests']) {
    expect((await $.prompt.submit({ ...TYPED, text })).text).toBe(text)
  }
  expect(opened).toBe(0)
})

test('each item shows installed, installable or why not', async ($, on) => {
  computer(on, disk(), answers())
  on('ui.open', () => ({ value: { isPlaced: true } }))
  await $.command.run(OPEN)

  const ui = await $.ui.mount({ ...PANE, surface: 'terminal' })
  const words = async () => (await ui.findAll({ type: 'Text' })).map(found => found.text).join('\n')

  expect(await words()).toContain('List saved 2030-01-02.')
  expect(await words()).toContain('fresh (plugin)')
  expect(await words()).toContain('codex-fresh (Codex)')
  expect(await words()).not.toContain('elsewhere')
  await ui.press({ key: 'installed' })
  expect(await words()).toContain('here (plugin)')
  expect(await words()).toContain('mine (skill)')
  await ui.press({ key: 'manual' })
  expect(await words()).toContain('uploaded to your account')
  expect(await words()).toContain('a project skill')
  expect(await words()).toContain('flagged: the marketplace "acme"')
  expect(await ui.findAll({ type: 'Button', text: /Install / })).toEqual([])
})

test('a list file elsewhere is read, and a missing one is said', async ($, on) => {
  computer(on, { ...disk(), [`${HOME}/.claude/agent-skill-manager.json`]: JSON.stringify({ listPath: '~/elsewhere.md' }) }, answers())
  on('ui.open', () => ({ value: { isPlaced: true } }))
  await $.command.run(OPEN)

  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })

  expect(await ui.find({ type: 'Text', text: /No list saved yet/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: `${HOME}/elsewhere.md` })).toBeDefined()
})

/** Marketplaces as `claude` would hold them: an add puts one there, and each command run is recorded. */
export function installer(on: Parameters<typeof computer>[0], fail: Record<string, string> = {}, markets: Record<string, string> = { acme: 'acme/plugins' }) {
  const ran: string[] = []
  const table = { ...answers() }
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('process.run', (_, e) => {
    const line = e.argv.join(' ')
    const [, repo] = /plugin marketplace add (\S+)$/.exec(line) ?? []
    const installs = /plugin (?:install|add) \S+@\S+$/.test(line)
    if (repo || installs) ran.push(line)
    if (repo && !(line in fail)) markets[`${repo.split('/').pop()!}-market`] = repo
    if (line === 'claude plugin marketplace list --json') {
      table[line] = JSON.stringify(Object.entries(markets).map(([name, at]) => ({ name, source: 'github', repo: at })))
    }
    if (line === 'codex plugin marketplace list --json') {
      const listed = Object.entries(markets).map(([name, at]) => ({ name, marketplaceSource: { sourceType: 'git', source: at } }))
      table[line] = JSON.stringify({ marketplaces: listed })
    }
    const failed = fail[line]
    const stdout = repo || installs ? '' : table[line]
    return { value: { exitCode: failed !== undefined || stdout === undefined ? 1 : 0, stdout: stdout ?? '', stderr: failed ?? '', isStdoutTruncated: false, isStderrTruncated: false } }
  })
  return ran
}

export const words = async (ui: { findAll: (query: { type: 'Text' }) => Promise<{ text: string }[]> }) =>
  (await ui.findAll({ type: 'Text' })).map(found => found.text).join('\n')

test('cancel runs nothing, and confirm adds the marketplace and installs', async ($, on) => {
  computer(on, disk(), answers(), true, false)
  const ran = installer(on)
  await $.command.run(OPEN)
  const ui = await $.ui.mount({ ...PANE, surface: 'terminal' })

  await ui.press({ key: 'install:claude:fresh:fresh-market' })
  expect(await words(ui)).toContain('claude plugin marketplace add acme/fresh\n')
  expect(await words(ui)).toContain('claude plugin install fresh@fresh-market')
  await ui.press({ key: 'cancel' })
  expect(ran).toEqual([])

  await ui.press({ key: 'install:claude:fresh:fresh-market' })
  await ui.press({ key: 'confirm' })
  expect(ran).toEqual(['claude plugin marketplace add acme/fresh', 'claude plugin install fresh@fresh-market'])
  expect(await words(ui)).toContain('Installed fresh.')
})

test('a Codex item is installed with the Codex program found on this computer', async ($, on) => {
  computer(on, disk(), answers(), true, false)
  const ran = installer(on)
  await $.command.run(OPEN)
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })

  await ui.press({ key: 'install:codex:codex-fresh:fresh-market' })
  expect(await words(ui)).toContain('codex plugin add codex-fresh@fresh-market')
  await ui.press({ key: 'confirm' })

  expect(ran).toEqual(['codex plugin marketplace add acme/fresh', 'codex plugin add codex-fresh@fresh-market'])
  expect(await words(ui)).toContain('Installed codex-fresh.')
})

const RAN_ADD = 'claude plugin marketplace add acme/fresh'
const RAN_INSTALL = 'claude plugin install fresh@fresh-market'

/** Opens the panel over the given pretend computer. */
async function panel($: Engine) {
  await $.command.run(OPEN)
  return $.ui.mount({ ...PANE, surface: 'terminal' })
}

test('a missing list is said, and nothing is run', async ($, on) => {
  computer(on, files(), answers(), true, false)
  const ran = installer(on)
  const ui = await panel($)

  expect(await words(ui)).toContain('No list saved yet.')
  expect(await ui.findAll({ type: 'Button' })).toEqual([])
  expect(ran).toEqual([])
})

test('a file without the data is said to be unreadable', async ($, on) => {
  computer(on, { ...files(), [LIST]: '# Mine\n' }, answers(), true, false)
  installer(on)

  expect(await words(await panel($))).toContain('The list could not be read.')
})

test('without Codex, its items say so and have no Install button', async ($, on) => {
  computer(on, disk(), answers(), true, false)
  const table = installer(on, { 'codex --version': 'not found', '/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex --version': 'not found' })
  const ui = await panel($)

  expect(await ui.find({ key: 'install:codex:codex-fresh:fresh-market' })).toBeUndefined()
  await ui.press({ key: 'manual' })
  expect(await words(ui)).toContain('Codex was not found on this computer')
  expect(table).toEqual([])
})

test('a repository without access installs nothing and says what git said', async ($, on) => {
  computer(on, disk(), answers(), true, false)
  const ran = installer(on, { [RAN_ADD]: 'fatal: could not read Username for https://github.com' })
  const ui = await panel($)

  await ui.press({ key: 'install:claude:fresh:fresh-market' })
  await ui.press({ key: 'confirm' })

  expect(ran).toEqual([RAN_ADD])
  expect(await words(ui)).toContain('The marketplace could not be added, so nothing was installed.')
  expect(await words(ui)).toContain('could not read Username')
})

test('a blocked source shows the refusal and is not worked around', async ($, on) => {
  computer(on, disk(), answers(), true, false)
  const ran = installer(on, { [RAN_ADD]: 'This marketplace source is blocked by enterprise policy.' })
  const ui = await panel($)

  await ui.press({ key: 'install:claude:fresh:fresh-market' })
  await ui.press({ key: 'confirm' })

  expect(ran).toEqual([RAN_ADD])
  expect(await words(ui)).toContain('blocked by enterprise policy')
})

test('a marketplace that comes to point elsewhere is flagged, not installed from', async ($, on) => {
  computer(on, disk(), answers(), true, false)
  const markets: Record<string, string> = { acme: 'acme/plugins' }
  const ran = installer(on, {}, markets)
  const ui = await panel($)
  await ui.press({ key: 'install:claude:fresh:fresh-market' })
  markets['fresh-market'] = 'someone/else'

  await ui.press({ key: 'confirm' })

  expect(ran).toEqual([])
  expect(await words(ui)).toContain('Nothing was installed: flagged.')
})

test('a failure after the marketplace was added says so and how to remove it', async ($, on) => {
  computer(on, disk(), answers(), true, false)
  const ran = installer(on, { [RAN_INSTALL]: 'Plugin "fresh" not found' })
  const ui = await panel($)

  await ui.press({ key: 'install:claude:fresh:fresh-market' })
  await ui.press({ key: 'confirm' })

  expect(ran).toEqual([RAN_ADD, RAN_INSTALL])
  expect(await words(ui)).toContain('fresh did not install.')
  expect(await words(ui)).toContain('claude plugin marketplace remove fresh-market')
})

test('a list edited to carry shell syntax offers no Install', async ($, on) => {
  const bad = item('bad', source('acme/x; rm -rf ~', 'm', 'bad'))
  const flag = item('flag', source('acme/fine', 'm', '--accept-command'))
  computer(on, disk([bad, flag]), answers(), true, false)
  installer(on)
  const ui = await panel($)

  expect(await ui.findAll({ type: 'Button', text: /Install$/ })).toEqual([])
  await ui.press({ key: 'manual' })
  expect(await words(ui)).toContain('cannot be used in a command')
})
