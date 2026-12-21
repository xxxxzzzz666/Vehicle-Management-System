const tabStorageKey = 'vehicle-tab-id'

async function reserveTab() {
  const makeId = () => Array.from(window.crypto.getRandomValues(new Uint8Array(16)),
    byte => byte.toString(16).padStart(2, '0')).join('')
  const stored = sessionStorage.getItem(tabStorageKey)
  let id = /^[0-9a-f]{32}$/.test(stored || '') ? stored : makeId()

  if (navigator.locks) {
    // A duplicated tab can inherit sessionStorage. Reserve the ID for this document only.
    const reserve = candidate => new Promise((resolve, reject) => {
      navigator.locks.request('vehicle-tab-' + candidate, { ifAvailable: true }, lock => {
        resolve(Boolean(lock))
        if (lock) return new Promise(() => {})
      }).catch(reject)
    })
    while (!await reserve(id)) id = makeId()
  }
  sessionStorage.setItem(tabStorageKey, id)
  return id
}

const tabId = reserveTab()
export const pages = import.meta.env.MODE === 'pages'
async function simulate(path,data,method) {
  const { localRequest } = await import('./pages/store.js')
  return localRequest(path,data,method,await tabId)
}

export async function vehicleFetch(path, options = {}) {
  if (pages) return simulate(path,undefined,"GET")
  const headers = new Headers(options.headers)
  headers.set('X-Vehicle-Tab', await tabId)
  return fetch(path, { ...options, headers })
}

export async function request(path, data, method = data === undefined ? 'GET' : 'POST') {
  if (pages) return simulate(path,data,method)
  const options = { credentials: 'same-origin', cache: 'no-store' }
  if (method !== 'GET') {
    const token = await request('/api/auth/csrf/')
    options.method = method
    options.headers = { 'Content-Type': 'application/json', 'X-CSRFToken': token.csrf_token }
    if (data !== undefined) options.body = JSON.stringify(data)
  }

  const response = await vehicleFetch(path, options)
  if (response.status === 204) return null
  const body = await response.json().catch(() => null)
  if (!response.ok || !body) {
    const fields = Object.values(body?.errors ?? {}).flat().join('，')
    const error = new Error(fields || body?.message || '无法读取服务响应，请检查后端连接。')
    error.status = response.status
    throw error
  }
  return body.data
}
