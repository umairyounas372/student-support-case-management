// UI actions use Playwright locators and auto-waiting, not manual CDP.
import { test as base, expect } from '@playwright/test'
import { spawn } from 'node:child_process'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { checkApplication } from './readiness.mjs'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')
const python =
  process.env.E2E_PYTHON ||
  path.join(
    root,
    process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python',
  )
const password = 'synthetic browser test passphrase'
const test = base.extend({
  supportServer: [
    async ({}, use) => {
      let log = ''
      const child = spawn(python, [path.join(root, 'tests/e2e/server.py')], {
        cwd: root,
        windowsHide: true,
        stdio: ['ignore', 'pipe', 'pipe'],
      })
      child.stderr.on('data', (chunk) => {
        log = (log + chunk.toString()).slice(-8000)
      })
      try {
        const port = await new Promise((resolve, reject) => {
          let output = ''
          const timer = setTimeout(
            () => reject(new Error(`Disposable server startup timed out: ${log}`)),
            30000,
          )
          child.once('error', (error) => {
            clearTimeout(timer)
            reject(error)
          })
          child.once('exit', (code) => {
            clearTimeout(timer)
            reject(new Error(`Disposable server exited (${code}): ${log}`))
          })
          child.stdout.on('data', (chunk) => {
            output += chunk.toString()
            const match = output.match(/"e2e_port":\s*"?(\d+)/)
            if (match) {
              clearTimeout(timer)
              resolve(Number(match[1]))
            }
          })
        })
        const url = `http://127.0.0.1:${port}`
        await checkApplication(url)
        await use({ url, log: () => log })
      } finally {
        child.kill()
      }
    },
    { scope: 'worker' },
  ],
  baseURL: async ({ supportServer }, use) => {
    await use(supportServer.url)
  },
})

async function login(page, account) {
  await expect(
    page.getByRole('heading', { name: 'Welcome back', exact: true }),
  ).toBeVisible()
  await page.getByLabel('Username', { exact: true }).fill(account)
  await page.getByLabel('Password', { exact: true }).fill(password)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await expect(
    page.getByRole('heading', {
      name:
        account === 'admin'
          ? 'Support cases'
          : account === 'staff'
            ? 'Assigned cases'
            : 'My support requests',
      exact: true,
    }),
  ).toBeVisible()
}
async function logout(page) {
  await page.locator('.profile-trigger').click()
  await page.getByRole('button', { name: 'Sign out', exact: true }).click()
  await expect(
    page.getByRole('heading', { name: 'Welcome back', exact: true }),
  ).toBeVisible()
}
async function openCase(page) {
  await expect(page.locator('.case-item')).toHaveCount(1)
  await page.locator('.case-item').click()
  await expect(
    page.getByRole('heading', { name: 'Support request', exact: true }),
  ).toBeVisible()
}

test('student, administrator and staff security workflows', async ({
  page,
  context,
  supportServer,
}, testInfo) => {
  const runtimeErrors = [],
    browserLogs = []
  page.on('pageerror', (error) => runtimeErrors.push(error.message))
  page.on('console', (message) => {
    if (message.type() === 'error') browserLogs.push(message.text())
  })
  let caseId
  try {
    await test.step('Load compiled login page', async () => {
      const response = await page.goto('/', { waitUntil: 'domcontentloaded' })
      expect(response?.status()).toBe(200)
      await expect(page).toHaveTitle('Student Support Case Management System')
      await expect(page.getByAltText('Leeds Trinity University')).toBeVisible()
      await expect
        .poll(() =>
          page
            .getByAltText('Leeds Trinity University')
            .evaluate((image) => image.complete && image.naturalWidth > 0),
        )
        .toBe(true)
      await page.screenshot({ path: testInfo.outputPath('login.png'), fullPage: true })
      await login(page, 'student')
      await page.getByRole('button', { name: 'All requests', exact: true }).click()
      await expect(page.getByText('Loading cases...', { exact: true })).toHaveCount(0)
      await page.screenshot({
        path: testInfo.outputPath('requests.png'),
        fullPage: true,
      })
    })
    await test.step('Authenticated profile and Escape dismissal', async () => {
      await expect(page.locator('.profile-trigger')).toContainText('Synthetic Student')
      await page.locator('.profile-trigger').click()
      await expect(
        page.getByRole('region', { name: 'Signed-in profile' }),
      ).toContainText('E2E001')
      await page.keyboard.press('Escape')
      await expect(page.locator('.profile-trigger')).toHaveAttribute(
        'aria-expanded',
        'false',
      )
    })
    await test.step('Student request with inert script text', async () => {
      await page.getByRole('button', { name: 'New request', exact: true }).click()
      await page
        .getByLabel('Support category', { exact: true })
        .selectOption('Wellbeing')
      const payload = '<script>window.e2eXss=true</script> Synthetic support request'
      await page.getByLabel('How can we help?', { exact: true }).fill(payload)
      await page.getByRole('button', { name: 'Submit request', exact: true }).click()
      await expect(page.locator('.case-detail .description')).toHaveText(payload)
      await page.screenshot({
        path: testInfo.outputPath('conversation.png'),
        fullPage: true,
      })
      expect(await page.evaluate(() => window.e2eXss === true)).toBe(false)
      caseId = (await page.locator('.case-detail .case-id').textContent()).trim()
    })
    await test.step('Cross-student UI and API isolation', async () => {
      await logout(page)
      await login(page, 'other.student')
      await expect(page.locator('.case-item')).toHaveCount(0)
      expect((await context.request.get(`/api/cases/${caseId}`)).status()).toBe(404)
    })
    await test.step('Administrator assignment and case status', async () => {
      await logout(page)
      await login(page, 'admin')
      await openCase(page)
      await page
        .getByLabel('Assign a support staff member')
        .selectOption({ label: 'Synthetic Adviser' })
      await page.getByRole('button', { name: 'Save assignment', exact: true }).click()
      await expect(page.locator('.case-detail')).toContainText(
        'Assigned: Synthetic Adviser',
      )
      await page
        .getByLabel('Change status', { exact: true })
        .selectOption('In Progress')
      await page.getByRole('button', { name: 'Update status', exact: true }).click()
      await expect(page.locator('.case-detail > .case-heading .badge')).toHaveText(
        'In Progress',
      )
    })
    await test.step('Assigned staff private note and public response', async () => {
      await logout(page)
      await login(page, 'staff')
      await openCase(page)
      await page.getByRole('button', { name: /Internal notes/ }).click()
      await page
        .getByLabel('Add an internal note', { exact: true })
        .fill('Synthetic private staff note')
      await page.getByRole('button', { name: 'Save private note', exact: true }).click()
      await expect(page.locator('.internal .entry')).toContainText(
        'Synthetic private staff note',
      )
      await page.getByRole('button', { name: 'Conversation', exact: true }).click()
      await page
        .getByLabel('Add a message', { exact: true })
        .fill('Synthetic public staff response')
      await page.getByRole('button', { name: 'Send message', exact: true }).click()
      await expect(page.locator('.timeline:not(.internal) .entry')).toContainText(
        'Synthetic public staff response',
      )
    })
    await test.step('Private notes remain hidden from student', async () => {
      await logout(page)
      await login(page, 'student')
      await openCase(page)
      await expect(page.locator('.timeline:not(.internal) .entry')).toContainText(
        'Synthetic public staff response',
      )
      await expect(page.locator('.internal')).toHaveCount(0)
      expect((await context.request.get(`/api/cases/${caseId}/notes`)).status()).toBe(
        403,
      )
    })
    await test.step('Account editor, account creation and audit details remain usable', async () => {
      await logout(page)
      await login(page, 'admin')
      await page.getByRole('button', { name: 'Accounts', exact: true }).click()
      await expect(page.locator('.accounts-table tbody tr')).toHaveCount(4)
      await page.getByRole('button', { name: 'Synthetic Adviser', exact: true }).click()
      await expect(
        page.getByRole('heading', { name: 'Edit account', exact: true }),
      ).toBeVisible()
      await page.screenshot({
        path: testInfo.outputPath('accounts.png'),
        fullPage: true,
      })
      await page
        .locator('.account-editor summary')
        .filter({ hasText: 'Reset password' })
        .click()
      await expect(
        page.getByLabel('Your administrator password', { exact: true }),
      ).toHaveAttribute('type', 'password')
      await page.getByRole('button', { name: 'Create account', exact: true }).click()
      await page.getByLabel('Username', { exact: true }).fill('extra.student')
      await page
        .getByLabel('Full name', { exact: true })
        .fill('Extra Synthetic Student')
      await page.getByLabel('Student number', { exact: true }).fill('E2E003')
      await page.getByLabel('Course', { exact: true }).fill('Computing')
      await page.getByLabel('Temporary password', { exact: true }).fill(password)
      await page.getByRole('button', { name: 'Create account', exact: true }).click()
      await expect(page.locator('.account-editor')).toContainText(
        'Extra Synthetic Student',
      )
      await page.getByRole('button', { name: 'Audit activity', exact: true }).click()
      await page
        .getByRole('button', { name: 'View details', exact: true })
        .first()
        .click()
      await expect(page.locator('.audit-detail-body')).toContainText('Performed by:')
    })
    await test.step('Administrator creates and assigns read-only role', async () => {
      await logout(page)
      await login(page, 'admin')
      await page.getByRole('button', { name: 'Settings', exact: true }).click()
      await page
        .getByLabel('Role name', { exact: true })
        .fill('Browser read-only adviser')
      await page
        .getByLabel('View scoped cases and conversations', { exact: true })
        .check()
      await page.getByRole('button', { name: 'Create role', exact: true }).click()
      await expect(page.getByRole('status')).toContainText('Role saved.')
      await page.screenshot({ path: testInfo.outputPath('roles.png'), fullPage: true })
      await page.getByRole('button', { name: 'User access', exact: true }).click()
      await page
        .getByLabel('Select an account', { exact: true })
        .selectOption({ label: 'Synthetic Adviser - staff (staff)' })
      await page
        .getByLabel('Role', { exact: true })
        .selectOption({ label: 'Browser read-only adviser' })
      await page.getByRole('button', { name: 'Save user access', exact: true }).click()
      await expect(page.getByRole('status')).toContainText('Access saved.')
    })
    await test.step('Custom-role restrictions enforced in UI and direct API', async () => {
      await logout(page)
      await login(page, 'staff')
      await openCase(page)
      await expect(
        page.getByRole('button', { name: 'Update status', exact: true }),
      ).toHaveCount(0)
      await expect(
        page.getByRole('button', { name: 'Send message', exact: true }),
      ).toHaveCount(0)
      await expect(page.locator('.internal')).toHaveCount(0)
      const token = await (await context.request.get('/api/auth/csrf')).json()
      const response = await context.request.post(`/api/cases/${caseId}/status`, {
        headers: { 'X-CSRFToken': token.csrf_token },
        data: { version: 1, status: 'Closed' },
      })
      expect(response.status()).toBe(403)
    })
    await test.step('Narrow viewport and runtime error check', async () => {
      await page.setViewportSize({ width: 390, height: 844 })
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= window.innerWidth + 1,
        ),
      ).toBe(true)
      expect(runtimeErrors).toEqual([])
    })
  } catch (error) {
    await testInfo.attach('failure-details', {
      body: JSON.stringify(
        {
          error: error.message,
          url: page.url(),
          runtimeErrors,
          browserLogs,
          text: await page
            .locator('body')
            .innerText()
            .catch(() => 'Page unavailable'),
          serverLog: supportServer.log(),
        },
        null,
        2,
      ),
      contentType: 'application/json',
    })
    throw error
  }
})
