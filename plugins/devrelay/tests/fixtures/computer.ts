import type { On } from 'claude-code'

import { commands, files, HOME } from './machine'

/** Stands for the computer beneath the mod: files in memory, and each command answered from a table. */
export function computer(on: On, disk = files(), run = commands(), withClock = true, withProcess = true) {
  const under = (folder: string) => Object.keys(disk).filter(path => path.startsWith(`${folder}/`))
  on('env.get', (_, e) => ({ value: e.name === 'HOME' ? HOME : undefined }))
  on('session.cwd', () => ({ value: `${HOME}/work` }))
  if (withClock) on('clock.now', () => ({ value: Date.UTC(2030, 0, 2) }))
  on('fs.exists', (_, e) => ({ value: e.path in disk || under(e.path).length > 0 }))
  on('fs.read', (_, e) => ({ value: disk[e.path]! }))
  on('fs.list', (_, e) => {
    const names = new Set(under(e.path).map(path => path.slice(e.path.length + 1).split('/')[0]!))
    return {
      value: [...names].map(name => ({ name, kind: `${e.path}/${name}` in disk ? ('file' as const) : ('dir' as const), size: 0, mtimeMs: 0, isLink: false })),
    }
  })
  on('fs.write', (_, e) => {
    disk[e.path] = e.text
    return { value: { isSet: true, version: 1 } }
  })
  if (withProcess) on('process.run', (_, e) => {
    const stdout = run[e.argv.join(' ')]
    return { value: { exitCode: stdout === undefined ? 1 : 0, stdout: stdout ?? '', stderr: '', isStdoutTruncated: false, isStderrTruncated: false } }
  })
  return disk
}
