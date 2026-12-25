#!/usr/bin/env node
// Run an app's checks and open its pages, then compare two runs: one before a dependency fix, one after.
// Node 20 or newer. Pages need Playwright, from this computer or from the app. Nothing here installs anything.
//
//   node prove.mjs run --config settings.json --root <checkout> --out <folder> [--allow-env .env]
//   node prove.mjs compare <before folder> <after folder> --out <folder>

import { spawn, spawnSync } from 'node:child_process'
import { createRequire } from 'node:module'
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

/**
 * @typedef {{ click?: string, fill?: [string, string], press?: string, see?: string }} Step
 * @typedef {{ path: string, must: boolean, steps: Step[] }} Page
 * @typedef {{ commands: Record<string, string>, env: Record<string, string>, start: string, url: string, readySeconds: number, commandSeconds: number, pages: Page[] }} Settings
 * @typedef {{ name: string, command: string, ok: boolean, code: number | null, seconds: number, failures: string[], log: string }} CommandResult
 * @typedef {{ status: number, errorScreen: string, url: string, title: string, headings: string[], controls: string[], lines: string[], consoleErrors: string[], crashes: string[], failedRequests: string[], brokenImages: string[], tooWide: boolean, opened: string[], stuck: string[], steps: string[] }} Look
 * @typedef {{ path: string, size: string, must: boolean, problem: string, shot: string, shotAgain: string, looks: Look[] }} PageResult
 * @typedef {{ commands: CommandResult[], pages: PageResult[], pagesProblem: string, root: string }} Run
 * @typedef {{ kind: 'breaks' | 'look' | 'already-failing' | 'not-checked' | 'better', where: string, what: string, must?: boolean }} Finding
 * @typedef {import('playwright').Browser} Browser
 * @typedef {import('playwright').BrowserContext} BrowserContext
 * @typedef {import('playwright').Page} Tab
 */

/** @type {Record<string, { viewport: { width: number, height: number }, isMobile: boolean, hasTouch: boolean }>} */
const SIZES = {
  computer: { viewport: { width: 1280, height: 900 }, isMobile: false, hasTouch: false },
  phone: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true },
}
const TALLEST = 6000
// Everything that is not on this computer goes to a proxy that does not exist. A redirect cannot get around that, as it can with a page's own request filter.
const DEAD_END = { server: 'http://127.0.0.1:9', bypass: 'localhost,127.0.0.1,[::1],0.0.0.0' }
const LOCAL = new Set(['localhost', '127.0.0.1', '[::1]', '0.0.0.0'])
// Only these reach the app from this computer, so a real key in the shell cannot.
const PASS_ON = ['PATH', 'HOME', 'USER', 'SHELL', 'LANG', 'LC_ALL', 'TMPDIR', 'TEMP', 'TMP', 'SystemRoot', 'ComSpec', 'APPDATA', 'LOCALAPPDATA', 'PATHEXT', 'USERPROFILE', 'PLAYWRIGHT_BROWSERS_PATH']
const LIVE_KEY = /\b[a-z]{2}_live_\w{8,}|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_\w{30,}|-----BEGIN [A-Z ]*PRIVATE KEY/

/** @param {unknown} error */
const text = (error) => (error instanceof Error ? error.message : String(error))
/** @param {string} message @returns {never} */
function stop(message) { throw new Error(message) }

// --- settings ---------------------------------------------------------------

/** @param {unknown} value @returns {value is Record<string, unknown>} */
const isRecord = (value) => typeof value === 'object' && value !== null && !Array.isArray(value)

/** @param {unknown} value @param {string} name @returns {Record<string, string>} */
function strings(value, name) {
  if (value === undefined) return {}
  if (!isRecord(value)) stop(`${name} must be an object`)
  /** @type {Record<string, string>} */
  const out = {}
  for (const [key, item] of Object.entries(value)) out[key] = typeof item === 'string' ? item : stop(`${name}.${key} must be text`)
  return out
}

/** @param {unknown} value @param {string} where @returns {Step} */
function readStep(value, where) {
  if (!isRecord(value) || Object.keys(value).length !== 1) stop(`${where}: a step has one of click, fill, press or see`)
  const { click, fill, press, see } = value
  if (typeof click === 'string') return { click }
  if (typeof press === 'string') return { press }
  if (typeof see === 'string') return { see }
  if (Array.isArray(fill) && fill.length === 2 && typeof fill[0] === 'string' && typeof fill[1] === 'string') return { fill: [fill[0], fill[1]] }
  return stop(`${where}: a step has one of click, fill, press or see`)
}

