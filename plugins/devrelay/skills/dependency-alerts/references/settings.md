# Settings for a repository

An optional file in the repository, `.devrelay/dependency-alerts.json`. Every key is optional.

```json
{
  "commands": {
    "types": "npm run type-check",
    "tests": "npx vitest run",
    "build": "npm run build"
  },
  "app": { "start": "npm run dev -- --port 4399", "url": "http://localhost:4399", "readySeconds": 120 },
  "env": { "DATABASE_URL": "file:./sample.db" },
  "pages": [
    "/about",
    { "path": "/sign-in", "must": true },
    {
      "path": "/orders",
      "must": true,
      "steps": [{ "fill": ["Search", "Sample"] }, { "click": "Find" }, { "see": "Sample order" }]
    }
  ]
}
```

- **`commands`** run in this order. Each must end by itself: use a test runner's single-run mode, not its watch mode. `commandSeconds` at the top level changes the 1200 second limit.
- **`app.start`** may start more than one program, such as a sample database beside the app. `app.url` must be on this computer. Use a port nothing else uses: the check refuses to run if something already answers there.
- **`env`** holds sample values only. The app gets these and a few basics such as `PATH`, not the rest of your shell, so a real key there does not reach it. The check stops on a value that looks like a live key, and on a `.env` file in the checkout.
- **`pages`** are paths. `must` marks one that must never break: if it cannot be checked, the fix is not proven.
- **`steps`** use a page after it opens: `click` (a button, link or tab by its name), `fill` (a field's label and the text), `press` (a key) and `see` (text that must show). Start a value with `css=` to use a selector. Steps run against sample data, so they may submit a form.

## Working it out without a file

1. Commands: the scripts in `package.json`, and what the CI workflow runs. Prefer CI's own commands and its dummy environment values.
2. Pages: the home page, sign-in, and one page for each main route. Add a page with a list, one with a form and one with a chart or picture if there are any.
3. Pages behind a sign-in: look for a development sign-in, a test user or a mock mode in the project's instructions. Never use a real account. Without one, those pages are not checked.
4. Data: use the project's seed or fixtures with a local database. If that is not possible, a small local server that answers the app's data calls with invented rows is enough to draw the pages. Keep it out of the repository.
5. Say in the report which commands and pages you chose, and offer the file.

## What the check compares

Each page is opened twice at computer size (1280 pixels) and twice at phone size (390 pixels). What differs between the two visits is left out, and so are times such as "5m ago" and "10:42". The app is started once to build its pages and again before anything is recorded. If a page stops the app, it is started again and only that page is blamed.

A text that depends on the time of day, such as a greeting, can still differ when the two runs are hours apart. Then run both sides again, close together.

| It breaks if | It needs a look if |
| --- | --- |
| a command that passed fails, or a new test fails | a command fails on both sides in a way that cannot be told apart |
| a page no longer opens, answers with an error, shows a development error screen or ends elsewhere | text changed |
| a heading, button, link or field is gone | a new heading or control appeared |
| a script crashes, or a local request or image fails | there is a new error in the console |
| something that opened when pressed no longer does, or a step fails | more of the picture changed than between two visits |
| the page became wider than the screen | |

The browser can reach this computer only, also when a page redirects elsewhere. A server started by the app can still reach the internet, which is why `env` must hold sample values.
