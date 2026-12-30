import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import { saveList } from './list'
import { load } from './status'
import type { Panel, Tab } from '../types'

const PANE = 'your-skills'
const TITLE = 'Your skills'
// The whole prompt, so that a sentence that only mentions the words still reaches Claude.
const PHRASE = /^\s*show me (my )?skills[.!?]?\s*$/i
const HINT = 'To use this panel: ctrl+x then Tab, then press the key shown in [ ]. Esc goes back to the prompt.'
const TABS: [Tab, string, string][] = [
  ['installable', 'a', 'Can install'],
  ['installed', 'b', 'Installed'],
  ['manual', 'c', 'No install'],
]
const EMPTY: Panel = { phase: 'loading', path: '', saved: '', rows: [], notes: [], tab: 'installable', page: 0 }
const panel = atom({ plugin: 'your-skills', key: 'panel' } as const, EMPTY, { shape: 'panel-1' })

async function refresh($: EngineInterface, listPath: string): Promise<void> {
  const loaded = await load($, listPath)
  await update($, panel, now => ({ ...EMPTY, ...loaded, tab: now.tab }))
}

async function open($: EngineInterface, listPath: string): Promise<void> {
  await $.ui.open({ id: PANE, title: TITLE, focus: true })
  await refresh($, listPath)
}

/** The phrase is put back in the prompt after it is dropped, and a panel gets the keys only while the prompt is empty. */
async function takeKeys($: EngineInterface): Promise<void> {
  const box = await $.prompt.read()
  if (PHRASE.test(box.text)) await $.prompt.fill({ text: '', mode: 'replace' })
  await $.ui.open({ id: PANE, title: TITLE, focus: true })
}

export const register: Register = (on, options) => {
  const listPath = typeof options.listPath === 'string' ? options.listPath : ''

  on('session.start', async ($, e, next) => {
    await $.command.register({ name: 'your-skills', description: 'Open the Your skills panel, or save your list with: save [old settings.json]' })

    return next(e)
  })

  on('command.run', { command: 'your-skills' }, async ($, e) => {
    const [, verb, rest = ''] = /^\s*(\S*)\s*(.*?)\s*$/.exec(e.args) ?? []
    if (verb === 'save') {
      const said = await saveList($, rest)
      await refresh($, listPath)

      return { text: said }
    }
    await open($, listPath)

    return { text: 'Opened Your skills.' }
  })

  on('prompt.submit', async ($, e, next) => {
    if (!PHRASE.test(e.text)) return next(e)
    await open($, listPath)
    $.clock.after(150, () => void takeKeys($))

    return { drop: 'Opened Your skills.' }
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Text, Button } = $.ui.resolve(e)
    const now = await read($, panel)

    if (now.phase === 'loading') return <Text dimColor>Reading your list...</Text>
    if (now.phase !== 'ready') {
      return (
        <Box flexDirection="column" gap={1}>
          <Text>{now.phase === 'missing' ? 'No list saved yet.' : 'The list could not be read.'}</Text>
          <Text dimColor>{now.path}</Text>
          <Text>Save it here with /your-skills save, or copy the file from your backup to that place.</Text>
        </Box>
      )
    }

    const shown = now.rows.filter(row => row.status === now.tab)
    const size = now.tab === 'installable' ? 6 : 12
    const pages = Math.max(1, Math.ceil(shown.length / size))
    const page = Math.min(now.page, pages - 1)
    const turn = (to: Partial<Panel>) => () => update($, panel, was => ({ ...was, ...to }))

    return (
      <Box flexDirection="column" gap={1}>
        <Text dimColor>List saved {now.saved}. {HINT}</Text>
        <Box gap={2}>
          {TABS.map(([tab, key, label]) => (
            <Button
              key={tab}
              hotkey={key}
              label={`[${key}] ${label} (${now.rows.filter(row => row.status === tab).length})${tab === now.tab ? ' *' : ''}`}
              onPress={turn({ tab, page: 0 })}
            />
          ))}
        </Box>
        <Box flexDirection="column">
          {shown.length === 0 && <Text dimColor>Nothing here.</Text>}
          {shown.slice(page * size, page * size + size).map(row => (
            <Box flexDirection="column">
              <Text>
                {row.item.name} ({row.item.tool === 'codex' ? 'Codex' : row.item.kind})
              </Text>
              {now.tab === 'installable' && row.item.source && <Text dimColor>  from {row.item.source.repo}</Text>}
              {row.note !== '' && <Text dimColor>  {row.note}</Text>}
            </Box>
          ))}
        </Box>
        {pages > 1 && (
          <Box gap={2}>
            <Text dimColor>
              Page {page + 1} of {pages}
            </Text>
            <Button key="previous" hotkey="p" label="[p] Previous" onPress={turn({ page: Math.max(0, page - 1) })} />
            <Button key="next" hotkey="n" label="[n] Next" onPress={turn({ page: Math.min(pages - 1, page + 1) })} />
          </Box>
        )}
        {now.notes.map(line => (
          <Text dimColor>{line}</Text>
        ))}
      </Box>
    )
  })
}
