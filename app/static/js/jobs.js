/* 岗位结果卡片 + 收藏夹控制器 */

class JobResultsController {
  constructor() {
    this.favorites = [];
    this._favOverlay = null;
    this._loadFavorites();
  }

  async _loadFavorites() {
    try {
      this.favorites = await API.listFavorites();
    } catch (e) {
      this.favorites = [];
    }
  }

  _isFavorited(jobId) {
    return this.favorites.find(f => f.job_id === jobId);
  }

  _getRating(jobId) {
    const f = this._isFavorited(jobId);
    return f ? f.rating : 0;
  }

  _renderHearts(rating) {
    return '❤️'.repeat(rating) + '🤍'.repeat(5 - rating);
  }

  /** Create a single job card element for inline display */
  createCard(job) {
    const card = document.createElement('div');
    card.className = 'job-card';

    const fav = this._isFavorited(job.id);
    const rating = fav ? fav.rating : 0;

    const tags = (job.welfare_tags || []).slice(0, 5).map(t =>
      `<span class="job-tag">${this._escape(t)}</span>`
    ).join('');

    card.innerHTML = `
      <div class="job-card-header">
        <div class="job-title">${this._escape(job.title)}</div>
        <button class="job-fav-btn ${fav ? 'favorited' : ''}" data-job-id="${job.id}" title="${fav ? '点击评分' : '收藏岗位'}">
          ${fav ? '❤️' : '🤍'}
        </button>
      </div>
      <div class="job-company">${this._escape(job.company_name)}</div>
      <div class="job-salary">${job.salary_text || '薪资面议'}</div>
      <div class="job-meta">
        <span>📍 ${job.city}${job.district ? '·' + job.district : ''}</span>
        <span>🎓 ${job.education || '学历不限'}</span>
        <span>💼 ${job.experience_text || '经验不限'}</span>
      </div>
      ${tags ? `<div class="job-tags">${tags}</div>` : ''}
      ${fav ? `<div class="job-rating-display">心仪度：${this._renderHearts(rating)}</div>` : ''}
      <div class="job-platform">📋 ${job.platform === 'zhaopin' ? '智联招聘' : '其他平台'}</div>
      <span class="job-link">查看详情 →</span>
    `;

    card.querySelector('.job-fav-btn').addEventListener('click', (e) => {
      e.stopPropagation();
      this._toggleFavorite(card, job);
    });

    card.addEventListener('click', (e) => {
      if (e.target.closest('.job-fav-btn')) return;
      if (e.target.closest('a')) return;
      this._showDetail(job.id);
    });

    return card;
  }

  async _toggleFavorite(card, job) {
    const existing = this._isFavorited(job.id);

    if (existing) {
      this._showRatingPicker(job, existing.rating, async (newRating) => {
        if (newRating === 0) {
          await API.removeFavorite(job.id);
          this.favorites = this.favorites.filter(f => f.job_id !== job.id);
        } else {
          const updated = await API.updateFavorite(job.id, newRating);
          const idx = this.favorites.findIndex(f => f.job_id === job.id);
          if (idx >= 0) this.favorites[idx] = updated;
        }
        const newCard = this.createCard(job);
        card.parentNode.replaceChild(newCard, card);
      });
    } else {
      const added = await API.addFavorite(job.id, 3);
      this.favorites.push(added);
      const newCard = this.createCard(job);
      card.parentNode.replaceChild(newCard, card);
    }
  }

