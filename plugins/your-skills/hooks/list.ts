// The saved list: where every plugin and skill comes from, gathered from this computer and written to one file.
import type { EngineInterface } from 'claude-code'

export type Source = { repo: string; marketplace: string; plugin: string }
export type Item = {
  tool: 'claude' | 'codex'
  kind: 'plugin' | 'skill'
  name: string
  from: string[]
  source?: Source
  manual?: string
  inCodex?: true
}
export type SkillList = { version: 1; saved: string; items: Item[]; notes: string[] }

const OLD = 'old settings'
const BUNDLES = 'https://raw.githubusercontent.com/anthropics/skills/main/.claude-plugin/marketplace.json'
const CODEX = ['codex', '/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex']
// Names and addresses end up in commands people paste into a shell, so nothing with shell syntax passes.
const NAME = /^[A-Za-z0-9][A-Za-z0-9._-]*$/
const REPO = /^(?:[A-Za-z0-9][\w.-]*\/[\w.-]+|(?:https:\/\/|ssh:\/\/|git@)[\w.@:/~%+-]+)$/

class Stop extends Error {}

const record = (value: unknown): Record<string, unknown> =>
  value && typeof value === 'object' && !Array.isArray(value) ? (value as Record<string, unknown>) : {}
const text = (value: unknown): string => (typeof value === 'string' ? value : '')

function parse(raw: string, what: string): unknown {
  try {
    return JSON.parse(raw)
  } catch {
    throw new Stop(`${what} is not valid JSON.`)
  }
}

/** A marketplace's address as `marketplace add` takes it; null for a folder or file on one computer. */
function address(source: unknown): string | null {
  const from = record(source)
  if (from.source === 'github') return text(from.repo) || null
  if (from.source === 'git' || from.source === 'url') return text(from.url) || null
  return null
}

/** Every address recorded for each marketplace name. */
type Known = Map<string, Set<string | null>>

function note(known: Known, name: string, repo: string | null): void {
  known.set(name, (known.get(name) ?? new Set()).add(repo))
}

const base = (repo: string): string => repo.replace(/\/+$/, '').replace(/\.git$/, '').split(/[/:]/).pop()!.toLowerCase()

export function resolve(known: Known, label: string, plugin: string): { source: Source } | { manual: string } {
  let names = known.has(label) ? [label] : []
  // The account names some marketplaces after their repository.
  if (!names.length) {
    names = [...known.keys()].filter(name => [...known.get(name)!].some(repo => repo && base(repo) === label.toLowerCase()))
  }
  if (!names.length) return { manual: `no repository is recorded for the marketplace "${label}"` }
  const repos = new Set(names.flatMap(name => [...known.get(name)!]))
  if (names.length > 1 || repos.size > 1) return { manual: `different sources are recorded for the marketplace "${label}"` }
  const repo = [...repos][0]
  if (!repo) return { manual: 'its marketplace is a folder on one computer' }
  if (!REPO.test(repo) || !NAME.test(names[0]!) || !NAME.test(plugin)) return { manual: 'its recorded source cannot be used in a command' }
  return { source: { repo, marketplace: names[0]!, plugin } }
}

async function json($: EngineInterface, path: string): Promise<unknown> {
  return (await $.fs.exists(path)) ? parse(await $.fs.read(path), path) : undefined
}

async function run($: EngineInterface, argv: string[]): Promise<string | null> {
  try {
    const ran = await $.process.run(argv, { timeoutMs: 60000 })
    return ran.exitCode === 0 && !ran.isStdoutTruncated ? ran.stdout : null
  } catch {
    return null
  }
}

/** The account's manifests under a synced folder. The layout is undocumented, so an unexpected one stops the save. */
async function synced($: EngineInterface, folder: string, key: 'plugins' | 'skills'): Promise<Record<string, unknown>[]> {
  const found: Record<string, unknown>[] = []
  let manifests = 0
  const accounts = (await $.fs.exists(folder)) ? await $.fs.list(folder) : []
  for (const account of accounts) {
    const manifest = record(await json($, `${folder}/${account.name}/manifest.json`))
    if (!Object.keys(manifest).length) continue
    const rows = manifest[key]
    if (!Array.isArray(rows) || rows.some(row => !text(record(row).name))) {
      throw new Stop(`The account's list of ${key} under ${folder} has a layout this version does not know.`)
    }
    manifests += 1
    found.push(...rows.map(record))
  }
  if (!manifests) throw new Stop(`No account list of ${key} was found under ${folder}. Claude Code may have moved it.`)
  return found
}

