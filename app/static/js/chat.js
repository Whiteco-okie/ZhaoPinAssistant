/* 聊天界面控制器 */

class ChatController {
  constructor(app) {
    this.app = app;
    this.currentConvId = null;
    this.conversations = [];
    this.isProcessing = false;
    this.reader = null;
    this.abortController = null;
    this.sessionUsername = '宝宝';
    this._setupUI();
    this._loadConversations();
    this._loadStats();
  }

  _setupUI() {
    this.input = document.getElementById('chat-input');
    this.sendBtn = document.getElementById('btn-send');
    this.messagesEl = document.getElementById('chat-messages');
    this.welcomeEl = document.getElementById('chat-welcome');

    this.input.addEventListener('input', () => this._updateSendBtn());
    this.input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        this.send();
      }
    });
    this.sendBtn.addEventListener('click', () => this.send());

    document.getElementById('btn-new-chat').addEventListener('click', () => this.newConversation());
  }

  _updateSendBtn() {
    this.sendBtn.disabled = !this.input.value.trim() || this.isProcessing;
  }

  async _loadConversations() {
    try {
      this.conversations = await API.listConversations();
      this._renderSidebar();
    } catch (e) {
      console.error('加载对话列表失败:', e);
    }
  }

  async _loadStats() {
    try {
      const stats = await API.getStats();
      document.getElementById('job-count-badge').textContent = `📦 ${stats.total_jobs} 个岗位`;
    } catch (e) {
      document.getElementById('job-count-badge').textContent = '📦 加载中...';
    }
  }

  _renderSidebar() {
    const list = document.getElementById('conversation-list');
    list.innerHTML = '';
    this.conversations.forEach(conv => {
      const div = document.createElement('div');
      div.className = `conv-item${conv.id === this.currentConvId ? ' active' : ''}`;
      div.innerHTML = `
        <span class="conv-title">${this._escapeHtml(conv.title)}</span>
        <button class="conv-delete" data-id="${conv.id}">✕</button>
      `;
      div.addEventListener('click', (e) => {
        if (e.target.closest('.conv-delete')) return;
        this.switchConversation(conv.id);
      });
      div.querySelector('.conv-delete').addEventListener('click', (e) => {
        e.stopPropagation();
        this._deleteConversation(conv.id);
      });
      list.appendChild(div);
    });
  }

  async newConversation() {
    try {
      const conv = await API.createConversation();
      this.conversations.unshift(conv);
      this._switchToConv(conv.id);
      this._renderSidebar();
      this.input.focus();
    } catch (e) {
      console.error('创建对话失败:', e);
    }
  }

  async switchConversation(convId) {
    if (convId === this.currentConvId) return;
    this._switchToConv(convId);
  }

  async _switchToConv(convId) {
    this.currentConvId = convId;
    this._renderSidebar();
    this.messagesEl.innerHTML = '';
    this.welcomeEl.style.display = 'none';
    this.messagesEl.style.display = '';

    try {
      const messages = await API.getMessages(convId);
      messages.forEach(msg => this._renderMessage(msg.role, msg.content, false));
      this._scrollToBottom();
    } catch (e) {
      console.error('加载消息失败:', e);
    }
  }

  async send() {
    const text = this.input.value.trim();
    if (!text || this.isProcessing || !this.currentConvId) {
      if (!this.currentConvId) {
        await this.newConversation();
        // Retry after a short delay for the conversation to be created
        setTimeout(() => {
          if (this.currentConvId) this.send();
        }, 300);
      }
      return;
    }

    this.isProcessing = true;
    this._updateSendBtn();
    this._renderMessage('user', text);
    this.input.value = '';
    this.input.style.height = 'auto';

    // Hide welcome
    this.welcomeEl.style.display = 'none';
    this.messagesEl.style.display = '';

    // Show typing indicator
    const typingEl = this._showTyping();

    try {
      const response = await API.sendMessage(this.currentConvId, text);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);

      // Read SSE stream
      this._removeTyping(typingEl);
      const { textContainer, cardsContainer } = this._createAssistantBubble();
      const assistantBubble = { textContainer, cardsContainer };

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';
      let fullContent = '';
      let pendingJobs = null;       // store job results until streaming ends

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6).trim();
            if (!data) continue;

            try {
              const parsed = JSON.parse(data);
              if (parsed.token) {
                fullContent += parsed.token;
                this._appendToBubble(assistantBubble, fullContent);
              } else if (parsed.job_results) {
                pendingJobs = parsed.job_results;
              } else if (parsed.done) {
                // Finished
              }
            } catch (e) {
              // Not JSON, append raw
              fullContent += data;
              this._appendToBubble(assistantBubble, fullContent);
            }
          }
        }
      }

      // Final text render, then append job cards (innerHTML won't wipe them)
      this._appendToBubble(assistantBubble, fullContent);
      if (pendingJobs) {
        this._renderJobCards(assistantBubble, pendingJobs);
      }
      this._scrollToBottom();

      // Refresh sidebar (conversation title may have updated)
      this._loadConversations();
      this._loadStats();

      // Comfort check
      if (typeof messageCount !== 'undefined') {
        messageCount++;
        maybeShowComfort();
      }

    } catch (e) {
      this._removeTyping(typingEl);
      this._renderMessage('assistant', `抱歉，出了点问题：${e.message}。请重试。`);
      console.error('发送消息失败:', e);
    }

    this.isProcessing = false;
    this._updateSendBtn();
  }

  _renderMessage(role, content, scroll = true) {
    const div = document.createElement('div');
    div.className = `message ${role}`;

    const bubble = document.createElement('div');
    bubble.className = 'bubble';
    bubble.innerHTML = this._formatContent(content);

    div.appendChild(bubble);
    this.messagesEl.appendChild(div);

    if (scroll) this._scrollToBottom();
    return div;
  }

  _createAssistantBubble() {
    const div = document.createElement('div');
    div.className = 'message assistant';

    const bubble = document.createElement('div');
    bubble.className = 'bubble';

    // Separate containers: text uses innerHTML, cards use DOM — no interference
    const textContainer = document.createElement('div');
    textContainer.className = 'bubble-text';
    const cardsContainer = document.createElement('div');
    cardsContainer.className = 'bubble-cards';

    bubble.appendChild(textContainer);
    bubble.appendChild(cardsContainer);
    div.appendChild(bubble);
    this.messagesEl.appendChild(div);
    this._scrollToBottom();
    return { bubble, textContainer, cardsContainer };
  }

  _appendToBubble(bubble, text) {
    bubble.textContainer.innerHTML = this._formatContent(text);
    this._scrollToBottom();
  }

  _renderJobCards(bubble, jobs) {
    const wrapper = document.createElement('div');
    wrapper.className = 'inline-job-results';
    jobs.forEach(job => {
      wrapper.appendChild(this.app.jobs.createCard(job));
    });
    // Clear previous cards if re-rendering
    bubble.cardsContainer.innerHTML = '';
    bubble.cardsContainer.appendChild(wrapper);
    this._scrollToBottom();
  }

  _formatContent(text) {
    if (!text) return '';
    // Escape HTML first
    const d = document.createElement('div');
    d.textContent = text;
    let html = d.innerHTML;

    // Bold: **text** → <strong>text</strong> (do this before line processing)
    html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');

    // Split into lines for block-level processing
    const lines = html.split('\n');
    const result = [];

    for (let i = 0; i < lines.length; i++) {
      let line = lines[i];
      const trimmed = line.trim();

      // Horizontal rule: --- or ***
      if (/^[-*]{3,}\s*$/.test(trimmed)) {
        result.push('<hr>');
        continue;
      }

      // Heading: ### text or ## text
      if (/^#{1,3}\s/.test(trimmed)) {
        result.push('<strong>' + trimmed.replace(/^#{1,3}\s*/, '') + '</strong>');
        continue;
      }

      // Table row: | cell | cell |
      if (trimmed.startsWith('|') && trimmed.endsWith('|')) {
        // Skip separator rows like |---|---|
        if (/^\|[\s\-:]+\|$/.test(trimmed)) continue;
        const cells = trimmed.split('|').filter(c => c.trim()).map(c => c.trim());
        if (cells.length === 2) {
          // Key-value table: key | value
          result.push('<span class="kv">' + cells[0] + '：' + cells[1] + '</span>');
        } else {
          // Multi-column: just strip pipes
          result.push(cells.join(' | '));
        }
        continue;
      }

      // Bullet list: - item or * item
      if (/^[-*]\s/.test(trimmed)) {
        result.push('&nbsp;&nbsp;•&nbsp;' + trimmed.replace(/^[-*]\s*/, ''));
        continue;
      }

      result.push(line);
    }

    // Join with line breaks
    return result.join('<br>');
  }

  _showTyping() {
    const div = document.createElement('div');
    div.className = 'message assistant typing';
    div.innerHTML = `
      <div class="bubble">
        <div class="typing-dots">
          <span></span><span></span><span></span>
        </div>
      </div>
    `;
    this.messagesEl.appendChild(div);
    this._scrollToBottom();
    return div;
  }

  _removeTyping(el) {
    if (el && el.parentNode) el.parentNode.removeChild(el);
  }

  _scrollToBottom() {
    requestAnimationFrame(() => {
      this.messagesEl.scrollTop = this.messagesEl.scrollHeight;
    });
  }

  async _deleteConversation(convId) {
    try {
      await API.deleteConversation(convId);
      this.conversations = this.conversations.filter(c => c.id !== convId);
      if (this.currentConvId === convId) {
        this.currentConvId = null;
        this.messagesEl.innerHTML = '';
        this.welcomeEl.style.display = '';
        this.messagesEl.style.display = 'none';
      }
      this._renderSidebar();
    } catch (e) {
      console.error('删除失败:', e);
    }
  }

  _escapeHtml(text) {
    const d = document.createElement('div');
    d.textContent = text;
    return d.innerHTML;
  }
}
