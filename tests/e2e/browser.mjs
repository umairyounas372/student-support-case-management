// Dependency-free Chrome/Edge integration test using an isolated temporary profile.
// It exercises actual DOM forms and fetches against a disposable loopback server.
import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { existsSync, readFileSync, mkdtempSync, rmSync, mkdirSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { checkApplication } from './readiness.mjs'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')
const python = process.env.E2E_PYTHON || path.join(root, process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python')
const browserPath = process.env.E2E_BROWSER || [
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
].find(existsSync)
assert(browserPath, 'Set E2E_BROWSER to an installed Chrome or Edge executable.')
assert(existsSync(path.join(root, 'frontend/dist/index.html')), 'Run npm run build first.')
const profile = mkdtempSync(path.join(tmpdir(), 'support-browser-'))
const wait = ms => new Promise(resolve => setTimeout(resolve, ms))
let server, chrome, socket
const results = []
const failures = []
const diagnostic = { phase: 'initialising', browserLogs: [], failedRequests: [], httpErrors: [] }
const artifactDirectory = path.join(root, 'test-results', 'e2e')
let diagnosticEvaluate, diagnosticCommand
let serverOutput = '', serverError = ''

async function until(fn, label, timeout = 30000) {
  const started = Date.now()
  while (Date.now() - started < timeout) {
    const value = await fn()
    if (value) return value
    await wait(100)
  }
  throw new Error(`Timed out: ${label}`)
}

try {
  server = spawn(python, [path.join(root, 'tests/e2e/server.py')], { cwd: root, windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'] })
  server.stdout.on('data', chunk => { serverOutput += chunk })
  server.stderr.on('data', chunk => { serverError += chunk })
  server.on('error', error => { failures.push(error.message) })
  const port = await until(() => {
    const match = serverOutput.match(/"e2e_port":\s*"?(\d+)/)
    if (server.exitCode !== null) throw new Error(`Test server failed: ${serverError}`)
    return match && Number(match[1])
  }, 'disposable server')
  const base = `http://127.0.0.1:${port}`
  diagnostic.preflight = await checkApplication(base)
  diagnostic.phase = 'launching browser'
  let browserError = ''
  chrome = spawn(browserPath, ['--headless=new', '--disable-gpu', '--remote-debugging-port=0', `--user-data-dir=${profile}`,
    '--no-first-run', '--no-default-browser-check', '--disable-background-networking', '--disable-sync',
    '--disable-crash-reporter', '--disable-breakpad', '--disable-crashpad-for-testing', '--noerrdialogs',
    '--no-proxy-server', '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
    '--remote-allow-origins=http://localhost', base], { windowsHide: true, stdio: ['ignore', 'ignore', 'pipe'] })
  chrome.stderr.on('data', chunk => { browserError += chunk })
  chrome.on('error', error => { failures.push(error.message) })
  const activePort = path.join(profile, 'DevToolsActivePort')
  const debuggingPort = await until(() => {
    if (chrome.exitCode !== null) throw new Error(`Isolated browser exited (${chrome.exitCode}): ${browserError.slice(-1200)}`)
    return existsSync(activePort) && readFileSync(activePort, 'utf8').split('\n')[0]
  }, 'headless browser')
  // Attach to the application target, not a transient startup/about:blank tab.
  // Launching the URL directly avoids a competing Page.navigate during startup.
  const target = await until(async () => {
    const targets = await (await fetch(`http://127.0.0.1:${debuggingPort}/json/list`)).json()
    return targets.find(item => item.type === 'page' && item.url?.startsWith(base + '/'))
  }, 'application browser target')
  socket = new WebSocket(target.webSocketDebuggerUrl)
  await new Promise((resolve, reject) => { socket.addEventListener('open', resolve, { once: true }); socket.addEventListener('error', reject, { once: true }) })
  let sequence = 0
  const pending = new Map()
  socket.addEventListener('message', event => {
    const message = JSON.parse(event.data)
    if (message.id && pending.has(message.id)) {
      const callback = pending.get(message.id); pending.delete(message.id)
      if (message.error) callback.reject(new Error(message.error.message)); else callback.resolve(message.result)
    }
    if (message.method === 'Runtime.exceptionThrown') failures.push(message.params.exceptionDetails.exception?.description || message.params.exceptionDetails.text)
    if (message.method === 'Log.entryAdded') diagnostic.browserLogs.push(message.params.entry)
    if (message.method === 'Network.loadingFailed') diagnostic.failedRequests.push(message.params)
    if (message.method === 'Network.responseReceived' && message.params.response.status >= 400) {
      diagnostic.httpErrors.push({ url: message.params.response.url, status: message.params.response.status })
    }
  })
  function command(method, params = {}) {
    return new Promise((resolve, reject) => {
      const id = ++sequence
      const timer = setTimeout(() => { pending.delete(id); reject(new Error(`CDP timed out: ${method}`)) }, 15000)
      pending.set(id, { resolve: value => { clearTimeout(timer); resolve(value) }, reject: error => { clearTimeout(timer); reject(error) } })
      socket.send(JSON.stringify({ id, method, params }))
    })
  }
  async function evaluate(expression) {
    const result = await command('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.text + ' ' + result.exceptionDetails.exception?.description)
    return result.result.value
  }
  diagnosticEvaluate = evaluate
  diagnosticCommand = command
  async function text() { return evaluate('document.body.innerText') }
  async function hasText(value) {
    return until(async () => {
      if (failures.length) throw new Error(`Browser JavaScript failed: ${failures[0]}`)
      return (await text()).includes(value)
    }, value)
  }
  async function click(label) {
    await until(() => evaluate(`!![...document.querySelectorAll('button')].find(b=>b.textContent.trim()===${JSON.stringify(label)}&&!b.disabled)`), `button ${label}`)
    await evaluate(`[...document.querySelectorAll('button')].find(b=>b.textContent.trim()===${JSON.stringify(label)}&&!b.disabled).click()`)
  }
  async function fill(selector, value) {
    await evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});if(!e)throw new Error('Missing field');const proto=e.tagName==='TEXTAREA'?HTMLTextAreaElement.prototype:HTMLInputElement.prototype;Object.getOwnPropertyDescriptor(proto,'value').set.call(e,${JSON.stringify(value)});e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));})()`)
  }
  async function select(selector, value) {
    await evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});e.value=${JSON.stringify(value)};e.dispatchEvent(new Event('change',{bubbles:true}));})()`)
  }
  async function login(name) {
    diagnostic.phase = `signing in as ${name}`
    await hasText('Welcome back')
    await fill('#login', name); await fill('#password', 'synthetic browser test passphrase'); await click('Sign in')
    await hasText('Support cases')
  }
  async function logout() {
    await evaluate("document.querySelector('.profile-trigger').click()")
    await click('Sign out'); await hasText('Welcome back')
  }
  await command('Runtime.enable')
  await command('Log.enable')
  await command('Network.enable')
  await command('Page.enable')
  await command('Page.bringToFront')
  diagnostic.phase = 'waiting for application document'
  await until(() => evaluate(`location.origin === ${JSON.stringify(base)} && document.readyState !== 'loading'`), 'application document readiness')
  await login('student')
  await evaluate("document.querySelector('.profile-trigger').click()")
  await hasText('E2E001')
  await command('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 })
  assert.equal(await evaluate("document.querySelector('.profile-trigger').getAttribute('aria-expanded')"), 'false')
  results.push('Profile identity and Escape dismissal')
  await click('New request')
  await select('#category', 'Wellbeing')
  const xss = '<script>window.e2eXss=true</script> Synthetic support request'
  await fill('#description', xss); await click('Submit request'); await hasText(xss)
  assert.equal(await evaluate('window.e2eXss === true'), false)
  const caseId = await evaluate("document.querySelector('.case-detail .case-id').textContent")
  results.push('Student request and stored-script inert rendering')
  await logout(); await login('other.student')
  assert(!(await text()).includes(caseId))
  assert.equal(await evaluate(`fetch('/api/cases/${caseId}').then(r=>r.status)`), 404)
  results.push('Cross-student case access denied')
  await logout(); await login('admin')
  await until(() => evaluate("!!document.querySelector('.case-item')"), 'case list')
  await evaluate("document.querySelector('.case-item').click()")
  await hasText('Save assignment')
  const staffId = await until(() => evaluate("[...document.querySelectorAll('#assignee option')].find(o=>o.textContent==='Synthetic Adviser')?.value"), 'staff option')
  await select('#assignee', staffId); await click('Save assignment')
  await until(() => evaluate("document.querySelector('.case-detail').innerText.includes('Assigned: Synthetic Adviser')"), 'assignment saved')
  await select('#next-status', 'In Progress'); await click('Update status')
  await until(() => evaluate("document.querySelector('.case-detail .badge').textContent==='In Progress'"), 'status saved')
  results.push('Administrator assignment and status workflow')
  await logout(); await login('staff')
  await until(() => evaluate("!!document.querySelector('.case-item')"), 'assigned staff case')
  await evaluate("document.querySelector('.case-item').click()")
  await hasText('Save private note')
  await fill('#internal-note', 'Synthetic private staff note'); await click('Save private note'); await hasText('Synthetic private staff note')
  await fill('#public-message', 'Synthetic public staff response'); await click('Send message'); await hasText('Synthetic public staff response')
  results.push('Staff private notes and public responses')
  await logout(); await login('student')
  await until(() => evaluate("!!document.querySelector('.case-item')"), 'student case')
  await evaluate("document.querySelector('.case-item').click()")
  await hasText('Synthetic public staff response')
  assert(!(await text()).includes('Synthetic private staff note'))
  assert.equal(await evaluate(`fetch('/api/cases/${caseId}/notes').then(r=>r.status)`), 403)
  results.push('Student sees public response but cannot read internal notes')
  await logout(); await login('admin'); await click('Settings'); await hasText('Custom roles')
  await fill('#role-name', 'Browser read-only adviser')
  await evaluate("document.querySelector('fieldset input').click()")
  await click('Create role'); await hasText('Role saved.')
  const accountId = await evaluate("[...document.querySelectorAll('#access-user option')].find(o=>o.textContent.includes('Synthetic Adviser'))?.value")
  await select('#access-user', accountId)
  const roleId = await evaluate("[...document.querySelectorAll('#assigned-role option')].find(o=>o.textContent==='Browser read-only adviser')?.value")
  await select('#assigned-role', roleId); await click('Save user access'); await hasText('Access saved.')
  await logout(); await login('staff')
  await until(() => evaluate("!!document.querySelector('.case-item')"), 'read-only case')
  await evaluate("document.querySelector('.case-item').click()")
  await hasText('Synthetic public staff response')
  assert(!(await text()).includes('Update status')); assert(!(await text()).includes('Send message')); assert(!(await text()).includes('Internal staff notes'))
  assert.equal(await evaluate(`(async()=>{const t=await fetch('/api/auth/csrf').then(r=>r.json());return (await fetch('/api/cases/${caseId}/status',{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':t.csrf_token},body:JSON.stringify({version:1,status:'Closed'})})).status})()`), 403)
  results.push('Custom role UI restrictions and direct API denial')
  await command('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true })
  assert.equal(await evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'), true)
  results.push('390px viewport without horizontal overflow on staff case view')
  assert.deepEqual(failures, [], 'Browser runtime exceptions')
  console.log(JSON.stringify({ status: 'passed', checks: results, isolated: true }, null, 2))
} catch (error) {
  diagnostic.error = error.message
  diagnostic.runtimeExceptions = failures
  diagnostic.serverLog = serverError.slice(-4000)
  try {
    if (diagnosticEvaluate) diagnostic.page = await diagnosticEvaluate('({url:location.href,title:document.title,readyState:document.readyState,text:document.body?.innerText?.slice(0,5000),scripts:[...document.scripts].map(s=>s.src)})')
  } catch { diagnostic.page = { unavailable: true } }
  mkdirSync(artifactDirectory, { recursive: true })
  writeFileSync(path.join(artifactDirectory, 'failure.json'), JSON.stringify(diagnostic, null, 2))
  try {
    if (diagnosticCommand) {
      const screenshot = await diagnosticCommand('Page.captureScreenshot', { format: 'png' })
      writeFileSync(path.join(artifactDirectory, 'failure.png'), Buffer.from(screenshot.data, 'base64'))
    }
  } catch { /* diagnostics must not replace the actual test failure */ }
  console.error(JSON.stringify({ status: 'failed', completed: results, ...diagnostic }, null, 2))
  process.exitCode = 1
} finally {
  socket?.close()
  if (chrome) { chrome.kill(); await wait(600) }
  if (server) server.kill()
  try {
    assert.equal(path.dirname(path.resolve(profile)), path.resolve(tmpdir()))
    assert(path.basename(profile).startsWith('support-browser-'))
    rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 })
  } catch { /* isolated temporary test profile only; no application data */ }
}
