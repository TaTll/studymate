// StudyMate AI - Frontend Application
// Client-side router, API client, theme manager

const API = {
  async get(url) {
    const r = await fetch(url);
    if (!r.ok) throw new Error(await r.text());
    return r.json();
  },
  async post(url, data) {
    const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
    if (!r.ok) throw new Error((await r.json()).error || r.statusText);
    return r.json();
  },
  async del(url) {
    const r = await fetch(url, { method: 'DELETE' });
    if (!r.ok) throw new Error(r.statusText);
    return r.json();
  },
  async upload(file) {
    const fd = new FormData();
    fd.append('file', file);
    const r = await fetch('/api/documents/upload', { method: 'POST', body: fd });
    if (!r.ok) throw new Error((await r.json()).error || r.statusText);
    return r.json();
  }
};

// ---------------------------------------------------------------------------
// Theme
// ---------------------------------------------------------------------------
function initTheme() {
  const saved = localStorage.getItem('sm-theme') || 'light';
  document.documentElement.setAttribute('data-theme', saved);
  updateThemeIcon(saved);
  document.getElementById('theme-toggle').addEventListener('click', toggleTheme);
}

function toggleTheme() {
  const cur = document.documentElement.getAttribute('data-theme');
  const next = cur === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', next);
  localStorage.setItem('sm-theme', next);
  updateThemeIcon(next);
}

function updateThemeIcon(theme) {
  document.getElementById('sun-icon').style.display = theme === 'dark' ? 'inline' : 'none';
  document.getElementById('moon-icon').style.display = theme === 'dark' ? 'none' : 'inline';
}

// ---------------------------------------------------------------------------
// Toast
// ---------------------------------------------------------------------------
function toast(msg, type) {
  if (type === void 0) type = 'success';
  const container = document.querySelector('.toast-container') || (function () { const c = document.createElement('div'); c.className = 'toast-container'; document.body.appendChild(c); return c; })();
  const el = document.createElement('div');
  el.className = 'toast ' + type;
  el.textContent = msg;
  container.appendChild(el);
  setTimeout(function () { el.remove(); }, 3500);
}

// ---------------------------------------------------------------------------
// Router
// ---------------------------------------------------------------------------
var currentPage = '';

function navigate(page) {
  if (page === currentPage) return;
  document.querySelectorAll('[id^="page-"]').forEach(function (el) { el.style.display = 'none'; });
  var target = document.getElementById('page-' + page);
  if (target) target.style.display = '';
  document.querySelectorAll('.nav-item').forEach(function (el) { el.classList.remove('active'); });
  var navEl = document.querySelector('[data-page="' + page + '"]');
  if (navEl) navEl.classList.add('active');
  currentPage = page;
  if (target && target.children.length === 0) {
    if (page === 'home') renderHome();
    else if (page === 'library') renderLibrary();
    else if (page === 'agent') renderAgent();
    else if (page === 'qa') renderQA();
    else if (page === 'settings') renderSettings();
  }
}