/** @param {unknown} raw @returns {Settings} */
export function readSettings(raw) {
  if (!isRecord(raw)) stop('settings must be an object')
  const app = raw.app === undefined ? {} : isRecord(raw.app) ? raw.app : stop('app must be an object')
  const start = typeof app.start === 'string' ? app.start : ''
  const url = typeof app.url === 'string' ? app.url.replace(/\/$/, '') : ''
  if (url && !LOCAL.has(new URL(url).hostname)) stop('app.url must be on this computer: a deployed app can hold real data')
  if (raw.pages !== undefined && !Array.isArray(raw.pages)) stop('pages must be a list')
  /** @type {unknown[]} */
  const list = Array.isArray(raw.pages) ? raw.pages : []
  const pages = list.map((item, i) => {
    const page = typeof item === 'string' ? { path: item } : item
    if (!isRecord(page) || typeof page.path !== 'string' || !/^\/(?!\/)/.test(page.path)) stop(`pages[${i}] needs a path that starts with /`)
    if (page.steps !== undefined && !Array.isArray(page.steps)) stop(`pages[${i}].steps must be a list`)
    /** @type {unknown[]} */
    const steps = Array.isArray(page.steps) ? page.steps : []
    return { path: page.path, must: page.must === true, steps: steps.map((s) => readStep(s, `pages[${i}]`)) }
  })
  if (pages.length && (!start || !url)) stop('pages need app.start and app.url')
  const env = strings(raw.env, 'env')
  for (const [key, value] of Object.entries(env)) if (LIVE_KEY.test(value)) stop(`env.${key} looks like a live key. Use sample values only.`)
  return {
    commands: strings(raw.commands, 'commands'), env, start, url, pages,
    readySeconds: typeof app.readySeconds === 'number' ? app.readySeconds : 120,
    commandSeconds: typeof raw.commandSeconds === 'number' ? raw.commandSeconds : 1200,
  }
}

// --- commands ---------------------------------------------------------------

/** @param {Record<string, string>} extra */
function appEnv(extra) {
  /** @type {Record<string, string>} */
  const env = { CI: '1', NO_COLOR: '1' }
  for (const key of PASS_ON) { const value = process.env[key]; if (value !== undefined) env[key] = value }
  return { ...env, ...extra }
}

