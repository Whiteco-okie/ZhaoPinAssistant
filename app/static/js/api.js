/* API 封装模块 */

const API = {
  base: '/api/v1',

  /** Get the logged-in username from sessionStorage */
  _username() {
    return sessionStorage.getItem('zp_username') || '';
  },

  /** Build common headers */
  _headers(extra = {}) {
    return { 'Content-Type': 'application/json', 'X-Username': this._username(), ...extra };
  },

  async request(method, path, body) {
    const opts = { method, headers: this._headers() };
    if (body) opts.body = JSON.stringify(body);
    const res = await fetch(this.base + path, opts);
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || `HTTP ${res.status}`);
    }
    return res.json();
  },

  // ── Jobs ──
  async listJobs(params = {}) {
    const q = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => { if (v !== undefined && v !== null && v !== '') q.set(k, v); });
    return this.request('GET', `/jobs?${q}`);
  },

  async getJobDetail(id) {
    return this.request('GET', `/jobs/${id}`);
  },

  async getStats() {
    return this.request('GET', '/jobs/stats');
  },

  // ── Chat ──
  async createConversation() {
    return this.request('POST', '/chat/conversations');
  },

  async listConversations() {
    return this.request('GET', '/chat/conversations');
  },

  async getMessages(convId) {
    return this.request('GET', `/chat/conversations/${convId}/messages`);
  },

  async deleteConversation(convId) {
    return this.request('DELETE', `/chat/conversations/${convId}`);
  },

  sendMessage(convId, content) {
    const url = `${this.base}/chat/conversations/${convId}/messages`;
    const headers = this._headers();
    headers['Content-Type'] = 'application/json';
    const apiKey = localStorage.getItem('ANTHROPIC_API_KEY');
    if (apiKey) headers['X-Api-Key'] = apiKey;
    return fetch(url, {
      method: 'POST',
      headers,
      body: JSON.stringify({ content }),
    });
  },

  // ── Admin ──
  async startScrape(platform = 'zhaopin', keyword = '直播', maxPages = 3) {
    return this.request('POST', '/admin/scrape/start', { platform, keyword, max_pages: maxPages });
  },

  async getScrapeStatus() {
    return this.request('GET', '/admin/scrape/status');
  },

  // ── Favorites ──
  async listFavorites() {
    return this.request('GET', '/favorites');
  },

  async addFavorite(jobId, rating = 0, notes = '') {
    return this.request('POST', '/favorites', { job_id: jobId, rating, notes });
  },

  async updateFavorite(jobId, rating, notes = '') {
    return this.request('PUT', `/favorites/${jobId}`, { rating, notes });
  },

  async getFavoriteStatus(jobId) {
    return this.request('GET', `/favorites/${jobId}`);
  },

  async removeFavorite(jobId) {
    return this.request('DELETE', `/favorites/${jobId}`);
  },
};
