// Session cookies stay browser-managed; never store credentials or tokens in localStorage.
export async function api(path, { method = 'GET', body } = {}) {
  try {
    const headers = {}
    if (method !== 'GET') {
      const tokenResponse = await fetch('/api/auth/csrf', {
        credentials: 'same-origin',
      })
      const token = await tokenResponse.json()
      if (!tokenResponse.ok)
        throw new Error(token.error || 'Unable to obtain security token.')
      headers['X-CSRFToken'] = token.csrf_token
      headers['Content-Type'] = 'application/json'
    }
    const response = await fetch(path, {
      method,
      credentials: 'same-origin',
      headers,
      ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    })
    const data = await response.json()
    if (!response.ok) {
      const error = new Error(data.error || 'Request failed.')
      error.status = response.status
      throw error
    }
    return data
  } catch (error) {
    if (error instanceof TypeError || error instanceof SyntaxError) {
      throw new Error(
        'Unable to reach the support service. Check that the backend is running.',
        { cause: error },
      )
    }
    throw error
  }
}