/** The names of what failed, without times and counts, so that two runs can be compared. @param {string} log */
export function failuresIn(log) {
  /** @type {Set<string>} */
  const found = new Set()
  for (const raw of log.replace(/\x1b\[[0-9;]*[A-Za-z]/g, '').split('\n')) {
    const line = raw.trim().replace(/\s*\(?\b\d+(\.\d+)?\s?m?s\)?$/, '')
    const match = /^(?:FAIL\s+(.+)|not ok \d+\s*-?\s*(.+)|[✖✗×]\s+(.+)|●\s+(.+)|(\S+\(\d+,\d+\): error TS\d+.*)|(\S+:\d+:\d+ - error .*))$/.exec(line)
    const name = match?.slice(1).find(Boolean)
    if (name && !/^failing tests:?$/i.test(name) && !/^\d+ problems?/.test(name)) found.add(name.trim())
  }
  // Some runners name a failure twice: alone, and with its file in front. Keep the full one.
  return [...found].filter((name) => ![...found].some((other) => other.endsWith(` > ${name}`))).sort()
}

/** @param {import('node:child_process').ChildProcess} child */
function killTree(child) {
  if (!child.pid) return
  if (process.platform === 'win32') spawnSync('taskkill', ['/pid', String(child.pid), '/T', '/F'])
  else try { process.kill(-child.pid, 'SIGKILL') } catch { /* already gone */ }
}

/** @param {string} name @param {string} command @param {string} root @param {Settings} settings @param {string} out @returns {Promise<CommandResult>} */
function runCommand(name, command, root, settings, out) {
  const began = Date.now()
  return new Promise((done) => {
    const child = spawn(command, { cwd: root, env: appEnv(settings.env), shell: true, detached: process.platform !== 'win32', stdio: ['ignore', 'pipe', 'pipe'] })
    let log = ''
    let late = false
    child.stdout.on('data', (d) => { log += d })
    child.stderr.on('data', (d) => { log += d })
    const timer = setTimeout(() => { late = true; killTree(child) }, settings.commandSeconds * 1000)
    child.on('close', (code) => {
      clearTimeout(timer)
      const file = `${name.replace(/[^\w-]+/g, '-')}.log`
      writeFileSync(join(out, file), log)
      const failures = late ? [`did not finish in ${settings.commandSeconds} seconds`] : code === 0 ? [] : failuresIn(log)
      done({ name, command, ok: code === 0 && !late, code, seconds: Math.round((Date.now() - began) / 1000), failures, log: file })
    })
  })
}

// --- pages ------------------------------------------------------------------

/** Playwright from this computer first, so an upgrade of the app's own copy cannot change the camera. @param {string[]} roots */
async function openBrowser(...roots) {
  const global = spawnSync('npm', ['root', '-g'], { encoding: 'utf8', shell: process.platform === 'win32' }).stdout?.trim()
  /** @type {string[]} */
  const problems = []
  for (const base of [process.env.DEVRELAY_PLAYWRIGHT, global && join(global, 'x'), ...roots.map((root) => join(root, 'x'))]) {
    if (!base) continue
    for (const name of ['playwright', 'playwright-core', '@playwright/test']) {
      /** @type {typeof import('playwright') | undefined} */
      let library
      try {
        const loaded = await import(pathToFileURL(createRequire(base).resolve(name)).href)
        library = loaded.default ?? loaded
      } catch { continue }
      for (const channel of [undefined, 'chrome', 'msedge']) {
        try { return await /** @type {typeof import('playwright')} */ (library).chromium.launch({ channel, proxy: DEAD_END }) } catch (error) { problems.push(text(error).split('\n')[0] ?? '') }
      }
    }
  }
  return stop(problems[0] ? `no browser could start: ${problems[0]}` : 'Playwright is not installed')
}

/** @param {string} address */
const isLocal = (address) => { try { const u = new URL(address); return LOCAL.has(u.hostname) || ['data:', 'blob:', 'about:'].includes(u.protocol) } catch { return false } }

/** Everything on the page that a fix could change. Runs in the browser. */
function readPage() {
  /** @param {Element} el */
  const seen = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' }
  /** @param {string | null | undefined} s */
  const tidy = (s) => (s ?? '').replace(/\s+/g, ' ').trim().slice(0, 160)
  /** @param {string} css */
  const all = (css) => [...document.querySelectorAll(css)].filter(seen)
  // A development server can answer 200 and draw its error over the page.
  const next = document.querySelector('nextjs-portal')?.shadowRoot?.querySelector('[role="dialog"]')
  const screen = document.querySelector('vite-error-overlay, #webpack-dev-server-client-overlay')
  const message = screen?.shadowRoot?.querySelector('#message-content, .message-body, .message')?.textContent ?? screen?.shadowRoot?.textContent
  return {
    errorScreen: next ? tidy(next.textContent) || 'an error' : screen ? tidy(message) || 'an error' : '',
    title: document.title,
    headings: all('h1,h2,h3').map((el) => tidy(el.textContent)).filter(Boolean),
    controls: all('a[href],button,input,select,textarea,summary,[role="button"],[role="tab"]').map((el) =>
      `${el.tagName.toLowerCase()} "${tidy(el.getAttribute('aria-label') || el.textContent || el.getAttribute('placeholder') || el.getAttribute('name') || el.getAttribute('href'))}"`),
    lines: document.body.innerText.split('\n').map(tidy).filter(Boolean),
    brokenImages: [...document.images].filter((i) => i.complete && i.naturalWidth === 0 && new URL(i.currentSrc || i.src || location.href, location.href).origin === location.origin && (i.currentSrc || i.src)).map((i) => new URL(i.currentSrc || i.src).pathname),
    tooWide: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
  }
}

/** Press what opens and closes, and note whether it moved. @param {Tab} tab */
async function tryToggles(tab) {
  /** @type {{ opened: string[], stuck: string[] }} */
  const result = { opened: [], stuck: [] }
  const toggles = await tab.locator('button[aria-expanded]:visible, summary:visible').all()
  const state = (/** @type {Element} */ el) => el.tagName === 'SUMMARY' ? String(el.parentElement?.hasAttribute('open')) : el.getAttribute('aria-expanded')
  for (const toggle of toggles.slice(0, 10)) {
    try {
      const name = await toggle.evaluate((el) => (el.getAttribute('aria-label') || el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 80))
      const before = await toggle.evaluate(state)
      await toggle.click({ timeout: 2000 })
      await tab.waitForTimeout(250)
      const moved = (await toggle.evaluate(state)) !== before;
      (moved ? result.opened : result.stuck).push(name)
      if (moved) await toggle.click({ timeout: 1000 }).catch(() => tab.keyboard.press('Escape'))
    } catch { /* covered by something, or gone: the lists of controls show that */ }
  }
  return result
}

/** @param {Tab} tab @param {Step[]} steps */
async function walk(tab, steps) {
  /** @type {string[]} */
  const done = []
  for (const [i, step] of steps.entries()) {
    const css = (/** @type {string} */ s) => s.startsWith('css=')
    const label = `step ${i + 1} (${Object.entries(step).map(([k, v]) => `${k} ${Array.isArray(v) ? v[0] : v}`).join()})`
    try {
      if (step.click) await (css(step.click) ? tab.locator(step.click) : tab.getByRole('button', { name: step.click }).or(tab.getByRole('link', { name: step.click })).or(tab.getByRole('tab', { name: step.click }))).first().click({ timeout: 5000 })
      if (step.fill) await (css(step.fill[0]) ? tab.locator(step.fill[0]) : tab.getByLabel(step.fill[0])).first().fill(step.fill[1], { timeout: 5000 })
      if (step.press) await tab.keyboard.press(step.press)
      if (step.see) await (css(step.see) ? tab.locator(step.see) : tab.getByText(step.see)).first().waitFor({ state: 'visible', timeout: 5000 })
      done.push(`${label}: worked`)
    } catch { done.push(`${label}: failed`); break }
  }
  return done
}

/** @param {Browser} browser @param {string} size */
async function newContext(browser, size) {
  const context = await browser.newContext({ ...SIZES[size], reducedMotion: 'reduce', locale: 'en-US', serviceWorkers: 'block' })
  // Pages may talk to this computer only, so nothing live is read or written from the browser.
  await context.route('**/*', (route) => (isLocal(route.request().url()) ? route.continue() : route.abort()))
  await context.routeWebSocket((url) => !LOCAL.has(url.hostname), (socket) => { socket.close() })
  return context
}

/** @param {BrowserContext} context @param {string} address @param {Page} page @param {string} shot @returns {Promise<Look>} */
async function visit(context, address, page, shot) {
  const tab = await context.newPage()
  /** @type {string[]} */ const consoleErrors = []
  /** @type {string[]} */ const crashes = []
  /** @type {string[]} */ const failedRequests = []
  tab.on('console', (m) => { if (m.type() === 'error' && isLocal(m.location().url || address) && !/ERR_FAILED/.test(m.text())) consoleErrors.push(m.text().split('\n')[0]?.slice(0, 300) ?? '') })
  tab.on('pageerror', (e) => crashes.push(text(e).split('\n')[0]?.slice(0, 300) ?? ''))
  tab.on('response', (r) => { if (r.status() >= 400 && isLocal(r.url()) && r.request().resourceType() !== 'document') failedRequests.push(`${r.status()} ${new URL(r.url()).pathname}`) })
  try {
    const answer = await tab.goto(address, { waitUntil: 'load', timeout: 60_000 })
    if (!answer) return stop('the page gave no answer')
    // Let the page's scripts take over first, or a press or typed text is lost.
    const settle = async () => { await tab.waitForLoadState('networkidle', { timeout: 8000 }).catch(() => {}); await tab.waitForTimeout(500) }
    await settle()
    const seen = await tab.evaluate(readPage)
    const end = new URL(tab.url())
    const view = tab.viewportSize() ?? { width: 1280, height: 900 }
    const height = Math.min(TALLEST, await tab.evaluate(() => document.documentElement.scrollHeight))
    writeFileSync(shot, await tab.screenshot({ fullPage: true, animations: 'disabled', clip: { x: 0, y: 0, width: view.width, height } }))
    const toggles = await tryToggles(tab)
    const steps = page.steps.length ? (await tab.goto(address, { waitUntil: 'load' }), await settle(), await walk(tab, page.steps)) : []
    return { status: answer.status(), url: end.pathname + end.search, ...seen, ...toggles, steps, consoleErrors: [...new Set(consoleErrors)], crashes: [...new Set(crashes)], failedRequests: [...new Set(failedRequests)] }
  } finally { await tab.close() }
}

/** @param {string} address */
async function answers(address) {
  try { await (await fetch(address, { redirect: 'manual', signal: AbortSignal.timeout(20_000) })).body?.cancel(); return true } catch { return false }
}

/** @param {Settings} settings @param {string} root @param {string} out @returns {Promise<PageResult[]>} */
async function runPages(settings, root, out) {
  if (await answers(settings.url)) stop(`something already answers at ${settings.url}, so the wrong app would be tested. Stop it or use another port.`)
  const browser = await openBrowser(root)
  let log = ''
  /** @type {import('node:child_process').ChildProcess | undefined} */
  let app
  let ended = false
  const quit = () => { if (app) killTree(app) }
  const begin = async () => {
    quit()
    ended = false
    const child = spawn(settings.start, { cwd: root, env: appEnv(settings.env), shell: true, detached: process.platform !== 'win32', stdio: ['ignore', 'pipe', 'pipe'] })
    app = child
    child.stdout.on('data', (d) => { log += d })
    child.stderr.on('data', (d) => { log += d })
    child.on('close', () => { if (app === child) ended = true })
    const until = Date.now() + settings.readySeconds * 1000
    while (!(await answers(settings.url))) {
      if (ended) stop('the app stopped before it answered; see app.log')
      if (Date.now() > until) stop(`the app did not answer in ${settings.readySeconds} seconds; see app.log`)
      await new Promise((r) => setTimeout(r, 500))
    }
  }
  // One page can bring the whole app down. Start it again, so that only that page is blamed.
  const stillUp = async () => { if (ended || !(await answers(settings.url))) { await begin(); return false } return true }
  process.once('exit', quit)
  try {
    await begin()
    // A development server builds a page on its first visit and may reload it, so visit once before recording.
    for (const page of settings.pages) await fetch(settings.url + page.path, { redirect: 'manual', signal: AbortSignal.timeout(60_000) }).then((r) => r.arrayBuffer()).catch(() => {})
    const warm = await newContext(browser, 'computer')
    for (const page of settings.pages) { await stillUp(); const tab = await warm.newPage(); await tab.goto(settings.url + page.path, { waitUntil: 'load' }).catch(() => {}); await tab.waitForTimeout(500); await tab.close() }
    await warm.close()
    // Some of them rebuild on a first start only. Start again, so that both sides are recorded from a warm start.
    await begin()
    mkdirSync(join(out, 'shots'), { recursive: true })
    /** @type {PageResult[]} */
    const results = []
    for (const page of settings.pages) for (const size of Object.keys(SIZES)) {
      const name = `${page.path.replace(/[^\w-]+/g, '-').replace(/^-+|-+$/g, '') || 'home'}-${size}`
      /** @type {PageResult} */
      const result = { path: page.path, size, must: page.must, problem: '', shot: `shots/${name}.png`, shotAgain: `shots/${name}-again.png`, looks: [] }
      // Two visits: what differs between them, such as a clock, is not caused by a fix.
      for (const shot of [result.shot, result.shotAgain]) {
        await stillUp()
        const context = await newContext(browser, size)
        try { result.looks.push(await visit(context, settings.url + page.path, page, join(out, shot))) } catch (error) { result.problem = text(error).split('\n')[0] ?? 'could not be opened' } finally { await context.close() }
        await new Promise((r) => setTimeout(r, 50))
        if (!(await stillUp())) result.problem = 'opening it stops the whole app; see app.log'
      }
      results.push(result)
    }
    return results
  } finally {
    process.off('exit', quit)
    quit()
    await browser.close()
    writeFileSync(join(out, 'app.log'), log)
  }
}

// --- comparing --------------------------------------------------------------

/** Times pass between two runs, so "5m ago" and "10:42" are not a change. @param {string} line */
export const withoutTimes = (line) => line
  .replace(/\b\d{4}-\d\d-\d\dT[\d:.]+Z?/g, '<time>')
  .replace(/\b\d{1,2}:\d\d(:\d\d)?(\s?[ap]\.?m\b\.?)?/gi, '<time>')
  .replace(/\b(\d+\s?(s|sec|secs|seconds?|m|min|mins|minutes?|h|hr|hrs|hours?|d|days?)\b,?\s*)+(?=ago\b)/gi, '<time> ')

/** @param {string[]} a @param {string[]} b items of a that b does not have */
const minus = (a, b) => { const have = new Set(b); return [...new Set(a)].filter((x) => !have.has(x)) }

/** @param {CommandResult[]} before @param {CommandResult[]} after @returns {Finding[]} */
export function compareCommands(before, after) {
  /** @type {Finding[]} */
  const found = []
  for (const old of before) {
    const now = after.find((c) => c.name === old.name)
    if (!now) { found.push({ kind: 'not-checked', where: old.name, what: 'was not run after the fix', must: true }); continue }
    if (old.ok && now.ok) continue
    if (now.ok) { found.push({ kind: 'better', where: old.name, what: 'failed before the fix and passes now' }); continue }
    const fresh = minus(now.failures, old.failures)
    if (old.ok) found.push({ kind: 'breaks', where: old.name, what: `passed before, fails now: ${fresh.slice(0, 10).join('; ') || `exit code ${now.code}, see ${now.log}`}` })
    else if (fresh.length) found.push({ kind: 'breaks', where: old.name, what: `new failures: ${fresh.slice(0, 10).join('; ')}` })
    if (!old.ok && old.failures.length && now.failures.length) {
      const both = old.failures.filter((f) => now.failures.includes(f))
      if (both.length) found.push({ kind: 'already-failing', where: old.name, what: both.slice(0, 20).join('; ') })
    } else if (!old.ok) found.push({ kind: 'look', where: old.name, what: `failed before and after, and the failing parts could not be told apart. Compare the two copies of ${now.log}.` })
  }
  return found
}

/** @param {PageResult} result @param {'headings' | 'controls' | 'lines' | 'consoleErrors' | 'crashes' | 'failedRequests' | 'brokenImages'} key present in every visit, and in any visit */
const both = (result, key) => {
  const lists = result.looks.map((l) => l[key].map(withoutTimes))
  const any = [...new Set(lists.flat())]
  return { steady: any.filter((x) => lists.every((l) => l.includes(x))), any }
}

/** Why a page that answered still counts as failing. @param {Look} look */
const failing = (look) => (look.status >= 400 ? `answered ${look.status}` : look.errorScreen ? `showed an error screen (${look.errorScreen})` : '')

/** @param {PageResult[]} before @param {PageResult[]} after @param {Map<string, { changed: number, noise: number }>} pixels @returns {Finding[]} */
export function comparePages(before, after, pixels) {
  /** @type {Finding[]} */
  const found = []
  for (const old of before) {
    const where = `${old.path} (${old.size})`
    const must = old.must
    /** @param {Finding['kind']} kind @param {string} what */
    const add = (kind, what) => { found.push({ kind, where, what, must }) }
    const now = after.find((p) => p.path === old.path && p.size === old.size)
    const a = old.looks[0]
    const b = now?.looks[0]
    if (!a || old.problem) { add('not-checked', `could not be opened with sample data before the fix: ${old.problem}`); continue }
    if (failing(a)) { add(b && !failing(b) ? 'better' : 'already-failing', `${failing(a)} before the fix`); continue }
    if (!now || !b || now.problem) { add('breaks', `no longer opens: ${now?.problem || 'no result'}`); continue }
    if (failing(b)) { add('breaks', `worked before, and now it ${failing(b)}`); continue }
    if (a.url !== b.url) { add('breaks', `ended at ${a.url} before and at ${b.url} now`); continue }
    /** @param {'headings' | 'controls' | 'lines' | 'consoleErrors' | 'crashes' | 'failedRequests' | 'brokenImages'} key */
    const change = (key) => ({ gone: minus(both(old, key).steady, both(now, key).any), came: minus(both(now, key).steady, both(old, key).any) })
    /** @param {string[]} items */
    const list = (items) => items.slice(0, 6).join('; ') + (items.length > 6 ? `; and ${items.length - 6} more` : '')
    const crash = change('crashes').came
    if (crash.length) add('breaks', `new script crash: ${list(crash)}`)
    for (const [key, name] of /** @type {const} */ ([['headings', 'heading'], ['controls', 'control']])) {
      const { gone, came } = change(key)
      if (gone.length) add('breaks', `${name} gone: ${list(gone)}`)
      if (came.length) add('look', `new ${name}: ${list(came)}`)
    }
    const failed = change('failedRequests').came
    if (failed.length) add('breaks', `new failed request: ${list(failed)}`)
    const images = change('brokenImages').came
    if (images.length) add('breaks', `image no longer loads: ${list(images)}`)
    const stuck = minus(a.opened.filter((n) => old.looks.every((l) => l.opened.includes(n))), now.looks.flatMap((l) => l.opened))
    if (stuck.length) add('breaks', `no longer opens when pressed: ${list(stuck)}`)
    const step = a.steps.filter((s, i) => s.endsWith(': worked') && b.steps[i] !== s)
    if (step.length) add('breaks', `${step[0]?.replace(': worked', '')} worked before and fails now`)
    if (a.steps.some((s) => s.endsWith(': failed'))) add('already-failing', a.steps.filter((s) => s.endsWith(': failed')).join('; '))
    if (!a.tooWide && b.tooWide) add('breaks', 'is now wider than the screen')
    const errors = change('consoleErrors')
    if (errors.came.length) add('look', `new error in the console: ${list(errors.came)}`)
    const words = change('lines')
    if (words.gone.length || words.came.length) add('look', `text changed. Gone: ${list(words.gone) || 'nothing'}. New: ${list(words.came) || 'nothing'}.`)
    const shift = pixels.get(`${old.path} ${old.size}`)
    if (shift && shift.changed > Math.max(0.002, shift.noise * 1.5)) add('look', `looks different: ${(shift.changed * 100).toFixed(1)}% of the picture changed`)
    const known = both(old, 'crashes').steady
    if (known.length) add('already-failing', `script crash: ${list(known)}`)
  }
  return found
}

/** @param {Run} before @param {Run} after @param {Finding[]} findings */
export function verdict(before, after, findings) {
  if (findings.some((f) => f.kind === 'breaks')) return 'breaks'
  const proven = before.commands.some((c) => c.ok && after.commands.some((d) => d.name === c.name && d.ok)) || before.pages.some((p) => p.looks.some((l) => !failing(l)))
  const gap = findings.some((f) => f.must && (f.kind === 'not-checked' || f.kind === 'already-failing') && !f.what.startsWith('script crash'))
  if (!proven || gap || before.pagesProblem || after.pagesProblem) return 'unproven'
  return findings.some((f) => f.kind === 'look') ? 'look' : 'safe'
}

/**
 * Count changed pixels and join each pair of pictures into one. Done in a browser page, so no image library is needed.
 * @param {string} before @param {string} after @param {Run} old @param {Run} now @param {string} out
 */
async function comparePictures(before, after, old, now, out) {
  /** @type {Map<string, { changed: number, noise: number }>} */
  const result = new Map()
  const pairs = old.pages.filter((p) => p.looks.length === 2 && now.pages.some((q) => q.shot === p.shot && q.looks.length === 2))
  if (!pairs.length) return result
  mkdirSync(join(out, 'pairs'), { recursive: true })
  const browser = await openBrowser(old.root, now.root)
  try {
    const tab = await browser.newPage()
    for (const pair of pairs) {
      const files = [join(before, pair.shot), join(before, pair.shotAgain), join(after, pair.shot), join(after, pair.shotAgain)].map((f) => `data:image/png;base64,${readFileSync(f).toString('base64')}`)
      const compared = await tab.evaluate(async (sources) => {
        const pictures = await Promise.all(sources.map(async (src) => { const i = new Image(); i.src = src; await i.decode(); return i }))
        const [a, again, b, bAgain] = pictures
        if (!a || !again || !b || !bAgain) throw new Error('a picture is missing')
        /** @param {number} width @param {number} height */
        const board = (width, height) => { const c = document.createElement('canvas'); c.width = width; c.height = height; const g = c.getContext('2d', { willReadFrequently: true }); if (!g) throw new Error('no canvas'); return { c, g } }
        /** @param {HTMLImageElement} one @param {HTMLImageElement} two */
        const differ = (one, two) => {
          const w = Math.max(one.width, two.width); const h = Math.max(one.height, two.height)
          const [p, q] = [one, two].map((i) => { const { g } = board(w, h); g.drawImage(i, 0, 0); return g.getImageData(0, 0, w, h).data })
          if (!p || !q) return 1
          let n = 0
          for (let i = 0; i < p.length; i += 4) if (Math.abs((p[i] ?? 0) - (q[i] ?? 0)) + Math.abs((p[i + 1] ?? 0) - (q[i + 1] ?? 0)) + Math.abs((p[i + 2] ?? 0) - (q[i + 2] ?? 0)) + Math.abs((p[i + 3] ?? 0) - (q[i + 3] ?? 0)) > 48) n++
          return n / (w * h)
        }
        const bar = 40; const gap = 24
        const { c, g } = board(a.width + gap + b.width, bar + Math.max(a.height, b.height))
        g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height)
        g.fillStyle = '#111'; g.font = '600 20px sans-serif'
        g.fillText('Before', 8, 27); g.fillText('After', a.width + gap + 8, 27)
        g.drawImage(a, 0, bar); g.drawImage(b, a.width + gap, bar)
        return { noise: differ(a, again), changed: Math.min(differ(a, b), differ(a, bAgain)), picture: c.toDataURL('image/webp', 0.85) }
      }, files)
      result.set(`${pair.path} ${pair.size}`, { changed: compared.changed, noise: compared.noise })
      const [kind, data] = compared.picture.split(',')
      writeFileSync(join(out, 'pairs', pair.shot.replace('shots/', '').replace(/png$/, kind?.includes('webp') ? 'webp' : 'png')), Buffer.from(data ?? '', 'base64'))
    }
  } finally { await browser.close() }
  return result
}

