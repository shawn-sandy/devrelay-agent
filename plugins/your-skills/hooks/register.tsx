import type { Register } from 'claude-code'

import { saveList } from './list'

const PANE = 'your-skills'
const TITLE = 'Your skills'
// The whole prompt, so that a sentence that only mentions the words still reaches Claude.
const PHRASE = /^\s*show me (my )?skills[.!?]?\s*$/i

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({ name: 'your-skills', description: 'Open the Your skills panel, or save your list with: save [old settings.json]' })

    return next(e)
  })

  on('command.run', { command: 'your-skills' }, async ($, e) => {
    const [, verb, rest = ''] = /^\s*(\S*)\s*(.*?)\s*$/.exec(e.args) ?? []
    if (verb === 'save') return { text: await saveList($, rest) }
    await $.ui.open({ id: PANE, title: TITLE, focus: true })

    return { text: 'Opened Your skills.' }
  })

  on('prompt.submit', async ($, e, next) => {
    if (!PHRASE.test(e.text)) return next(e)
    await $.ui.open({ id: PANE, title: TITLE, focus: true })

    return { drop: 'Opened Your skills.' }
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Text } = $.ui.resolve(e)

    return (
      <Box flexDirection="column">
        <Text>No list saved yet.</Text>
      </Box>
    )
  })
}
