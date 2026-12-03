function authHeaders() {
  const key = localStorage.getItem('agentcrash_api_key')
  return key ? { 'X-API-Key': key } : {}
}

async function request(path, options = {}) {
  const response = await fetch(`/api${path}`, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...authHeaders(), ...(options.headers || {}) },
  })

  if (response.status === 401 && !sessionStorage.getItem('agentcrash_key_prompted')) {
    sessionStorage.setItem('agentcrash_key_prompted', '1')
    const key = window.prompt('This AgentCrash server needs an API key. Enter it:')
    if (key) {
      localStorage.setItem('agentcrash_api_key', key)
      window.location.reload()
    }
  }

  if (!response.ok) {
    let detail = `Request failed (${response.status})`
    try {
      const body = await response.json()
      detail = body.detail || detail
    } catch { /* keep default */ }
    throw new Error(detail)
  }
  return response.json()
}

export const api = {
  get: (path) => request(path),
  post: (path, body) => request(path, { method: 'POST', body: JSON.stringify(body || {}) }),
  delete: (path) => request(path, { method: 'DELETE' }),
}
