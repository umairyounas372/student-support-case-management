// Check the exact resources required for the isolated login page before Chromium.
export async function checkApplication(base, fetcher = fetch) {
  const index = await fetcher(base)
  if (!index.ok || !index.headers.get('content-type')?.includes('text/html')) {
    throw new Error(`Application HTML unavailable: HTTP ${index.status}`)
  }
  const html = await index.text()
  if (!/<div\s+id=["']root["']/.test(html))
    throw new Error('Application HTML has no React root.')
  const scripts = [...html.matchAll(/<script\b[^>]*\bsrc=["']([^"']+)["']/g)].map(
    (match) => match[1],
  )
  const styles = [...html.matchAll(/<link\b[^>]*\bhref=["']([^"']+\.css)["']/g)].map(
    (match) => match[1],
  )
  if (!scripts.length) throw new Error('Compiled application has no script entrypoint.')
  for (const [name, type] of [
    ...scripts.map((value) => [value, 'script']),
    ...styles.map((value) => [value, 'style']),
  ]) {
    const url = new URL(name, base)
    if (url.origin !== new URL(base).origin)
      throw new Error('Application asset is not same-origin.')
    const response = await fetcher(url.href)
    const mime = response.headers.get('content-type') || ''
    if (
      !response.ok ||
      (type === 'script'
        ? !/(?:text|application)\/javascript/.test(mime)
        : !mime.includes('text/css'))
    ) {
      throw new Error(
        `Application ${type} unavailable or wrong MIME: ${url.pathname}, HTTP ${response.status}, ${mime}`,
      )
    }
  }
  const identity = await fetcher(new URL('/api/auth/me', base).href)
  if (
    identity.status !== 401 ||
    !identity.headers.get('content-type')?.includes('application/json')
  ) {
    throw new Error(`Unauthenticated session bootstrap failed: HTTP ${identity.status}`)
  }
  return {
    html: index.status,
    scripts: scripts.length,
    styles: styles.length,
    unauthenticatedIdentity: identity.status,
  }
}