  /** Heart rating picker modal */
  _showRatingPicker(job, currentRating, onSave) {
    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay';
    let selectedRating = currentRating;

    const renderPicker = () => {
      overlay.innerHTML = `
        <div class="modal rating-modal">
          <h2>💕 心仪度评分</h2>
          <p style="color:var(--text-secondary);margin-bottom:16px;">${this._escape(job.title)} · ${this._escape(job.company_name)}</p>
          <div class="heart-picker">
            ${[1,2,3,4,5].map(i => `
              <span class="heart-option${i <= selectedRating ? ' active' : ''}" data-rating="${i}">
                ${i <= selectedRating ? '❤️' : '🤍'}
              </span>
            `).join('')}
          </div>
          <div class="rating-label">
            ${selectedRating === 0 ? '取消收藏' :
              selectedRating === 1 ? '一般般' :
              selectedRating === 2 ? '还不错' :
              selectedRating === 3 ? '挺喜欢的' :
              selectedRating === 4 ? '很心动' :
              selectedRating === 5 ? '超级想面！' : ''}
          </div>
          <div class="rating-actions">
            ${selectedRating > 0 ? `<button class="btn-remove-fav" style="padding:8px 16px;background:transparent;color:var(--text-light);border:1px solid var(--border);border-radius:8px;cursor:pointer;font-size:13px;">取消收藏</button>` : ''}
            <button class="btn-save-rating" style="padding:8px 24px;background:var(--primary);color:white;border:none;border-radius:8px;cursor:pointer;font-size:13px;font-weight:600;">确定</button>
          </div>
        </div>
      `;

      overlay.querySelectorAll('.heart-option').forEach(el => {
        el.addEventListener('click', () => {
          selectedRating = selectedRating === parseInt(el.dataset.rating) ? 0 : parseInt(el.dataset.rating);
          renderPicker();
        });
      });

      overlay.querySelector('.btn-save-rating')?.addEventListener('click', () => {
        overlay.remove();
        onSave(selectedRating);
      });

      overlay.querySelector('.btn-remove-fav')?.addEventListener('click', () => {
        overlay.remove();
        onSave(0);
      });
    };

    renderPicker();
    overlay.addEventListener('click', (e) => {
      if (e.target === overlay) { overlay.remove(); onSave(currentRating); }
    });
    document.body.appendChild(overlay);
  }

  /** Show detail modal, optionally with a callback when closed */
  async _showDetail(jobId, onClose) {
    try {
      const job = await API.getJobDetail(jobId);
      this._renderModal(job, onClose);
    } catch (e) {
      console.error('获取详情失败:', e);
    }
  }

  _renderModal(job, onClose) {
    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay';
    overlay.innerHTML = `
      <div class="modal">
        <h2>${this._escape(job.title)}</h2>
        <p style="color:var(--text-secondary);margin-bottom:16px;">${this._escape(job.company_name)}</p>
        <div class="detail-row">
          <span class="detail-label">薪资</span>
          <span class="detail-value" style="color:var(--primary-dark);font-weight:700;">${job.salary_text || '面议'}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">地点</span>
          <span class="detail-value">${job.city} ${job.district || ''} ${job.address || ''}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">经验</span>
          <span class="detail-value">${job.experience_text || '不限'}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">学历</span>
          <span class="detail-value">${job.education || '不限'}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">公司规模</span>
          <span class="detail-value">${job.company_size || '未知'}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">公司行业</span>
          <span class="detail-value">${job.company_industry || '未知'}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">平台</span>
          <span class="detail-value">${job.platform === 'zhaopin' ? '智联招聘' : job.platform}</span>
        </div>
        ${job.welfare_tags && job.welfare_tags.length ? `
        <div class="detail-row">
          <span class="detail-label">福利</span>
          <span class="detail-value">${job.welfare_tags.join(' · ')}</span>
        </div>` : ''}
        ${job.description ? `
        <div class="detail-desc">${this._escape(job.description)}</div>` : ''}
        <div style="margin-top:16px;display:flex;gap:8px;">
          <a href="${this._escape(job.job_url)}" target="_blank" style="padding:6px 14px;background:var(--primary);color:white;border-radius:6px;text-decoration:none;font-size:12px;">在平台打开</a>
          <button id="btn-close-modal">关闭</button>
        </div>
      </div>
    `;

    const closeModal = () => {
      overlay.remove();
      if (onClose) onClose();
    };

    overlay.addEventListener('click', (e) => {
      if (e.target === overlay) closeModal();
    });
    overlay.querySelector('#btn-close-modal').addEventListener('click', closeModal);
    document.body.appendChild(overlay);
  }

