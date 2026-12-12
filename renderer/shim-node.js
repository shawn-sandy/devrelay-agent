// Browser stand-ins for the Node modules the CLI half of build-plan-html.mjs imports.
// The CLI code never runs in the browser; these only satisfy the bundler.
const unavailable = () => { throw new Error('Not available in the browser'); };
export const execFileSync = unavailable;
export const readFileSync = unavailable;
export const writeFileSync = unavailable;
export const mkdirSync = unavailable;
export const realpathSync = (p) => p;
export const pathToFileURL = (p) => ({ href: String(p) });