async function skillNames($: EngineInterface, folder: string): Promise<string[]> {
  if (!(await $.fs.exists(folder))) return []
  const names: string[] = []
  for (const entry of await $.fs.list(folder)) {
    if (entry.name === 'synced' || entry.name.startsWith('.') || entry.kind === 'file') continue
    if (await $.fs.exists(`${folder}/${entry.name}/SKILL.md`)) names.push(entry.name)
  }
  return names
}

function merge(items: Item[]): Item[] {
  const merged = new Map<string, Item>()
  for (const item of items) {
    const key = [item.tool, item.kind, item.name, item.source?.marketplace ?? ''].join('|')
    const same = merged.get(key)
    if (same) same.from = [...new Set([...same.from, ...item.from])]
    else merged.set(key, item)
  }
  return [...merged.values()].sort((a, b) => a.tool.localeCompare(b.tool) || a.kind.localeCompare(b.kind) || a.name.localeCompare(b.name))
}

const FENCE = '```json your-skills'

export function readList(markdown: string): SkillList | null {
  const start = markdown.indexOf(`\n${FENCE}\n`)
  const end = markdown.indexOf('\n```\n', start + FENCE.length)
  if (start < 0 || end < 0) return null
  try {
    const list = JSON.parse(markdown.slice(start + FENCE.length + 2, end)) as SkillList
    return list.version === 1 && Array.isArray(list.items) ? list : null
  } catch {
    return null
  }
}

export function renderList(list: SkillList): string {
  const rows = list.items.map(item => `- ${item.name} (${item.tool} ${item.kind})`)
  return [
    '# My skills and plugins',
    '',
    `Saved ${list.saved}. ${list.items.length} items.`,
    '',
    ...list.notes.map(line => `> ${line}`),
    '',
    ...rows,
    '',
    FENCE,
    JSON.stringify(list, null, 1),
    '```',
    '',
  ].join('\n')
}

