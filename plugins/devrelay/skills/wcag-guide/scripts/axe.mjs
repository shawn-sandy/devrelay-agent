#!/usr/bin/env node
// Run axe-core on one rendered page, in a headless Chrome or Chromium that is already on this machine.
//
//   node axe.mjs <page.html | http://localhost:...> [--project DIR] [--width PIXELS]
//   node axe.mjs --where [--project DIR]    say which axe-core would be used, or what to ask the developer
//   node axe.mjs --download    save a pinned axe-core outside every project (only after the developer says yes)
//   node axe.mjs --decline     remember that the developer said no
//
// axe-core is the project's own copy, or the pinned download. It is never bundled with this skill or installed.
// Exit code: 0 no violations, 1 violations, 2 not run. Needs Node 22 or newer and no packages.
import { execFileSync, spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { delimiter, dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const VERSION = "4.14.1";
const INTEGRITY = "sha512-FHfa+lmNjQZfJz1q8wKqIDwC6DExcHt/pkjNQb09a3NPjCKg2rhu5qb2S4r76ASyFNNtuFooJpZe37OgudVGtQ==";
const CACHE = join(homedir(), ".cache", "devrelay", "axe");
const DECLINED = join(CACHE, "declined");
const DOWNLOADED = join(CACHE, VERSION, "package", "axe.min.js");

class NotRun extends Error {}

const SELF = `node "${fileURLToPath(import.meta.url)}"`;
// Said to the developer as written, so they never have to know what Axe is or where to look for it.
const ASK =
  "Axe is a free accessibility testing engine that checks the page as the browser draws it. " +
  "Without it, problems that only show on the drawn page, such as low text contrast set by a stylesheet, can be missed. " +
  `I can download it once (axe-core ${VERSION}, MPL-2.0, about 0.7 MB) to ${join(CACHE, VERSION)}. ` +
  "It does not touch your project. Download it? Yes or no.";

function projectCopy(start) {
  for (let folder = resolve(start); ; folder = dirname(folder)) {
    const found = join(folder, "node_modules", "axe-core", "axe.min.js");
    if (existsSync(found)) return found;
    if (folder === dirname(folder)) return null;
  }
}

function axeSource(project) {
  const own = projectCopy(project);
  if (own) return { path: own, from: "the project's own copy" };
  if (existsSync(DOWNLOADED)) return { path: DOWNLOADED, from: "the copy downloaded outside the project" };
  if (existsSync(DECLINED)) {
    throw new NotRun(
      "you said no to downloading it, so it was not asked again. The other checks carry on. " +
        `To turn it on later, say "turn on Axe", or run: ${SELF} --download`,
    );
  }
  throw new NotRun(
    "there is no axe-core in this project or kept on this machine. Nothing was downloaded.\n" +
      `Ask the developer, in these words, and wait for yes or no:\n${ASK}\n` +
      `After a yes, run: ${SELF} --download   then run this check again.\n` +
      `After a no, run: ${SELF} --decline   then carry on without Axe.`,
  );
}

function download() {
  const folder = join(CACHE, VERSION);
  const work = mkdtempSync(join(tmpdir(), "axe-"));
  try {
    // `npm pack` fetches the archive only: nothing is installed and no package script runs.
    execFileSync("npm", ["pack", `axe-core@${VERSION}`, "--ignore-scripts"], {
      cwd: work,
      stdio: "pipe",
      shell: process.platform === "win32", // npm is a .cmd file there; no argument holds a path
      timeout: 120000,
    });
    const archive = join(work, `axe-core-${VERSION}.tgz`);
    const got = "sha512-" + createHash("sha512").update(readFileSync(archive)).digest("base64");
    if (got !== INTEGRITY) throw new Error("the downloaded file does not match its pinned checksum");
    mkdirSync(folder, { recursive: true });
    execFileSync("tar", ["-xzf", archive, "-C", folder, "package/axe.min.js", "package/LICENSE"], { stdio: "pipe" });
    rmSync(DECLINED, { force: true });
    console.log(`axe-core ${VERSION} saved in ${folder}. Run the check again.`);
  } catch (error) {
    // The first line that says something, without the command that was run.
    const why = String(error.stderr || error.message).split("\n").find((line) => line.trim()) ?? "unknown error";
    throw new NotRun(
      `axe-core was not downloaded (${why.trim().slice(0, 200)}). ` +
        `To try again once you are online, run: ${SELF} --download. The other checks carry on without it.`,
    );
  } finally {
    rmSync(work, { recursive: true, force: true });
  }
}

function browserPath() {
  const places = [process.env.CHROME_PATH];
  for (const app of ["Google Chrome", "Chromium", "Microsoft Edge"]) {
    places.push(`/Applications/${app}.app/Contents/MacOS/${app}`);
  }
  for (const folder of (process.env.PATH ?? "").split(delimiter)) {
    for (const name of ["google-chrome", "chromium", "chromium-browser", "chrome.exe", "msedge.exe"]) {
      places.push(join(folder, name));
    }
  }
  for (const root of [process.env.PROGRAMFILES, process.env["PROGRAMFILES(X86)"]]) {
    if (root) places.push(join(root, "Google", "Chrome", "Application", "chrome.exe"));
  }
  // A browser Playwright already downloaded.
  for (const cache of [join(homedir(), "Library", "Caches", "ms-playwright"), join(homedir(), ".cache", "ms-playwright")]) {
    if (!existsSync(cache)) continue;
    for (const build of readdirSync(cache).filter((name) => name.startsWith("chromium_headless_shell-")).sort().reverse()) {
      for (const inner of readdirSync(join(cache, build)).filter((name) => name.startsWith("chrome"))) {
        places.push(join(cache, build, inner, "chrome-headless-shell"));
      }
    }
  }
  const found = places.find((place) => place && existsSync(place));
  if (!found) throw new NotRun("no Chrome or Chromium was found (set CHROME_PATH to one)");
  return found;
}

function address(target) {
  if (/^[a-z][a-z0-9+.-]+:\/\//i.test(target)) {
    const url = new URL(target);
    const local = ["localhost", "127.0.0.1", "[::1]"].includes(url.hostname) || url.hostname.endsWith(".localhost");
    if (!["http:", "https:"].includes(url.protocol) || !local) {
      throw new NotRun("only a file or a page on this machine (localhost) is tested");
    }
    return url.href;
  }
  if (!existsSync(target)) throw new NotRun(`there is no page at ${target}`);
  return pathToFileURL(resolve(target)).href;
}

const pause = (ms) => new Promise((done) => setTimeout(done, ms));

/** The promise, or an error once the time is up. The timer is cleared, so it never keeps the script running. */
function within(ms, promise, what) {
  let timer;
  const late = new Promise((_, fail) => (timer = setTimeout(() => fail(new NotRun(`${what} took too long`)), ms)));
  return Promise.race([promise, late]).finally(() => clearTimeout(timer));
}

/** A DevTools connection to one page. */
async function connect(url) {
  const socket = new WebSocket(url);
  await within(
    15000,
    new Promise((done, fail) => {
      socket.onopen = done;
      socket.onerror = () => fail(new NotRun("the browser did not accept a connection"));
    }),
    "connecting to the browser",
  );
  let last = 0;
  const waiting = new Map();
  const events = new Map();
  socket.onmessage = ({ data }) => {
    const message = JSON.parse(data);
    // The name comes from the browser, so call only a handler this script added.
    const handle = events.get(message.method);
    if (typeof handle === "function") handle(message.params);
    const call = waiting.get(message.id);
    if (!call) return;
    waiting.delete(message.id);
    if (message.error) call.fail(new NotRun(message.error.message));
    else call.done(message.result);
  };
  return {
    send: (method, params = {}) =>
      within(
        60000,
        new Promise((done, fail) => {
          waiting.set(++last, { done, fail });
          socket.send(JSON.stringify({ id: last, method, params }));
        }),
        "the page",
      ),
    once: (method) => new Promise((done) => events.set(method, done)),
    on: (method, handle) => events.set(method, handle),
    close: () => socket.close(),
  };
}

async function evaluate(page, expression) {
  const { result, exceptionDetails } = await page.send("Runtime.evaluate", {
    expression,
    awaitPromise: true,
    returnByValue: true,
  });
  if (exceptionDetails) throw new NotRun(`axe did not run on the page: ${exceptionDetails.text}`);
  return result.value;
}

/** Each result marked with the colour scheme it was found in: "light", "dark" or "both". */
function merged(light, dark) {
  const found = new Map(light.map((rule) => [JSON.stringify(rule), { ...rule, colorScheme: "light" }]));
  for (const rule of dark) {
    const key = JSON.stringify(rule);
    found.set(key, { ...rule, colorScheme: found.has(key) ? "both" : "dark" });
  }
  return [...found.values()];
}

async function run(url, source, width) {
  const profile = mkdtempSync(join(tmpdir(), "axe-browser-"));
  // The mock keychain stops macOS asking for the login keychain; a page is only read, so nothing is ever saved.
  const browser = spawn(
    browserPath(),
    ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run", "--disable-gpu",
     "--use-mock-keychain", "about:blank"],
    { stdio: "ignore" },
  );
  let failed = null;
  browser.on("error", (error) => (failed = error));
  try {
    const portFile = join(profile, "DevToolsActivePort");
    let port = "";
    for (let tries = 0; tries < 200 && !port; tries++) {
      if (failed || browser.exitCode !== null) throw new NotRun("the browser did not start");
      if (existsSync(portFile)) port = readFileSync(portFile, "utf8").split("\n")[0];
      if (!port) await pause(100);
    }
    const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    const page = await connect(targets.find((target) => target.type === "page").webSocketDebuggerUrl);
    // A dialog stops the page until it is answered.
    page.on("Page.javascriptDialogOpening", () => page.send("Page.handleJavaScriptDialog", { accept: false }).catch(() => {}));
    await page.send("Page.enable");
    await page.send("Emulation.setDeviceMetricsOverride", { width, height: 900, deviceScaleFactor: 1, mobile: false });
    const loaded = page.once("Page.loadEventFired");
    const scheme = (value) =>
      page.send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value }] });
    const test = async (load) => {
      await within(15000, load, "loading").catch(() => {}); // test what has been drawn by then
      await pause(500); // let a script finish drawing
      await evaluate(page, source);
      return evaluate(
        page,
        `axe.run(document, {resultTypes: ["violations", "incomplete"]}).then((result) => {
        const short = (rules) => rules.map((rule) => ({
          id: rule.id, help: rule.help, impact: rule.impact,
          criteria: rule.tags.filter((tag) => /^wcag\\d{3,}$/.test(tag)),
          bestPractice: rule.tags.includes("best-practice"),
          nodes: rule.nodes.slice(0, 5).map((node) => ({target: node.target.join(" "), why: node.failureSummary})),
        }));
        return {violations: short(result.violations), incomplete: short(result.incomplete)};
      })`,
      );
    };
    await scheme("light");
    const { errorText } = await page.send("Page.navigate", { url });
    if (errorText) throw new NotRun(`the page did not load: ${errorText}`);
    const light = await test(loaded);
    // A page can have colours of its own for dark mode, so it is drawn and tested again.
    await scheme("dark");
    const reloaded = page.once("Page.loadEventFired");
    await page.send("Page.reload");
    const dark = await test(reloaded);
    const found = {
      colorSchemes: ["light", "dark"],
      violations: merged(light.violations, dark.violations),
      incomplete: merged(light.incomplete, dark.incomplete),
    };
    page.close();
    return found;
  } finally {
    browser.kill();
    await pause(200);
    rmSync(profile, { recursive: true, force: true });
  }
}

