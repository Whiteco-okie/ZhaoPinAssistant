/* 应用主入口 — 登录 + 会话管理 */

const USERS = {
  master: { password: 'zsy@666', label: '宝宝', role: 'user' },
  admin: { password: 'admin@888', label: '管理员', role: 'admin' },
};

let sessionStartTime = Date.now();
let messageCount = 0;
let comfortShown = false;

function checkAuth() {
  const username = sessionStorage.getItem('zp_username');
  const authed = sessionStorage.getItem('zp_authed');
  if (authed === 'true' && username) {
    document.getElementById('login-overlay').style.display = 'none';
    document.getElementById('app').style.display = 'flex';
    return username;
  }
  return null;
}

function doLogin(username) {
  sessionStorage.setItem('zp_username', username);
  sessionStorage.setItem('zp_authed', 'true');
  sessionStartTime = Date.now();
  messageCount = 0;
  comfortShown = false;
  document.getElementById('login-overlay').style.display = 'none';
  document.getElementById('app').style.display = 'flex';
  window.app.chat.sessionUsername = USERS[username]?.label || username;
  window.app.chat.newConversation();
}

function doLogout() {
  sessionStorage.removeItem('zp_username');
  sessionStorage.removeItem('zp_authed');
  document.getElementById('app').style.display = 'none';
  document.getElementById('login-overlay').style.display = 'flex';
  document.getElementById('chat-messages').innerHTML = '';
  document.getElementById('chat-welcome').style.display = '';
  document.getElementById('chat-messages').style.display = 'none';
}

function maybeShowComfort() {
  if (comfortShown) return;
  const elapsed = (Date.now() - sessionStartTime) / 60000;
  // Show comfort after 15 messages OR 25 minutes
  if (messageCount >= 15 || elapsed >= 25) {
    comfortShown = true;
    document.getElementById('comfort-modal').style.display = 'flex';
  }
}

document.addEventListener('DOMContentLoaded', () => {
  window.app = {};
  window.app.jobs = new JobResultsController();
  window.app.chat = new ChatController(window.app);

  // ── Login ──
  if (checkAuth()) {
    const username = sessionStorage.getItem('zp_username');
    window.app.chat.sessionUsername = USERS[username]?.label || username;
    window.app.chat.newConversation();
  }

  document.getElementById('btn-login').addEventListener('click', () => {
    const username = document.getElementById('login-username').value.trim();
    const password = document.getElementById('login-password').value.trim();
    const errorEl = document.getElementById('login-error');

    if (!username || !password) {
      errorEl.textContent = '请输入用户名和密码呀～ 🌸';
      return;
    }

    const user = USERS[username];
    if (!user || user.password !== password) {
      errorEl.textContent = '用户名或密码不对哦，再试试？🥺';
      return;
    }

    errorEl.textContent = '';
    doLogin(username);
  });

  // Enter key for login
  document.getElementById('login-password').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') document.getElementById('btn-login').click();
  });
  document.getElementById('login-username').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') document.getElementById('login-password').focus();
  });

  // ── Logout ──
  document.getElementById('btn-logout').addEventListener('click', doLogout);

  // ── Settings ──
  document.getElementById('btn-settings').addEventListener('click', () => {
    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay';
    overlay.innerHTML = `
      <div class="modal">
        <h2>⚙️ 设置</h2>
        <div class="settings-row">
          <label>API Key</label>
          <input type="password" id="settings-api-key" placeholder="sk-..." value="${localStorage.getItem('ANTHROPIC_API_KEY') || ''}">
        </div>
        <p style="font-size:12px;color:var(--text-light);margin-top:8px;">💡 支持 Anthropic Claude / DeepSeek / 通义千问等 API</p>
        <div style="margin-top:16px;display:flex;gap:8px;">
          <button id="btn-save-settings" style="padding:8px 24px;background:var(--primary);color:white;border:none;border-radius:8px;cursor:pointer;font-family:var(--font);">保存</button>
          <button id="btn-close-settings" style="padding:8px 24px;background:var(--bg);border:1px solid var(--border);border-radius:8px;cursor:pointer;font-family:var(--font);">关闭</button>
          <span style="margin-left:12px;font-size:12px;color:var(--text-light);align-self:center;">存于浏览器本地</span>
        </div>
      </div>
    `;
    overlay.addEventListener('click', (e) => {
      if (e.target === overlay) overlay.remove();
    });
    overlay.querySelector('#btn-close-settings').addEventListener('click', () => overlay.remove());
    overlay.querySelector('#btn-save-settings').addEventListener('click', () => {
      const key = overlay.querySelector('#settings-api-key').value.trim();
      if (key) {
        localStorage.setItem('ANTHROPIC_API_KEY', key);
        alert('API Key 已保存到浏览器本地 💕');
      }
      overlay.remove();
    });
    document.body.appendChild(overlay);
  });

  // ── Favorites ──
  document.getElementById('btn-favorites').addEventListener('click', async () => {
    await window.app.jobs._loadFavorites();
    window.app.jobs.renderFavoritesPanel();
  });

  // ── Comfort modal ──
  document.getElementById('btn-comfort').addEventListener('click', () => {
    document.getElementById('comfort-modal').style.display = 'flex';
  });
  document.getElementById('btn-comfort-close').addEventListener('click', () => {
    document.getElementById('comfort-modal').style.display = 'none';
  });
  document.getElementById('btn-comfort-continue').addEventListener('click', () => {
    document.getElementById('comfort-modal').style.display = 'none';
  });

  // Auto-scrape on first load if DB is empty
  setTimeout(async () => {
    try {
      const stats = await API.getStats();
      if (stats.total_jobs === 0) {
        console.log('数据库为空，自动开始爬取...');
        API.startScrape('zhaopin', '直播', 3).catch(() => {});
      }
    } catch (e) {
      console.error('检查数据失败:', e);
    }
  }, 2000);
});
