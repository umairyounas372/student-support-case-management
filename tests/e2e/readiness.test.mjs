import assert from 'node:assert/strict'
import test from 'node:test'
import { checkApplication } from './readiness.mjs'

const html =
  '<div id="root"></div><script type="module" src="/assets/app.js"></script><link rel="stylesheet" href="/assets/app.css">'
function fixture(changes = {}) {
  const routes = {
    '/': [200, 'text/html', html],
    '/assets/app.js': [200, 'text/javascript', 'export {}'],
    '/assets/app.css': [200, 'text/css', 'body{}'],
    '/api/auth/me': [401, 'application/json', '{"error":"Sign in"}'],
    ...changes,
  }
  return async (value) => {
    const [status, mime, body] = routes[new URL(value).pathname] || [
      404,
      'text/plain',
      'missing',
    ]
    return new Response(body, { status, headers: { 'Content-Type': mime } })
  }
}
test('compiled login resources and unauthenticated bootstrap are available', async () => {
  assert.deepEqual(await checkApplication('http://localhost/', fixture()), {
    html: 200,
    scripts: 1,
    styles: 1,
    unauthenticatedIdentity: 401,
  })
})
test('missing entrypoint is diagnosed before a browser timeout', async () => {
  await assert.rejects(
    checkApplication(
      'http://localhost/',
      fixture({ '/assets/app.js': [404, 'text/plain', 'missing'] }),
    ),
    /script unavailable/,
  )
})
test('HTML fallback for JavaScript is rejected under nosniff', async () => {
  await assert.rejects(
    checkApplication(
      'http://localhost/',
      fixture({ '/assets/app.js': [200, 'text/html', html] }),
    ),
    /wrong MIME/,
  )
})
test('failed session API is diagnosed separately from page resources', async () => {
  await assert.rejects(
    checkApplication(
      'http://localhost/',
      fixture({ '/api/auth/me': [503, 'application/json', '{}'] }),
    ),
    /bootstrap failed/,
  )
})
test('external script origins are rejected', async () => {
  await assert.rejects(
    checkApplication(
      'http://localhost/',
      fixture({
        '/': [
          200,
          'text/html',
          '<div id="root"></div><script src="https://elsewhere.invalid/a.js"></script>',
        ],
      }),
    ),
    /not same-origin/,
  )
})
