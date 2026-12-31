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
  /** The marketplace of an item with no source, so two that share a name stay two. */
  market?: string
  inCodex?: true
}
export type SkillList = { version: 1; saved: string; items: Item[]; notes: string[] }

const OLD = 'old settings'
const BUNDLES = 'https://raw.githubusercontent.com/anthropics/skills/main/.claude-plugin/marketplace.json'
export const CODEX = ['codex', '/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex']
// Names and addresses end up in commands people paste into a shell, so nothing with shell syntax passes.
const NAME = /^[A-Za-z0-9][A-Za-z0-9._-]*$/
const REPO = /^(?:[A-Za-z0-9][\w.-]*\/[\w.-]+|(?:https:\/\/|ssh:\/\/|git@)[\w.@:/~%+-]+)$/

// The shapes agent sync refuses to copy, so the list holds none of them either.
const SECRET =
  /(?<![A-Za-z0-9_-])sk-[A-Za-z0-9_-]{16,}|sk_live_[A-Za-z0-9]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|glpat-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,}|xox[abprs]-[0-9A-Za-z-]{10,}/g
// `git@host` is how an SSH address starts, not a person.
const EMAIL = /(?<![\w.+-])(?!git@)[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}/g
const HOME_PATH = /(?:\/Users\/|\/home\/|[A-Za-z]:\\Users\\)(?!Shared\b)[\w.-]+/g
const SIGN_IN = /^https?:\/\/[^/]*@|^[a-z]+:\/\/[^/@]*:[^/@]*@/i

/** A source fit to be written down and run: no shell syntax and no sign-in. */
const usable = ({ repo, marketplace, plugin }: Source): boolean =>
  REPO.test(repo) && !SIGN_IN.test(repo) && NAME.test(marketplace) && NAME.test(plugin)

/** Text fit to be written down: one line, and no secret, email address or home path. */
export function redact(value: string, home: string): string {
  const plain = value.replace(/[\u0000-\u001f\u007f`]/g, ' ')
  return (home.length > 3 ? plain.split(home).join('~') : plain)
    .replace(/(:\/\/)[^/\s]*:[^/\s]*@/g, '$1***@')
    .replace(SECRET, '[removed]')
    .replace(HOME_PATH, '~')
    .replace(EMAIL, '[email removed]')
}

function scrub(item: Item, home: string): Item {
  const clean: Item = { ...item, name: redact(item.name, home), from: item.from.map(one => redact(one, home)) }
  if (item.manual) clean.manual = redact(item.manual, home)
  if (item.market) clean.market = redact(item.market, home)
  // A source that would be changed is not a source any more.
  if (item.source && Object.values(item.source).some(part => redact(part, home) !== part)) {
    delete clean.source
    clean.manual = 'its recorded source holds a secret, an address or a home path'
  }
  return clean
}

/** What installs an item, as argument lists: what the list shows and what a button runs. */
export function installCommands(item: Item): string[][] {
  if (!item.source) return []
  const { repo, marketplace, plugin } = item.source
  return [
    [item.tool, 'plugin', 'marketplace', 'add', repo],
    [item.tool, 'plugin', item.tool === 'claude' ? 'install' : 'add', `${plugin}@${marketplace}`],
  ]
}

class Stop extends Error {}

export const record = (value: unknown): Record<string, unknown> =>
  value && typeof value === 'object' && !Array.isArray(value) ? (value as Record<string, unknown>) : {}
export const text = (value: unknown): string => (typeof value === 'string' ? value : '')

function parse(raw: string, what: string): unknown {
  try {
    return JSON.parse(raw)
  } catch {
    throw new Stop(`${what} is not valid JSON.`)
  }
}

/** A marketplace's address as `marketplace add` takes it; null for a folder or file on one computer. */
export function address(source: unknown): string | null {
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
  if (SIGN_IN.test(repo)) return { manual: 'its recorded address holds a sign-in' }
  if (!REPO.test(repo) || !NAME.test(names[0]!) || !NAME.test(plugin)) return { manual: 'its recorded source cannot be used in a command' }
  return { source: { repo, marketplace: names[0]!, plugin } }
}

export async function json($: EngineInterface, path: string): Promise<unknown> {
  return (await $.fs.exists(path)) ? parse(await $.fs.read(path), path) : undefined
}

export async function run($: EngineInterface, argv: string[], timeoutMs = 60000): Promise<string | null> {
  try {
    const ran = await $.process.run(argv, { timeoutMs })
    return ran.exitCode === 0 && !ran.isStdoutTruncated ? ran.stdout : null
  } catch {
    return null
  }
}

/** The account's manifests under a synced folder. The layout is undocumented, so an unexpected one stops the save. */
async function synced($: EngineInterface, folder: string, key: 'plugins' | 'skills'): Promise<Record<string, unknown>[] | null> {
  const found: Record<string, unknown>[] = []
  const entries = (await $.fs.exists(folder)) ? await $.fs.list(folder) : []
  // One folder for each account; files such as .DS_Store sit beside them.
  const accounts = entries.filter(entry => entry.kind !== 'file' && !entry.name.startsWith('.'))
  // Nothing synced at all: a computer with no account list, not a layout that changed.
  if (!accounts.length) return null
  for (const account of accounts) {
    const manifest = record(await json($, `${folder}/${account.name}/manifest.json`))
    const rows = manifest[key]
    if (!Array.isArray(rows) || rows.some(row => !text(record(row).name))) {
      throw new Stop(`The account's list of ${key} under ${folder}/${account.name} is missing or has a layout this version does not know.`)
    }
    found.push(...rows.map(record))
  }
  return found
}