/** @param {string} result @param {Run} before @param {Run} after @param {Finding[]} findings */
export function summary(result, before, after, findings) {
  const lines = ['| Checked | Before | After |', '| --- | --- | --- |']
  for (const old of before.commands) {
    const now = after.commands.find((c) => c.name === old.name)
    lines.push(`| \`${old.command.replaceAll('|', '\\|')}\` | ${old.ok ? 'passes' : 'fails'} | ${now ? (now.ok ? 'passes' : 'fails') : 'not run'} |`)
  }
  for (const old of before.pages) {
    const now = after.pages.find((p) => p.path === old.path && p.size === old.size)
    const state = (/** @type {PageResult | undefined} */ p) => { const l = p?.looks[0]; return !p || p.problem || !l ? 'does not open' : failing(l) || 'opens' }
    lines.push(`| ${old.path}, ${old.size} size | ${state(old)} | ${state(now)} |`)
  }
  /** @type {[Finding['kind'], string][]} */
  const heads = [['breaks', 'Breaks'], ['look', 'Look at these'], ['already-failing', 'Already failing before the fix'], ['not-checked', 'Not checked'], ['better', 'Works now, failed before']]
  for (const [kind, title] of heads) {
    const mine = findings.filter((f) => f.kind === kind)
    if (mine.length) lines.push('', `**${title}**`, '', ...mine.map((f) => `- ${f.where}: ${f.what}`))
  }
  for (const problem of new Set([before.pagesProblem, after.pagesProblem])) if (problem) lines.push('', `Pages were not checked: ${problem}`)
  return [`Result: ${result}`, '', ...lines, ''].join('\n')
}