// ---------------------------------------------------------------------------
// Home Page
// ---------------------------------------------------------------------------
function renderHome() {
  var page = document.getElementById('page-home');
  page.innerHTML = '<div class="page-header"><h1>StudyMate AI</h1><p>个人学习工作台 · 资料上传 · AI 问答 · 学习 Agent</p></div>'
    + '<div class="section"><div class="stat-grid" id="home-stats"></div></div>'
    + '<div class="section"><h2>快捷操作</h2><div class="action-grid" id="home-actions"></div></div>'
    + '<div class="section"><h2>最近文档</h2><div id="home-docs"></div></div>'
    + '<div class="section"><h2>最近问答</h2><div id="home-qa"></div></div>';

  API.get('/api/stats').then(function (s) {
    document.getElementById('home-stats').innerHTML =
      '<div class="stat-card"><div class="num">' + (s.documents || 0) + '</div><div class="label">已上传资料</div></div>' +
      '<div class="stat-card"><div class="num">' + (s.chunk_count || 0) + '</div><div class="label">资料片段</div></div>' +
      '<div class="stat-card"><div class="num">' + (s.qa_count || 0) + '</div><div class="label">问答记录</div></div>' +
      '<div class="stat-card"><div class="num">' + (s.agent_count || 0) + '</div><div class="label">学习 Agent</div></div>';
  }).catch(function () {});

  document.getElementById('home-actions').innerHTML =
    '<div class="action-card" onclick="navigate(\'agent\')"><div class="ac-title">学习 Agent</div><div class="ac-desc">按资料类型生成学习路径</div></div>' +
    '<div class="action-card" onclick="navigate(\'library\')"><div class="ac-title">上传资料</div><div class="ac-desc">导入 PDF / TXT / Markdown</div></div>' +
    '<div class="action-card" onclick="navigate(\'qa\')"><div class="ac-title">自由问答</div><div class="ac-desc">围绕资料继续追问</div></div>';

  API.get('/api/documents').then(function (docs) {
    var slice = docs.slice(0, 3);
    var html = slice.length ? slice.map(function (d) {
      return '<div class="card" style="margin-bottom:0.5rem"><strong>' + esc(d.file_name) + '</strong> <span style="color:var(--text-secondary)">' + d.process_status + '</span></div>';
    }).join('') : '<div class="empty-state"><h3>暂无资料</h3><p>去资料库上传第一份文件。</p></div>';
    document.getElementById('home-docs').innerHTML = html;
  }).catch(function () {});

  API.get('/api/qa/recent?limit=3').then(function (qa) {
    var html = qa.length ? qa.map(function (r) {
      return '<div class="card" style="margin-bottom:0.5rem">' + esc(r.question) + '</div>';
    }).join('') : '<div class="empty-state"><h3>暂无问答</h3><p>去 AI 问答提出问题。</p></div>';
    document.getElementById('home-qa').innerHTML = html;
  }).catch(function () {});
}

// ---------------------------------------------------------------------------
// Library Page
// ---------------------------------------------------------------------------
function renderLibrary() {
  var page = document.getElementById('page-library');
  page.innerHTML = '<div class="page-header"><h1>资料库</h1><p>管理学习资料，从已解析文档开始学习。</p></div>'
    + '<div class="section"><div class="upload-zone" id="upload-zone">'
    + '<svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>'
    + '<p>点击或拖拽上传 PDF / TXT / Markdown</p></div>'
    + '<input type="file" id="file-input" accept=".pdf,.txt,.md,.markdown" style="display:none">'
    + '<p id="upload-status" style="margin-top:0.5rem;font-size:0.85rem"></p></div>'
    + '<div class="section"><div class="flex-between"><h2>最近文件</h2><select id="lib-filter" style="width:auto"><option value="全部">全部</option><option value="已完成">已完成</option><option value="处理中">处理中</option><option value="失败">失败</option></select></div>'
    + '<div class="table-wrap"><table><thead><tr><th>文档名</th><th>类型</th><th>状态</th><th>片段</th><th>上传时间</th><th>操作</th></tr></thead><tbody id="lib-body"></tbody></table></div></div>';

  document.getElementById('upload-zone').addEventListener('click', function () { document.getElementById('file-input').click(); });
  document.getElementById('file-input').addEventListener('change', function (e) {
    var file = e.target.files[0];
    if (!file) return;
    var statusEl = document.getElementById('upload-status');
    statusEl.textContent = '正在处理 ' + file.name + ' ...';
    API.upload(file).then(function (r) {
      statusEl.textContent = '处理完成！已按 "' + r.learning_mode + '" 检索粒度切分资料。';
      renderLibraryTable();
    }).catch(function (err) {
      statusEl.textContent = '处理失败：' + err.message;
      renderLibraryTable();
    });
  });

  document.getElementById('lib-filter').addEventListener('change', renderLibraryTable);
  renderLibraryTable();
}

function renderLibraryTable() {
  var filter = document.getElementById('lib-filter').value;
  API.get('/api/documents').then(function (docs) {
    var filtered = filter === '全部' ? docs : docs.filter(function (d) { return d.process_status === filter; });
    var rows = filtered.map(function (d) {
      var dotClass = d.process_status === '已完成' ? 'ok' : d.process_status === '处理中' ? 'proc' : 'err';
      return '<tr>'
        + '<td>' + esc(d.file_name) + '</td>'
        + '<td>' + esc(d.file_type) + '</td>'
        + '<td><span class="status-dot ' + dotClass + '"></span>' + esc(d.process_status) + '</td>'
        + '<td>' + (d.chunk_count || 0) + '</td>'
        + '<td>' + esc(d.upload_time || '') + '</td>'
        + '<td><button class="btn" onclick="deleteDoc(' + d.id + ')" style="font-size:0.8rem">删除</button></td>'
        + '</tr>';
    });
    document.getElementById('lib-body').innerHTML = rows.join('') || '<tr><td colspan="6" class="empty-state">暂无文件</td></tr>';
  }).catch(function (err) { toast(err.message, 'error'); });
}