export async function skillNames($: EngineInterface, folder: string): Promise<string[]> {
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
    const key = [item.tool, item.kind, item.name, item.source?.marketplace ?? item.market ?? ''].join('|')
    const same = merged.get(key)
    if (same) same.from = [...new Set([...same.from, ...item.from])]
    else merged.set(key, item)
  }
  return [...merged.values()].sort((a, b) => a.tool.localeCompare(b.tool) || a.kind.localeCompare(b.kind) || a.name.localeCompare(b.name))
}

const FENCE = '```json agent-skill-manager'
// Lists saved by the first release of this panel carry this fence.
const OLD_FENCE = '```json your-skills'

/** An item read from a file, which anyone may have edited: only a source that passes the same checks stays. */
function checked(raw: Record<string, unknown>): Item {
  const item: Item = {
    tool: raw.tool === 'codex' ? 'codex' : 'claude',
    kind: raw.kind === 'skill' ? 'skill' : 'plugin',
    name: redact(text(raw.name), ''),
    from: (Array.isArray(raw.from) ? raw.from : []).map(one => redact(text(one), '')),
  }
  const from = record(raw.source)
  const source = { repo: text(from.repo), marketplace: text(from.marketplace), plugin: text(from.plugin) }
  if (usable(source)) item.source = source
  else item.manual = redact(text(raw.manual), '') || 'its recorded source cannot be used in a command'
  if (text(raw.market)) item.market = redact(text(raw.market), '')
  if (raw.inCodex === true) item.inCodex = true
  return item
}

export function readList(markdown: string): SkillList | null {
  const fence = markdown.includes(`\n${FENCE}\n`) ? FENCE : OLD_FENCE
  const start = markdown.indexOf(`\n${fence}\n`)
  const end = markdown.indexOf('\n```\n', start + fence.length)
  if (start < 0 || end < 0) return null
  try {
    const list = record(JSON.parse(markdown.slice(start + fence.length + 2, end)))
    if (list.version !== 1 || !Array.isArray(list.items)) return null
    const items = list.items.map(record).filter(item => text(item.name) && (item.tool === 'claude' || item.tool === 'codex'))
    return {
      version: 1,
      saved: redact(text(list.saved), ''),
      items: items.map(checked),
      notes: (Array.isArray(list.notes) ? list.notes : []).map(line => redact(text(line), '')),
    }
  } catch {
    return null
  }
}

const title = (item: Item): string => `${item.name} (${item.kind}${item.inCodex ? ', also used in Codex' : ''})`

export function renderList(list: SkillList): string {
  const section = (heading: string, intro: string[], items: Item[]) =>
    items.length === 0
      ? []
      : [
          `## ${heading}`,
          '',
          ...intro,
          ...items.flatMap(item => [`### ${title(item)}`, '', '```bash', ...installCommands(item).map(argv => argv.join(' ')), '```', '']),
        ]
  const manual = list.items.filter(item => !item.source)
  return [
    '# My skills and plugins',
    '',
    `Saved ${list.saved}. ${list.items.length} items. Installing on one computer does not install anywhere else.`,
    '',
    'Before you run a command below, look at `claude plugin marketplace list` (or `codex plugin marketplace list`). If it already shows that marketplace name with another source, run neither line: the install would come from there. If the first line fails, do not run the second.',
    '',
    ...list.notes.flatMap(line => [`> ${line}`, '']),
    ...section('Install in Claude Code', [], list.items.filter(item => item.source && item.tool === 'claude')),
    ...section(
      'Install in Codex',
      [`If \`codex\` is not found, it is inside the ChatGPT app at \`${CODEX[1]}\`.`, ''],
      list.items.filter(item => item.source && item.tool === 'codex'),
    ),
    ...(manual.length === 0
      ? []
      : ['## No install command', '', ...manual.map(item => `- ${title(item)}, ${item.tool === 'codex' ? 'Codex' : 'Claude Code'}: ${item.manual}`), '']),
    '## Data the panel reads',
    '',
    FENCE,
    JSON.stringify(list, null, 1),
    '```',
    '',
  ].join('\n')
}

