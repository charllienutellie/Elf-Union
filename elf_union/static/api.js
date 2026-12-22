/* Same-origin JSON client for the Workshop API. */
window.elfApi = Object.freeze({
  async request(path, {method = 'GET', body} = {}) {
    try {
      const response = await fetch(`/api/${path}`, {
        method,
        headers: body === undefined ? {} : {'Content-Type': 'application/json'},
        body: body === undefined ? undefined : JSON.stringify(body),
        cache: 'no-store'
      })
      let data
      try { data = await response.json() } catch { throw new Error('Pip could not read the Workshop response.') }
      if (!response.ok || data.ok === false) {
        throw new Error(data.message || 'Pip could not complete that. Please try again.')
      }
      return data
    } catch (error) {
      if (error instanceof TypeError) throw new Error('Pip can’t reach the Workshop right now. Please try again.')
      throw error
    }
  },
  get(path) { return this.request(path) },
  post(path, body = {}) { return this.request(path, {method: 'POST', body}) }
})