async function gather($: EngineInterface, config: string, home: string, oldPath: string): Promise<SkillList> {
  const items: Item[] = []
  const notes: string[] = []
  const known: Known = new Map()
  const expand = (path: string) => path.replace(/^~(?=\/|$)/, home)
  // Kept beside the settings, outside every folder agent sync reads.
  const mine = record(await json($, `${config}/your-skills.json`))
  const matches = record(mine.matches)
  const oldFile = expand(oldPath || text(mine.oldSettings))

  const settings = record(await json($, `${config}/settings.json`))
  const old = oldFile ? await json($, oldFile) : undefined
  if (oldFile && old === undefined) throw new Stop(`${oldFile} does not exist.`)

  const listed = await run($, ['claude', 'plugin', 'list', '--json'])
  const markets = await run($, ['claude', 'plugin', 'marketplace', 'list', '--json'])
  if (listed === null || markets === null) throw new Stop('`claude plugin list` did not answer.')
  for (const row of parse(markets, 'The marketplace list') as unknown[]) {
    note(known, text(record(row).name), address(row))
  }
  for (const file of [settings, record(old)]) {
    for (const [name, value] of Object.entries(record(file.extraKnownMarketplaces))) {
      note(known, name, address(record(value).source))
    }
  }

  const local = (parse(listed, 'The plugin list') as unknown[]).map(row => ({ id: text(record(row).id), from: 'this computer' }))
  for (const [file, from] of [[settings, 'this computer'], [record(old), OLD]] as const) {
    for (const [id, on] of Object.entries(record(file.enabledPlugins))) if (on === true) local.push({ id, from })
  }
  for (const { id, from } of local) {
    const at = id.lastIndexOf('@')
    const name = id.slice(0, at)
    const marketplace = id.slice(at + 1)
    if (at < 1 || marketplace === 'builtin') continue
    const found = known.has(marketplace)
      ? resolve(known, marketplace, name)
      : { manual: `no repository is recorded for the marketplace "${marketplace}"` }
    items.push({ tool: 'claude', kind: 'plugin', name, from: [from], ...found })
  }

  for (const row of await synced($, `${config}/plugins/synced`, 'plugins')) {
    const name = text(row.name)
    const item: Item = { tool: 'claude', kind: 'plugin', name, from: ['account'] }
    if (row.marketplaceKind === 'account_uploads') {
      const match = record(matches[name])
      const source = { repo: text(match.repo), marketplace: text(match.marketplace), plugin: text(match.plugin) }
      if (REPO.test(source.repo) && NAME.test(source.marketplace) && NAME.test(source.plugin)) item.source = source
      else item.manual = 'uploaded to your account; download it from claude.ai'
    } else if (row.marketplaceName === 'anthropic-plugin-directory') {
      item.manual = 'from the Anthropic directory; add it on claude.ai'
    } else {
      Object.assign(item, resolve(known, text(row.marketplaceName), name))
    }
    items.push(item)
  }

  const skills = await synced($, `${config}/skills/synced`, 'skills')
  const bundleText = await run($, ['curl', '-fsSL', '--max-time', '30', BUNDLES])
  const bundles = record(bundleText === null ? undefined : parse(bundleText, 'The anthropics/skills list'))
  const inBundle = new Map<string, string>()
  for (const bundle of (Array.isArray(bundles.plugins) ? bundles.plugins : []).map(record)) {
    for (const path of Array.isArray(bundle.skills) ? bundle.skills : []) {
      inBundle.set(text(path).split('/').pop()!, text(bundle.name))
    }
  }
  if (bundleText === null) notes.push('The anthropics/skills list could not be read, so no Anthropic skill has an install source.')
  for (const row of skills) {
    const name = text(row.name)
    const bundle = text(row.source).startsWith('anthropic') ? inBundle.get(name) : undefined
    items.push({
      tool: 'claude',
      kind: 'skill',
      name,
      from: ['account'],
      ...(bundle && NAME.test(bundle) && NAME.test(text(bundles.name))
        ? { source: { repo: 'anthropics/skills', marketplace: text(bundles.name), plugin: bundle } }
        : { manual: 'comes with your claude.ai account' }),
    })
  }

  const project = `${await $.session.cwd()}/.claude/skills`
  for (const [folder, from] of [[`${config}/skills`, 'local skill'], [project, 'project skill']] as const) {
    if (from === 'project skill' && folder === `${config}/skills`) continue
    for (const name of await skillNames($, folder)) {
      items.push({ tool: 'claude', kind: 'skill', name, from: [from], manual: `a ${from}: copy its folder` })
    }
  }

  let codex: string | null = null
  for (const program of CODEX) {
    codex = await run($, [program, 'plugin', 'list', '--json'])
    if (codex !== null) break
  }
  if (codex === null) notes.push('Codex was not found or did not answer, so no Codex item is listed.')
  const inCodex = new Set<string>()
  const installed = record(codex === null ? undefined : parse(codex, 'The Codex plugin list')).installed
  for (const row of (Array.isArray(installed) ? installed : []).map(record)) {
    const name = text(row.name)
    const marketplace = text(row.marketplaceName)
    const market = record(row.marketplaceSource)
    const repo = market.sourceType === 'git' ? text(market.source) : ''
    const usable = REPO.test(repo) && NAME.test(marketplace) && NAME.test(name)
    inCodex.add(name)
    items.push({
      tool: 'codex',
      kind: 'plugin',
      name,
      from: ['codex'],
      ...(usable
        ? { source: { repo, marketplace, plugin: name } }
        : { manual: 'Codex records no repository for it' }),
    })
  }
  for (const item of items) if (item.tool === 'claude' && inCodex.has(item.name)) item.inCodex = true

  const saved = new Date(await $.clock.now()).toISOString().slice(0, 10)
  return { version: 1, saved, items: merge(items), notes }
}

export async function saveList($: EngineInterface, oldPath: string): Promise<string> {
  const home = (await $.env.get('HOME')) ?? ''
  const config = (await $.env.get('CLAUDE_CONFIG_DIR')) || `${home}/.claude`
  const path = `${config}/reference/my-skills.md`
  try {
    const list = await gather($, config, home, oldPath)
    // The old computer's settings are read once: a later save keeps what they added.
    const before = (await $.fs.exists(path)) ? readList(await $.fs.read(path)) : null
    const kept = (before?.items ?? []).filter(item => item.from.includes(OLD)).map(item => ({ ...item, from: [OLD] }))
    list.items = merge([...list.items, ...kept])
    await $.fs.write(path, renderList(list))
    return [`Saved ${list.items.length} items to ${path}.`, ...list.notes].join('\n')
  } catch (error) {
    if (!(error instanceof Stop)) throw error
    return `Nothing was saved, so an earlier list is unchanged. ${error.message}`
  }
}