function deleteDoc(id) {
  if (!confirm('确认删除该文档？')) return;
  API.del('/api/documents/' + id).then(function () {
    toast('已删除');
    renderLibraryTable();
  }).catch(function (err) { toast(err.message, 'error'); });
}

// ---------------------------------------------------------------------------
// Agent Page
// ---------------------------------------------------------------------------
function renderAgent() {
  var page = document.getElementById('page-agent');
  page.innerHTML = '<div class="page-header"><h1>学习 Agent</h1><p>按资料类型生成学习路径：快速理解 / 考试复习 / 论文精读</p></div>'
    + '<div class="section"><div class="flex-row"><select id="agent-doc" style="min-width:220px"><option value="">-- 选择文档 --</option></select>'
    + '<select id="agent-goal" style="min-width:140px"><option value="快速理解">快速理解</option><option value="考试复习">考试复习</option><option value="论文精读">论文精读</option></select>'
    + '<button class="btn btn-primary" onclick="buildAgent()">开始分析</button></div></div>'
    + '<div id="agent-result"></div>';

  API.get('/api/documents').then(function (docs) {
    var sel = document.getElementById('agent-doc');
    docs.forEach(function (d) {
      var opt = document.createElement('option');
      opt.value = d.id;
      opt.textContent = d.file_name;
      sel.appendChild(opt);
    });
  }).catch(function () {});
}

function buildAgent() {
  var docId = document.getElementById('agent-doc').value;
  var goal = document.getElementById('agent-goal').value;
  if (!docId) { toast('请先选择一份文档', 'warn'); return; }

  var resultEl = document.getElementById('agent-result');
  resultEl.innerHTML = '<div class="card" style="text-align:center;padding:2rem">正在分析，请稍候...</div>';

  API.post('/api/agent/build', { document_id: parseInt(docId), goal: goal }).then(function (r) {
    var html = '';
    if (r.error) {
      html += '<div class="card" style="text-align:center;padding:1rem;margin-bottom:1rem;color:var(--error)">' + esc(r.error) + '</div>';
    }
    if (r.text) {
      html += '<div class="section"><h2>分析结果</h2><div class="report-box">' + renderMarkdown(r.text) + '</div></div>';
    }
    resultEl.innerHTML = html;
  }).catch(function (err) {
  }).catch(function (err) {
    resultEl.innerHTML = '<div class="card" style="text-align:center;padding:2rem;color:var(--error)">分析失败：' + esc(err.message) + '</div>';
  });
}

// ---------------------------------------------------------------------------
// Q&A Page
// ---------------------------------------------------------------------------
var qaMessages = [];

function renderQA() {
  var page = document.getElementById('page-qa');
  page.innerHTML = '<div class="page-header"><h1>AI 问答</h1><p>基于资料向 AI 提问，回答带来源引用。</p></div>'
    + '<div class="section"><div class="chat-toolbar">'
    + '<select id="qa-doc" style="min-width:180px"><option value="">全部资料</option></select>'
    + '<select id="qa-mode" style="min-width:120px"><option value="快速模式">快速模式</option><option value="精准模式">精准模式</option></select>'
    + '<select id="qa-topk" style="min-width:80px"><option value="3">Top 3</option><option value="5" selected>Top 5</option><option value="8">Top 8</option></select>'
    + '</div><div id="qa-pills" class="flex-row" style="margin-bottom:0.75rem"></div>'
    + '<div id="qa-chat" class="chat-area"></div>'
    + '<div class="chat-input-row"><input id="qa-input" type="text" placeholder="输入问题..."><button class="btn btn-primary" id="qa-send">发送</button></div></div>';

  API.get('/api/documents').then(function (docs) {
    var sel = document.getElementById('qa-doc');
    docs.forEach(function (d) {
      var opt = document.createElement('option');
      opt.value = d.id;
      opt.textContent = d.file_name;
      sel.appendChild(opt);
    });
    loadRecommendedQuestions();
  }).catch(function () {});

  document.getElementById('qa-send').addEventListener('click', sendQuestion);
  document.getElementById('qa-input').addEventListener('keydown', function (e) { if (e.key === 'Enter') sendQuestion(); });
  document.getElementById('qa-doc').addEventListener('change', loadRecommendedQuestions);
}

