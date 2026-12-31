// Where each item of the list stands on this computer: installed, installable, or why not.
import type { EngineInterface } from 'claude-code'

import { address, CODEX, folders, json, readList, record, run, skillNames, text } from './list'
import type { Item, SkillList } from './list'

export type Status = 'installable' | 'installed' | 'manual'
export type Row = { item: Item; status: Status; note: string }
export type Loaded =
  | { phase: 'ready'; path: string; saved: string; rows: Row[]; notes: string[] }
  | { phase: 'missing' | 'unreadable'; path: string }

export type Computer = {
  /** `plugin@marketplace` of everything installed, by tool. */
  installed: { claude: Set<string>; codex: Set<string> }
  /** Marketplace name to address, by tool; null is a folder on this computer. */
  markets: { claude: Map<string, string | null>; codex: Map<string, string | null> }
  codex: string | null
  codexAnswered: boolean
  account: { plugins: Set<string>; skills: Set<string> }
  skills: Set<string>
}

const rows = (raw: string | null): Record<string, unknown>[] => {
  try {
    const value = JSON.parse(raw ?? '[]')
    return (Array.isArray(value) ? value : []).map(record)
  } catch {
    return []
  }
}

const object = (raw: string | null): Record<string, unknown> => {
  try {
    return record(JSON.parse(raw ?? '{}'))
  } catch {
    return {}
  }
}

/** One spelling for the ways a GitHub repository is written. */
export const same = (address: string): string => {
  // GitHub ignores case; another host may not.
  const github = /^(?:(?:https:\/\/|ssh:\/\/git@)github\.com\/|git@github\.com:|[\w.-]+\/[\w.-]+$)/i.test(address)
  return (github ? address.toLowerCase() : address)
    .replace(/^(?:https:\/\/github\.com\/|ssh:\/\/git@github\.com\/|git@github\.com:)/, '')
    .replace(/\/+$/, '')
    .replace(/\.git$/, '')
}

export async function claudeMarkets($: EngineInterface): Promise<Map<string, string | null>> {
  const listed = rows(await run($, ['claude', 'plugin', 'marketplace', 'list', '--json']))
  return new Map(listed.map(row => [text(row.name), address(row)]))
}

export async function codexProgram($: EngineInterface): Promise<string | null> {
  for (const program of CODEX) if ((await run($, [program, '--version'])) !== null) return program
  return null
}

export async function codexMarkets($: EngineInterface, program: string): Promise<Map<string, string | null>> {
  const listed = object(await run($, [program, 'plugin', 'marketplace', 'list', '--json'])).marketplaces
  return new Map(
    (Array.isArray(listed) ? listed : []).map(record).map(row => {
      const source = record(row.marketplaceSource)
      return [text(row.name), source.sourceType === 'git' ? text(source.source) : null]
    }),
  )
}

/** The account's synced names. Only used to say what is here, so an unreadable manifest is skipped. */
async function accountNames($: EngineInterface, folder: string, key: string): Promise<Set<string>> {
  const names = new Set<string>()
  if (!(await $.fs.exists(folder))) return names
  for (const account of await $.fs.list(folder)) {
    try {
      const found = record(await json($, `${folder}/${account.name}/manifest.json`))[key]
      for (const row of Array.isArray(found) ? found : []) names.add(text(record(row).name))
    } catch {
      continue
    }
  }
  return names
}

export async function computer($: EngineInterface, config: string): Promise<Computer> {
  const plugins = rows(await run($, ['claude', 'plugin', 'list', '--json']))
  const claude = new Set(plugins.map(row => text(row.id)))
  const program = await codexProgram($)
  const listed = program === null ? null : await run($, [program, 'plugin', 'list', '--json'], 20000)
  const codex = object(listed).installed
  const project = `${await $.session.cwd()}/.claude/skills`
  return {
    installed: { claude, codex: new Set((Array.isArray(codex) ? codex : []).map(record).map(row => `${text(row.name)}@${text(row.marketplaceName)}`)) },
    markets: { claude: await claudeMarkets($), codex: program === null ? new Map() : await codexMarkets($, program) },
    codex: program,
    codexAnswered: listed !== null,
    account: {
      plugins: await accountNames($, `${config}/plugins/synced`, 'plugins'),
      skills: await accountNames($, `${config}/skills/synced`, 'skills'),
    },
    skills: new Set([...(await skillNames($, `${config}/skills`)), ...(await skillNames($, project))]),
  }
}

export function status(item: Item, here: Computer): Row {
  const installed = here.installed[item.tool]
  const has =
    (item.source && installed.has(`${item.source.plugin}@${item.source.marketplace}`)) ||
    (!item.source && item.kind === 'plugin' && [...installed].some(id => id.startsWith(`${item.name}@`))) ||
    (item.tool === 'claude' && item.kind === 'plugin' && here.account.plugins.has(item.name)) ||
    (item.tool === 'claude' && item.kind === 'skill' && (here.account.skills.has(item.name) || here.skills.has(item.name)))
  if (has) return { item, status: 'installed', note: '' }
  if (!item.source) return { item, status: 'manual', note: item.manual ?? 'no source is recorded' }
  if (item.tool === 'codex' && here.codex === null) return { item, status: 'manual', note: 'Codex was not found on this computer' }
  if (item.tool === 'codex' && !here.codexAnswered) {
    return { item, status: 'manual', note: 'Codex did not answer, so what it has is unknown' }
  }
  const { marketplace, repo } = item.source
  const markets = here.markets[item.tool]
  const there = markets.get(marketplace)
  if (markets.has(marketplace) && (!there || same(there) !== same(repo))) {
    return { item, status: 'manual', note: `flagged: the marketplace "${marketplace}" on this computer comes from somewhere else` }
  }
  return { item, status: 'installable', note: '' }
}

/** The list to read: `listPath` in agent-skill-manager.json, else the one a save writes. */
async function listFile($: EngineInterface, home: string, config: string): Promise<string> {
  const set = await json($, `${config}/agent-skill-manager.json`).catch(() => undefined)
  const named = text(record(set).listPath)
  return named ? named.replace(/^~(?=\/|$)/, home) : `${config}/reference/my-skills.md`
}

export async function load($: EngineInterface): Promise<Loaded> {
  const { home, config } = await folders($)
  const path = await listFile($, home, config)
  if (!(await $.fs.exists(path))) return { phase: 'missing', path }
  let list: SkillList | null = null
  try {
    list = readList(await $.fs.read(path))
  } catch {
    list = null
  }
  if (!list) return { phase: 'unreadable', path }
  const here = await computer($, config)
  return { phase: 'ready', path, saved: list.saved, rows: list.items.map(item => status(item, here)), notes: list.notes }
}
