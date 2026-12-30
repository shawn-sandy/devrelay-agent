// Installing one item, with the commands the tool's own user would type. Nothing here accepts anything on their behalf.
import type { EngineInterface } from 'claude-code'

import { installCommands, redact } from './list'
import type { Item } from './list'
import { claudeMarkets, codexMarkets, codexProgram, same } from './status'

export type Plan = { item: Item; commands: string[][]; added: boolean }
export type Outcome = { ok: boolean; title: string; output: string }

const flagged = (marketplace: string): Outcome => ({
  ok: false,
  title: 'Nothing was installed: flagged.',
  output: `The marketplace "${marketplace}" on this computer comes from somewhere else than your list says.`,
})

const noCodex: Outcome = {
  ok: false,
  title: 'Nothing was installed: Codex was not found.',
  output: 'Its program is neither on PATH nor in the ChatGPT app. The saved list holds the commands to run by hand.',
}

async function markets($: EngineInterface, item: Item): Promise<Map<string, string | null> | Outcome> {
  if (item.tool === 'claude') return claudeMarkets($)
  const program = await codexProgram($)
  return program === null ? noCodex : codexMarkets($, program)
}

/** What pressing Confirm will run, read now: the marketplace is added only where it is not there yet. */
export async function plan($: EngineInterface, item: Item): Promise<Plan | Outcome> {
  if (!item.source) return { ok: false, title: 'Nothing was installed.', output: 'No source is recorded for it.' }
  const { marketplace, repo } = item.source
  const there = await markets($, item)
  if ('ok' in there) return there
  const address = there.get(marketplace)
  if (there.has(marketplace) && (!address || same(address) !== same(repo))) return flagged(marketplace)
  const [add, install] = installCommands(item) as [string[], string[]]
  return there.has(marketplace) ? { item, commands: [install], added: false } : { item, commands: [add, install], added: true }
}

async function call($: EngineInterface, argv: string[]): Promise<{ ok: boolean; said: string }> {
  const program = argv[0] === 'codex' ? await codexProgram($) : argv[0]!
  if (program === null) return { ok: false, said: 'Codex was not found.' }
  try {
    // A repository that asks for a password fails at once instead of waiting for one.
    const ran = await $.process.run([program, ...argv.slice(1)], { timeoutMs: 300000, env: { GIT_TERMINAL_PROMPT: '0' } })
    return { ok: ran.exitCode === 0, said: `${ran.stdout}\n${ran.stderr}` }
  } catch (error) {
    return { ok: false, said: String(error) }
  }
}

const tail = (said: string, home: string): string =>
  said
    .split('\n')
    .map(line => redact(line, home).trim())
    .filter(Boolean)
    .slice(-6)
    .join('\n')

export async function install($: EngineInterface, agreed: Plan): Promise<Outcome> {
  const { item } = agreed
  const home = (await $.env.get('HOME')) ?? ''
  const { marketplace, plugin, repo } = item.source!
  // Checked again: the computer may have changed while the confirm was on screen.
  const now = await plan($, item)
  if ('ok' in now) return now
  if (now.added && !agreed.added) {
    return { ok: false, title: 'Nothing was installed.', output: `The marketplace "${marketplace}" is gone. Press Install again.` }
  }

  if (now.added) {
    const added = await call($, now.commands[0]!)
    if (!added.ok) {
      return { ok: false, title: `The marketplace could not be added, so nothing was installed.`, output: tail(added.said, home) }
    }
    const there = await markets($, item)
    if ('ok' in there) return there
    const address = there.get(marketplace)
    if (!there.has(marketplace)) {
      return {
        ok: false,
        title: 'Nothing was installed.',
        output: `${repo} was added, but it does not call its marketplace "${marketplace}". Your list is out of date.`,
      }
    }
    if (!address || same(address) !== same(repo)) return flagged(marketplace)
  }

  const done = await call($, now.commands.at(-1)!)
  if (done.ok) return { ok: true, title: `Installed ${plugin}.`, output: 'Start a new session to use it. It is installed on this computer only.' }
  const undo = now.added ? `\nThe marketplace was added. To remove it: ${item.tool} plugin marketplace remove ${marketplace}` : ''
  return { ok: false, title: `${plugin} did not install.`, output: tail(done.said, home) + undo }
}