function loadRecommendedQuestions() {
  var docId = document.getElementById('qa-doc').value;
  var url = '/api/questions/recommend';
  if (docId) url += '?document_id=' + docId;
  API.get(url).then(function (qs) {
    var pillsEl = document.getElementById('qa-pills');
    pillsEl.innerHTML = qs.map(function (q) { return '<span class="pill" onclick="askPill(\'' + escAttr(q) + '\')">' + esc(q) + '</span>'; }).join('');
  }).catch(function () {});
}

function askPill(q) {
  document.getElementById('qa-input').value = q;
  sendQuestion();
}

function sendQuestion() {
  var question = document.getElementById('qa-input').value.trim();
  if (!question) return;
  document.getElementById('qa-input').value = '';

  var docId = document.getElementById('qa-doc').value;
  var mode = document.getElementById('qa-mode').value;
  var topK = parseInt(document.getElementById('qa-topk').value);

  addChatMsg('user', question);

  var loadingId = addChatMsg('ai', '正在思考...', true);

  API.post('/api/query', { question: question, document_id: docId ? parseInt(docId) : null, top_k: topK, retrieval_mode: mode }).then(function (r) {
    try {
      removeChatMsg(loadingId);
      var answerText = '';
      if (r.answer) {
        answerText = renderMarkdown(r.answer);
        if (!answerText) answerText = '<p>' + esc(r.answer) + '</p>';
      } else if (r.error_message) {
        answerText = '<p style="color:var(--error)">' + esc(r.error_message) + '</p>';
      } else {
        answerText = '<p>无回答。</p>';
      }
      var citHtml = '';
      if (r.citations && r.citations.length) {
        var modeLabel = r.mode_text || '';
        var mainHits = r.citations.filter(function(c) { return !c.is_neighbor; }).length;
        var nbHits = r.citations.length - mainHits;
        var nbText = nbHits > 0 ? '（含 ' + nbHits + ' 条邻块扩展）' : '';
        citHtml = '<div style="margin-top:0.75rem;font-size:0.8rem;color:var(--text-secondary);border-top:1px solid var(--border);padding-top:0.5rem">'
          + '检索：' + esc(modeLabel) + ' | 命中 ' + mainHits + ' 条' + nbText + '</div>';
        citHtml += r.citations.map(function (c, i) {
          var parts = [];
          if (c.embedding_score != null) parts.push('语义: ' + Number(c.embedding_score).toFixed(3));
          if (c.keyword_score != null) parts.push('词频: ' + Number(c.keyword_score).toFixed(3));
          if (c.score != null && c.embedding_score == null) parts.push('相关度: ' + Number(c.score).toFixed(3));
          var scoreText = parts.length ? ' [' + parts.join(', ') + ']' : '';
          var nbLabel = c.is_neighbor ? ' [邻块]' : '';
          return '<div class="citation"' + (c.is_neighbor ? ' style="opacity:0.65;border-left:3px solid var(--primary)"' : '') + '><strong>来源 ' + (i + 1) + scoreText + nbLabel + '</strong> '
            + esc(String(c.content || '').substring(0, 200)) + ' <em style="color:var(--primary)">(' + esc(c.document_name || '') + ')</em></div>';
        }).join('');
      }
      addChatMsg('ai', answerText + (citHtml || ''));
    } catch (e) {
      removeChatMsg(loadingId);
      addChatMsg('ai', '<p style="color:var(--error)">渲染失败：' + esc(e.message) + '</p><p>' + esc(r.answer || '').substring(0, 500) + '</p>');
    }
  }).catch(function (err) {
    removeChatMsg(loadingId);
    addChatMsg('ai', '请求失败：' + err.message);
  });
}

function addChatMsg(role, text, loading) {
  var el = document.createElement('div');
  el.className = 'chat-msg ' + role + (loading ? ' loading' : '');
  el.innerHTML = text;
  var id = 'msg-' + Date.now();
  el.id = id;
  document.getElementById('qa-chat').appendChild(el);
  el.scrollIntoView({ behavior: 'smooth' });
  return id;
}

function removeChatMsg(id) {
  var el = document.getElementById(id);
  if (el) el.remove();
}