async function gather($: EngineInterface, config: string, home: string, oldPath: string, before: Item[]): Promise<SkillList> {
  const items: Item[] = []
  const notes: string[] = []
  const known: Known = new Map()
  const expand = (path: string) => path.replace(/^~(?=\/|$)/, home)
  // Kept beside the settings, outside every folder agent sync reads.
  const mine = record(
    (await json($, `${config}/agent-skill-manager.json`)) ?? (await json($, `${config}/your-skills.json`)),
  )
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
  // Marketplaces only the old computer knew. What resolves through one is kept by later saves.
  const older = new Set<string>()
  for (const file of [settings, record(old)]) {
    for (const [name, value] of Object.entries(record(file.extraKnownMarketplaces))) {
      if (file !== settings && !known.has(name)) older.add(name)
      note(known, name, address(record(value).source))
    }
  }
  for (const item of before) {
    if (!item.from.includes(OLD) || !item.source || known.has(item.source.marketplace)) continue
    older.add(item.source.marketplace)
    note(known, item.source.marketplace, item.source.repo)
  }
  const resolved = (from: string, label: string, plugin: string) => {
    const found = resolve(known, label, plugin)
    if (!('source' in found)) return { from: [from], ...found, market: label }
    return { from: older.has(found.source.marketplace) && from !== OLD ? [from, OLD] : [from], ...found }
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
      ? resolved(from, marketplace, name)
      : { from: [from], manual: `no repository is recorded for the marketplace "${marketplace}"`, market: marketplace }
    items.push({ tool: 'claude', kind: 'plugin', name, ...found })
  }

  // A missing account list is fine on a computer that never had one, and a sign of a move on one that did.
  const account = async (kind: 'plugin' | 'skill') => {
    const folder = `${config}/${kind}s/synced`
    const found = await synced($, folder, `${kind}s`)
    if (found) return found
    if (before.some(item => item.kind === kind && item.from.includes('account'))) {
      throw new Stop(`The account's list of ${kind}s is gone from ${folder}. Claude Code may have moved it.`)
    }
    notes.push(`No account list of ${kind}s is on this computer, so none from your account is listed.`)
    return []
  }

  for (const row of await account('plugin')) {
    const name = text(row.name)
    const item: Item = { tool: 'claude', kind: 'plugin', name, from: ['account'] }
    if (row.marketplaceKind === 'account_uploads') {
      const match = record(matches[name])
      const source = { repo: text(match.repo), marketplace: text(match.marketplace), plugin: text(match.plugin) }
      if (usable(source)) item.source = source
      else Object.assign(item, { manual: 'uploaded to your account; download it from claude.ai', market: text(row.marketplaceName) })
    } else if (row.marketplaceName === 'anthropic-plugin-directory') {
      Object.assign(item, { manual: 'from the Anthropic directory; add it on claude.ai', market: text(row.marketplaceName) })
    } else {
      Object.assign(item, resolved('account', text(row.marketplaceName), name))
    }
    items.push(item)
  }

  const skills = await account('skill')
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
    // Codex can spend minutes fetching its remote catalog.
    codex = await run($, [program, 'plugin', 'list', '--json'], 300000)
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
    const source = { repo, marketplace, plugin: name }
    inCodex.add(name)
    items.push({
      tool: 'codex',
      kind: 'plugin',
      name,
      from: ['codex'],
      ...(usable(source)
        ? { source }
        : { manual: SIGN_IN.test(repo) ? 'its recorded address holds a sign-in' : 'Codex records no repository for it', market: marketplace }),
    })
  }
  for (const item of items) if (item.tool === 'claude' && inCodex.has(item.name)) item.inCodex = true

  const saved = new Date(await $.clock.now()).toISOString().slice(0, 10)
  return { version: 1, saved, items: merge(items), notes }
}

export async function folders($: EngineInterface): Promise<{ home: string; config: string }> {
  const home = (await $.env.get('HOME')) ?? ''
  return { home, config: (await $.env.get('CLAUDE_CONFIG_DIR')) || `${home}/.claude` }
}

export async function saveList($: EngineInterface, oldPath: string): Promise<string> {
  const { home, config } = await folders($)
  const path = `${config}/reference/my-skills.md`
  try {
    // The old computer's settings are read once: a later save keeps what they added.
    const before = ((await $.fs.exists(path)) ? readList(await $.fs.read(path)) : null)?.items ?? []
    const list = await gather($, config, home, oldPath, before)
    const kept = before.filter(item => item.from.includes(OLD)).map(item => ({ ...item, from: [OLD] }))
    list.items = merge([...list.items, ...kept].map(item => scrub(item, home)))
    list.notes = list.notes.map(line => redact(line, home))
    await $.fs.write(path, renderList(list))
    return [`Saved ${list.items.length} items to ${path}.`, ...list.notes].join('\n')
  } catch (error) {
    if (!(error instanceof Stop)) throw error
    return `Nothing was saved, so an earlier list is unchanged. ${error.message}`
  }
}
