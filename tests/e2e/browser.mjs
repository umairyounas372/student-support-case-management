// Compatibility entrypoint; browser lifecycle/navigation belong to Playwright.
import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
const directory = path.dirname(fileURLToPath(import.meta.url))
const cli = path.join(directory, 'node_modules/@playwright/test/cli.js')
const npmCli = [
  process.env.npm_execpath,
  path.join(path.dirname(process.execPath), 'node_modules/npm/bin/npm-cli.js'),
  path.resolve(
    path.dirname(process.execPath),
    '../lib/node_modules/npm/bin/npm-cli.js',
  ),
].find((value) => value && existsSync(value))
if (!existsSync(cli)) {
  console.error(
    'Install browser-test dependencies: cd tests/e2e; npm ci; npx playwright install chromium',
  )
  process.exitCode = 1
} else if (!npmCli) {
  console.error(
    'Run npm test from tests/e2e so the frontend is rebuilt before testing.',
  )
  process.exitCode = 1
} else {
  const child = spawn(process.execPath, [npmCli, '--prefix', directory, 'test'], {
    cwd: path.resolve(directory, '../..'),
    windowsHide: true,
    stdio: 'inherit',
  })
  child.on('error', (error) => {
    console.error(error.message)
    process.exitCode = 1
  })
  child.on('exit', (code) => {
    process.exitCode = code ?? 1
  })
}