  /** Render the full favorites panel */
  renderFavoritesPanel() {
    // If already open, just refresh content
    if (this._favOverlay && this._favOverlay.parentNode) {
      this._refreshFavPanelContent();
      this._favOverlay.style.display = 'flex';
      return;
    }

    this._favOverlay = document.createElement('div');
    this._favOverlay.className = 'modal-overlay';
    this._renderFavContent();

    this._favOverlay.addEventListener('click', (e) => {
      if (e.target === this._favOverlay) {
        this._favOverlay.remove();
        this._favOverlay = null;
      }
    });
    document.body.appendChild(this._favOverlay);
  }

  /** Refresh favorites panel content (after rating/remove) */
  async _refreshFavPanelContent() {
    await this._loadFavorites();
    const list = this._favOverlay.querySelector('.fav-list');
    const count = this._favOverlay.querySelector('.fav-count');
    if (count) count.textContent = `${this.favorites.length} 个岗位`;

    if (!list) {
      // If the panel was showing empty state, re-render fully
      this._renderFavContent();
      return;
    }

    if (this.favorites.length === 0) {
      // Replace the whole content with empty state
      const container = this._favOverlay.querySelector('.favorites-modal');
      const body = container?.querySelector('.fav-list, .fav-empty');
      if (body) {
        body.outerHTML = `<div class="fav-empty"><p style="text-align:center;color:var(--text-light);padding:40px 0;">还没有收藏岗位哦～<br>在岗位卡片上点击 🤍 就可以收藏啦 💕</p></div>`;
      }
      return;
    }

    list.innerHTML = this._buildFavItemsHTML();
    this._attachFavItemEvents(list);
  }

  _buildFavItemsHTML() {
    const sorted = [...this.favorites].sort((a, b) => b.rating - a.rating || a.job_title.localeCompare(b.job_title));
    return sorted.map(f => `
      <div class="fav-item" data-job-id="${f.job_id}">
        <div class="fav-item-body">
          <div class="fav-item-title">${this._escape(f.job_title)}</div>
          <div class="fav-item-company">${this._escape(f.company_name)}</div>
          <div class="fav-item-meta">
            <span>📍 ${f.city}${f.district ? '·' + f.district : ''}</span>
            <span>💰 ${f.salary_text || '面议'}</span>
          </div>
          <div class="fav-item-notes" data-job-id="${f.job_id}">
            <span class="fav-notes-text ${f.notes ? '' : 'empty'}">${f.notes || '添加备注'}</span>
            <button class="fav-notes-edit-btn" title="编辑备注">✏️</button>
          </div>
        </div>
        <div class="fav-item-actions">
          <div class="fav-item-rating" data-job-id="${f.job_id}">
            ${this._renderHearts(f.rating)}
          </div>
          <div class="fav-item-priority">
            ${f.rating >= 4 ? '🌟 优先面试' : f.rating >= 2 ? '📋 可以考虑' : '💤 再看看'}
          </div>
          <button class="fav-remove-btn" data-job-id="${f.job_id}" title="移除收藏">🗑️</button>
        </div>
      </div>
    `).join('');
  }