// ---------------------------------------------------------------------------
// Settings Page
// ---------------------------------------------------------------------------
function renderSettings() {
  var page = document.getElementById('page-settings');
  page.innerHTML = '<div class="page-header"><h1>设置</h1><p>配置模型连接、学习模式和检索方式。</p></div>'
    + '<div class="settings-grid">'
    + '<div class="card"><h3>A. 模型连接</h3><p style="font-size:0.8rem;color:var(--text-secondary);margin-bottom:0.75rem">AI 问答依赖这里的模型连接；未配置时会直接提示错误。</p>'
    + '<div class="form-group"><label>DeepSeek API Key</label><input type="password" id="set-apikey" placeholder="sk-..."></div>'
    + '<div class="form-group"><label>模型名称</label><input id="set-model" placeholder="deepseek-chat"></div>'
    + '<div class="form-group"><label>Base URL</label><input id="set-url" placeholder="https://api.deepseek.com"></div>'
    + '<button class="btn btn-primary" onclick="saveSettings()">保存模型设置</button></div>'
    + '<div class="card"><h3>B. 学习 &amp; 检索</h3>'
    + '<div class="form-group"><label>检索粒度</label><div class="radio-row">'
    + '<label><input type="radio" name="learning" value="重点检索"> 重点检索</label>'
    + '<label><input type="radio" name="learning" value="均衡检索" checked> 均衡检索</label>'
    + '<label><input type="radio" name="learning" value="长文上下文"> 长文上下文</label>'
    + '</div><p class="form-hint">只影响上传后切分片段的大小，不决定学习目标。</p></div>'
    + '<div class="form-group"><label>检索模式</label><select id="set-retrieval"><option value="快速模式">快速模式</option><option value="精准模式">精准模式</option></select></div>'
    + '<div class="form-group"><label>Top K</label><input type="number" id="set-topk" value="5" min="1" max="10" step="1" style="width:100px"></div>'
    + '<button class="btn btn-primary" onclick="saveSettings()">保存检索设置</button>'
    + '<hr style="margin:1.25rem 0;border-color:var(--border)">'
    + '<h3>C. 数据管理</h3><p style="font-size:0.8rem;color:var(--text-secondary);margin:0.5rem 0">重建本地检索索引，解决检索不到最新资料的问题。</p>'
    + '<button class="btn" onclick="rebuildIndex()">重建索引</button></div></div>';

  API.get('/api/settings').then(function (s) {
    document.getElementById('set-apikey').value = s.api_key || '';
    document.getElementById('set-model').value = s.model_name || '';
    document.getElementById('set-url').value = s.base_url || '';
    document.getElementById('set-retrieval').value = s.retrieval_mode || '快速模式';
    document.getElementById('set-topk').value = s.top_k || '5';
    var modeRadio = document.querySelector('input[name="learning"][value="' + (s.learning_mode || '均衡检索') + '"]');
    if (modeRadio) modeRadio.checked = true;
  }).catch(function () {});
}

function saveSettings() {
  var settings = [
    { key: 'api_key', value: document.getElementById('set-apikey').value },
    { key: 'model_name', value: document.getElementById('set-model').value },
    { key: 'base_url', value: document.getElementById('set-url').value },
    { key: 'retrieval_mode', value: document.getElementById('set-retrieval').value },
    { key: 'top_k', value: document.getElementById('set-topk').value },
    { key: 'learning_mode', value: document.querySelector('input[name="learning"]:checked').value },
  ];
  var promises = settings.filter(function (s) { return s.value !== undefined; }).map(function (s) {
    return API.post('/api/settings', s);
  });
  Promise.all(promises).then(function () { toast('设置已保存'); }).catch(function (err) { toast(err.message, 'error'); });
}

function rebuildIndex() {
  API.post('/api/index/rebuild').then(function () { toast('索引重建完成'); }).catch(function (err) { toast(err.message, 'error'); });
}

// ---------------------------------------------------------------------------
// Utility
// ---------------------------------------------------------------------------
function esc(s) {
  if (!s) return '';
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}
function escAttr(s) {
  return String(s).replace(/'/g, "\\'").replace(/"/g, '&quot;');
}

