import { expect, test } from 'claude-code/testing'

const PANE = {
  plugin: 'your-skills',
  component: 'Pane',
  requestId: 'your-skills',
  props: { title: 'Your skills', isFocused: false, bodyColumns: 60, placement: 'dock', scroll: { offset: 0, bodyRows: 20 }, view: {} },
} as const

const TYPED = { wait: false, origin: { kind: 'composer' } } as const

test('the phrase opens the panel and is not sent on', async ($, on) => {
  const opened: string[] = []
  on('ui.open', (_, e) => {
    opened.push(e.id)
    return { value: { isPlaced: true } }
  })
  on('prompt.submit', (_, e) => ({ text: e.text }))

  for (const text of ['show me skills', ' Show me my skills. ']) {
    expect((await $.prompt.submit({ ...TYPED, text })).drop).toBe('Opened Your skills.')
  }
  expect(opened).toEqual(['your-skills', 'your-skills'])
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

test('the command opens the panel', async ($, on) => {
  const opened: string[] = []
  on('ui.open', (_, e) => {
    opened.push(e.id)
    return { value: { isPlaced: true } }
  })

  const answer = await $.command.run({
    command: 'your-skills',
    args: '',
    origin: { kind: 'composer' },
    presentation: { isFullscreen: true, columns: 120 },
  })

  expect(answer.text).toBe('Opened Your skills.')
  expect(opened).toEqual(['your-skills'])
})

test('the panel says there is no list yet', async $ => {
  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ ...PANE, surface })
    expect(await ui.find({ type: 'Text', text: /No list saved yet/ })).toBeDefined()
    await ui.unmount()
  }
})