  _attachFavItemEvents(list) {
    // Click on item body → show detail, return to favorites on close
    list.querySelectorAll('.fav-item-body').forEach(el => {
      el.addEventListener('click', () => {
        const jobId = parseInt(el.closest('.fav-item').dataset.jobId);
        // Hide favorites, show detail with callback to re-show
        this._favOverlay.style.display = 'none';
        this._showDetail(jobId, () => {
          // Re-open and refresh favorites
          if (this._favOverlay) {
            this._refreshFavPanelContent();
            this._favOverlay.style.display = 'flex';
          }
        });
      });
    });

    // Click on hearts → rating picker
    list.querySelectorAll('.fav-item-rating').forEach(el => {
      el.addEventListener('click', (e) => {
        e.stopPropagation();
        const jobId = parseInt(el.dataset.jobId);
        const fav = this.favorites.find(f => f.job_id === jobId);
        if (!fav) return;

        const job = { id: jobId, title: fav.job_title, company_name: fav.company_name };
        this._showRatingPicker(job, fav.rating, async (newRating) => {
          if (newRating === 0) {
            await API.removeFavorite(jobId);
          } else {
            const updated = await API.updateFavorite(jobId, newRating);
            const idx = this.favorites.findIndex(f => f.job_id === jobId);
            if (idx >= 0) this.favorites[idx] = updated;
          }
          await this._refreshFavPanelContent();
        });
      });
    });

    // Remove button
    list.querySelectorAll('.fav-remove-btn').forEach(el => {
      el.addEventListener('click', (e) => {
        e.stopPropagation();
        const jobId = parseInt(el.dataset.jobId);
        API.removeFavorite(jobId).then(() => {
          this.favorites = this.favorites.filter(f => f.job_id !== jobId);
          this._refreshFavPanelContent();
        });
      });
    });

    // Notes — edit button
    list.querySelectorAll('.fav-notes-edit-btn').forEach(el => {
      el.addEventListener('click', (e) => {
        e.stopPropagation();
        const notesDiv = el.closest('.fav-item-notes');
        const jobId = parseInt(notesDiv.dataset.jobId);
        const fav = this.favorites.find(f => f.job_id === jobId);
        if (!fav) return;

        // Show editor
        notesDiv.innerHTML = `
          <textarea class="fav-notes-input" rows="2" placeholder="简单备注一下..." style="resize:none;">${this._escape(fav.notes)}</textarea>
          <div class="fav-notes-actions">
            <button class="fav-notes-save" title="保存">💾</button>
            <button class="fav-notes-cancel" title="取消">❌</button>
          </div>
        `;
        notesDiv.querySelector('.fav-notes-input').focus();
        notesDiv.querySelector('.fav-notes-input').selectionStart = notesDiv.querySelector('.fav-notes-input').value.length;

        notesDiv.querySelector('.fav-notes-save').addEventListener('click', async (e2) => {
          e2.stopPropagation();
          const text = notesDiv.querySelector('.fav-notes-input').value.trim();
          const updated = await API.updateFavorite(jobId, fav.rating, text);
          const idx = this.favorites.findIndex(f => f.job_id === jobId);
          if (idx >= 0) this.favorites[idx] = updated;
          this._refreshFavPanelContent();
        });

        notesDiv.querySelector('.fav-notes-cancel').addEventListener('click', (e2) => {
          e2.stopPropagation();
          this._refreshFavPanelContent();
        });
      });
    });

    // Notes text click — also triggers edit
    list.querySelectorAll('.fav-notes-text').forEach(el => {
      el.addEventListener('click', (e) => {
        e.stopPropagation();
        const editBtn = el.closest('.fav-item-notes')?.querySelector('.fav-notes-edit-btn');
        if (editBtn) editBtn.click();
      });
    });
  }

  _renderFavContent() {
    if (!this._favOverlay) return;
    const sorted = [...this.favorites].sort((a, b) => b.rating - a.rating || a.job_title.localeCompare(b.job_title));

    this._favOverlay.innerHTML = `
      <div class="modal favorites-modal">
        <div class="fav-modal-header">
          <h2>⭐ 我的收藏夹</h2>
          <span class="fav-count">${this.favorites.length} 个岗位</span>
        </div>
        ${this.favorites.length === 0 ? `
          <div class="fav-empty">
            <p style="text-align:center;color:var(--text-light);padding:40px 0;">还没有收藏岗位哦～<br>在岗位卡片上点击 🤍 就可以收藏啦 💕</p>
          </div>
        ` : `
          <div class="fav-list">
            ${this._buildFavItemsHTML()}
          </div>
        `}
        <div style="margin-top:16px;display:flex;gap:8px;justify-content:center;">
          <button id="btn-close-fav" style="padding:8px 28px;background:var(--bg);border:1px solid var(--border);border-radius:8px;cursor:pointer;font-size:13px;">关闭</button>
        </div>
      </div>
    `;

    const list = this._favOverlay.querySelector('.fav-list');
    if (list) this._attachFavItemEvents(list);

    this._favOverlay.querySelector('#btn-close-fav').addEventListener('click', () => {
      this._favOverlay.remove();
      this._favOverlay = null;
    });
  }

  _escape(text) {
    if (!text) return '';
    const d = document.createElement('div');
    d.textContent = text;
    return d.innerHTML;
  }
}