async function main(args) {
  if (args.includes("--download")) return download(), 0;
  if (args.includes("--decline")) {
    mkdirSync(CACHE, { recursive: true });
    writeFileSync(DECLINED, "");
    console.log(`Remembered: axe-core will not be downloaded. To turn it on later, run: ${SELF} --download`);
    return 0;
  }
  const options = { "--project": process.cwd(), "--width": "1280" };
  const targets = [];
  for (let at = 0; at < args.length; at++) {
    if (args[at] in options) options[args[at]] = args[++at];
    else if (args[at] !== "--where") targets.push(args[at]);
  }
  if (args.includes("--where")) {
    const { path, from } = axeSource(options["--project"]);
    console.log(`Using ${from}: ${path}`);
    return 0;
  }
  if (targets.length !== 1) throw new NotRun("give one page: a file or a localhost address");
  if (typeof WebSocket !== "function") throw new NotRun("this needs Node 22 or newer");
  const url = address(targets[0]);
  const { path, from } = axeSource(options["--project"]);
  const found = await run(url, readFileSync(path, "utf8"), Number(options["--width"]));
  console.log(JSON.stringify({ page: url, axe: from, ...found }, null, 2));
  return found.violations.length ? 1 : 0;
}

main(process.argv.slice(2)).then(
  (code) => (process.exitCode = code),
  (error) => {
    console.log(`Axe not run: ${error.message}`);
    process.exitCode = 2;
  },
);