// --- command line -----------------------------------------------------------

/** @param {string[]} args */
async function main(args) {
  /** @param {string} name */
  const option = (name) => { const i = args.indexOf(name); return i < 0 ? '' : args[i + 1] ?? '' }
  const out = resolve(option('--out') || stop('--out <folder> is needed'))
  if (args[0] === 'run') {
    const root = resolve(option('--root') || '.')
    const settings = readSettings(JSON.parse(readFileSync(option('--config') || stop('--config <file> is needed'), 'utf8')))
    const allowed = args.flatMap((a, i) => (a === '--allow-env' ? [args[i + 1] ?? ''] : []))
    const secrets = readdirSync(root).filter((f) => /^\.env($|\.)/.test(f) && !/(example|sample|template)$/.test(f) && !allowed.includes(f))
    if (secrets.length) stop(`${secrets.join(', ')} would be loaded by the app and may hold live keys. Use a clean checkout, or --allow-env <name> after checking it holds sample values only.`)
    if (!Object.keys(settings.commands).length && !settings.pages.length) stop('the settings name no commands and no pages')
    mkdirSync(out, { recursive: true })
    /** @type {Run} */
    const run = { commands: [], pages: [], pagesProblem: '', root }
    for (const [name, command] of Object.entries(settings.commands)) {
      const result = await runCommand(name, command, root, settings, out)
      console.log(`${name}: ${result.ok ? 'passes' : `fails (${result.failures.length} named)`} in ${result.seconds}s`)
      run.commands.push(result)
    }
    if (settings.pages.length) {
      try { run.pages = await runPages(settings, root, out) } catch (error) { run.pagesProblem = text(error) }
      for (const p of run.pages) console.log(`${p.path} ${p.size}: ${p.problem || (p.looks[0] && failing(p.looks[0])) || 'opens'}`)
      if (run.pagesProblem) console.log(`pages: ${run.pagesProblem}`)
    }
    writeFileSync(join(out, 'run.json'), JSON.stringify(run, null, 2))
    return 0
  }
  if (args[0] === 'compare') {
    const [before, after] = [args[1], args[2]]
    if (!before || !after || before.startsWith('--') || after.startsWith('--')) return stop('compare needs the before folder and the after folder')
    /** @param {string} folder @returns {Run} */
    const load = (folder) => (existsSync(join(folder, 'run.json')) ? JSON.parse(readFileSync(join(folder, 'run.json'), 'utf8')) : stop(`${folder} has no finished run`))
    const [old, now] = [load(before), load(after)]
    // An app that starts before the fix and not after is broken, not unproven.
    const dead = !old.pagesProblem && old.pages.length > 0 && now.pagesProblem.startsWith('the app ')
    const findings = compareCommands(old.commands, now.commands)
    if (dead) { findings.push({ kind: 'breaks', where: 'the app', what: `no longer starts: ${now.pagesProblem}` }); now.pagesProblem = '' }
    else if (!now.pagesProblem) findings.push(...comparePages(old.pages, now.pages, await comparePictures(before, after, old, now, out)))
    const result = verdict(old, now, findings)
    mkdirSync(out, { recursive: true })
    writeFileSync(join(out, 'compare.json'), JSON.stringify({ result, findings }, null, 2))
    writeFileSync(join(out, 'compare.md'), summary(result, old, now, findings))
    console.log(summary(result, old, now, findings))
    return result === 'safe' ? 0 : 1
  }
  return stop('use run or compare')
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  main(process.argv.slice(2)).then((code) => process.exit(code), (error) => { console.error(`error: ${text(error)}`); process.exit(2) })
}
