// Browser stand-in for the node:path functions renderPlanHtml uses.
const norm = p => p.replace(/\\/g, '/');
export const basename = p => norm(p).split('/').filter(Boolean).pop() || '';
export const dirname = p => { const s = norm(p).split('/'); s.pop(); return s.join('/') || '.'; };
export function relative(from, to) {
  const a = norm(from).split('/').filter(x => x && x !== '.'), b = norm(to).split('/').filter(x => x && x !== '.');
  let i = 0; while (i < a.length && a[i] === b[i]) i++;
  return [...a.slice(i).map(() => '..'), ...b.slice(i)].join('/');
}
export const resolve = p => p;
export const posix = { basename, dirname, relative };
export function matchesGlob(path, pattern) {
  const re = norm(pattern).replace(/[.+^${}()|[\]]/g, '\\$&')
    .replace(/\*\*\/?/g, '\u0000').replace(/\*/g, '[^/]*').replace(/\?/g, '[^/]').replace(/\u0000/g, '(?:.*/)?');
  return new RegExp('^' + re + '$').test(norm(path));
}