function renderMarkdown(text) {
  if (!text) return '';
  var lines = esc(text).split('\n');
  var result = [];
  var inList = false;
  var inNumList = false;
  var inPara = false;

  function closeLists() {
    if (inList) { result.push('</ul>'); inList = false; }
    if (inNumList) { result.push('</ol>'); inNumList = false; }
  }

  function closePara() {
    if (inPara) { result.push('</p>'); inPara = false; }
  }

  for (var i = 0; i < lines.length; i++) {
    var line = lines[i];
    if (!line.trim()) {
      closeLists();
      closePara();
      continue;
    }

    // Headings
    var heading = line.match(/^### (.+)$/);
    if (heading) { closeLists(); closePara(); result.push('<h4>' + fmtInline(heading[1]) + '</h4>'); continue; }
    heading = line.match(/^## (.+)$/);
    if (heading) { closeLists(); closePara(); result.push('<h3>' + fmtInline(heading[1]) + '</h3>'); continue; }
    heading = line.match(/^# (.+)$/);
    if (heading) { closeLists(); closePara(); result.push('<h2>' + fmtInline(heading[1]) + '</h2>'); continue; }

    // Numbered list
    var numItem = line.match(/^\d+\.\s+(.+)$/);
    if (numItem) {
      if (inList) { result.push('</ul>'); inList = false; }
      if (!inNumList) { result.push('<ol>'); inNumList = true; }
      result.push('<li>' + fmtInline(numItem[1]) + '</li>');
      continue;
    }

    // Bullet list
    var bullet = line.match(/^- (.+)$/);
    if (bullet) {
      if (inNumList) { result.push('</ol>'); inNumList = false; }
      if (!inList) { result.push('<ul>'); inList = true; }
      result.push('<li>' + fmtInline(bullet[1]) + '</li>');
      continue;
    }

    // Regular paragraph
    closeLists();
    if (!inPara) { result.push('<p>'); inPara = true; }
    result.push(fmtInline(line) + '<br>');
  }
  closeLists();
  closePara();
  return result.join('\n');
}

function fmtInline(text) {
  return text.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>').replace(/`([^`]+)`/g, '<code>$1</code>');
}

// ---------------------------------------------------------------------------
// Model Panel
// ---------------------------------------------------------------------------
var panelOpen = false;

function initPanel() {
  document.getElementById('panel-toggle').addEventListener('click', function () {
    panelOpen = !panelOpen;
    var panel = document.getElementById('model-panel');
    if (panelOpen) { panel.classList.add('open'); this.classList.add('hidden'); }
    else { panel.classList.remove('open'); this.classList.remove('hidden'); }
  });
  document.getElementById('panel-close').addEventListener('click', function () {
    panelOpen = false;
    document.getElementById('model-panel').classList.remove('open');
    document.getElementById('panel-toggle').classList.remove('hidden');
  });
  loadPanelConfig();
}

function loadPanelConfig() {
  API.get('/api/settings').then(function (s) {
    document.getElementById('mp-llm-key').value = s.api_key || '';
    document.getElementById('mp-llm-model').value = s.model_name || '';
    document.getElementById('mp-llm-url').value = s.base_url || '';
    document.getElementById('mp-emb-model').value = s.embedding_model || 'text-embedding-v3';
    document.getElementById('mp-emb-key').value = s.embedding_api_key || '';
    document.getElementById('mp-rerank-model').value = s.reranker_model || 'BAAI/bge-reranker-base';
  }).catch(function () {});
}

function saveModelConfig(type) {
  var settings = [];
  if (type === 'llm') {
    settings.push({ key: 'api_key', value: document.getElementById('mp-llm-key').value });
    settings.push({ key: 'model_name', value: document.getElementById('mp-llm-model').value });
    settings.push({ key: 'base_url', value: document.getElementById('mp-llm-url').value });
  } else if (type === 'emb') {
    settings.push({ key: 'embedding_model', value: document.getElementById('mp-emb-model').value });
    settings.push({ key: 'embedding_api_key', value: document.getElementById('mp-emb-key').value });
  } else if (type === 'rerank') {
    settings.push({ key: 'reranker_model', value: document.getElementById('mp-rerank-model').value });
  }
  Promise.all(settings.map(function (s) { return API.post('/api/settings', s); }))
    .then(function () { toast(type === 'llm' ? 'LLM 配置已保存' : type === 'emb' ? 'Embedding 配置已保存' : 'Reranker 配置已保存'); })
    .catch(function (err) { toast(err.message, 'error'); });
}

// ---------------------------------------------------------------------------
// Init
// ---------------------------------------------------------------------------
document.addEventListener('DOMContentLoaded', function () {
  initTheme();
  initPanel();
  document.querySelectorAll('.nav-item').forEach(function (el) {
    el.addEventListener('click', function () { navigate(this.dataset.page); });
  });
  navigate('home');
});
