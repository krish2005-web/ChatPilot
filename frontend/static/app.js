const app = document.getElementById('app');
const toastRegion = document.getElementById('toast-region');

const API_BASE_URL = (window.CHATPILOT_API_BASE_URL || '').replace(/\/+$/, '');

const state = {
  accessToken: sessionStorage.getItem('chatpilot_access_token'),
  refreshToken: sessionStorage.getItem('chatpilot_refresh_token'),
  user: null,
  page: 'dashboard',
  documents: [],
  chats: [],
  activeChat: null,
  activeDocument: null,
  chatMessages: [],
  busy: false
};

const iconPaths = {
  sparkles: '<path d="m12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Z"/><path d="m19 14 .9 2.1L22 17l-2.1.9L19 20l-.9-2.1L16 17l2.1-.9L19 14Z"/>',
  grid: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
  file: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/><path d="M14 2v6h6M8 13h8M8 17h8"/>',
  message: '<path d="M21 11.5a8.4 8.4 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.4 8.4 0 0 1-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.4 8.4 0 0 1 3.8-.9h.5a8.5 8.5 0 0 1 8 8v.5Z"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>',
  upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m17 8-5-5-5 5M12 3v12"/>',
  arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>',
  chevron: '<path d="m9 18 6-6-6-6"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  logout: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="m16 17 5-5-5-5M21 12H9"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  trash: '<path d="M3 6h18M8 6V4h8v2m3 0-.8 14H5.8L5 6m4 4v6m6-6v6"/>',
  book: '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2Z"/>',
  menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
  close: '<path d="m18 6-12 12M6 6l12 12"/>',
  send: '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
  check: '<path d="m5 12 4 4L19 6"/>',
  external: '<path d="M14 3h7v7M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
  fileSearch: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/><path d="M14 2v6h6M8 13h3M8 17h2M16 15l3 3"/><circle cx="14.5" cy="13.5" r="2.5"/>',
  wand: '<path d="m15 4 5 5M4 20 17 7M14 3l1-2 1 2 2 1-2 1-1 2-1-2-2-1 2-1ZM4 10l1-2 1 2 2 1-2 1-1 2-1-2-2-1 2-1Z"/>',
  fileText: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/><path d="M14 2v6h6M8 13h8M8 17h8"/>',
  bell: '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4"/>',
  chevronDown: '<path d="m6 9 6 6 6-6"/>',
  zap: '<path d="m13 2-3 8h7l-6 12 1-9H5l8-11Z"/>',
  globe: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20"/>',
  filter: '<path d="M4 7h16M7 12h10m-7 5h4"/>',
  more: '<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>'
};

function icon(name, cls = '') {
  return `<svg class="icon ${cls}" viewBox="0 0 24 24" aria-hidden="true">${iconPaths[name] || iconPaths.sparkles}</svg>`;
}

function escapeHtml(value = '') {
  return String(value).replace(/[&<>"']/g, char => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[char]));
}

function toast(message, type = 'success') {
  const item = document.createElement('div');
  item.className = `toast ${type}`;
  item.textContent = message;
  toastRegion.appendChild(item);
  setTimeout(() => item.remove(), 3600);
}

async function rawRequest(path, options = {}, token = state.accessToken) {
  const headers = new Headers(options.headers || {});
  if (token) headers.set('Authorization', `Bearer ${token}`);
  if (options.body && !(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }
  return fetch(`${API_BASE_URL}${path}`, { ...options, headers });
}

async function refreshAccessToken() {
  if (!state.refreshToken) return false;
  try {
    const response = await rawRequest('/authentication/refresh', {
      method: 'POST',
      body: JSON.stringify({ refresh_token: state.refreshToken })
    }, null);
    if (!response.ok) return false;
    const tokens = await response.json();
    setTokens(tokens);
    return true;
  } catch {
    return false;
  }
}

function setTokens(tokens) {
  state.accessToken = tokens.access_token;
  state.refreshToken = tokens.refresh_token;
  sessionStorage.setItem('chatpilot_access_token', tokens.access_token);
  sessionStorage.setItem('chatpilot_refresh_token', tokens.refresh_token);
}

function clearTokens() {
  state.accessToken = null;
  state.refreshToken = null;
  sessionStorage.removeItem('chatpilot_access_token');
  sessionStorage.removeItem('chatpilot_refresh_token');
}

async function api(path, options = {}) {
  let response = await rawRequest(path, options);
  if (response.status === 401 && state.refreshToken && !options._retried) {
    const refreshed = await refreshAccessToken();
    if (refreshed) response = await rawRequest(path, { ...options, _retried: true });
  }
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      message = body.detail || body.message || message;
    } catch {
      try { message = (await response.text()) || message; } catch {}
    }
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }
  return response;
}

async function apiJson(path, options = {}) {
  const response = await api(path, options);
  if (response.status === 204) return null;
  return response.json();
}

async function streamText(path, options, onText, onDone) {
  const response = await api(path, options);
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let fullText = '';
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    const text = decoder.decode(value, { stream: true });
    fullText += text;
    onText?.(fullText, text);
  }
  const tail = decoder.decode();
  if (tail) {
    fullText += tail;
    onText?.(fullText, tail);
  }
  onDone?.(fullText, response.headers.get('X-Cache'));
  return fullText;
}

function logo(light = false) {
  return `<div class="brand ${light ? 'brand-light' : ''}"><span class="brand-mark">${icon('sparkles')}</span><span>chatpilot</span></div>`;
}

function showAuth(mode = 'login', step = 'form') {
  const isSignup = mode === 'signup';
  app.innerHTML = `
    <div class="auth-page">
      <section class="auth-showcase">
        ${logo(true)}
        <div class="auth-showcase-content">
          <div class="eyebrow"><span class="eyebrow-dot"></span> Your AI research workspace</div>
          <h1>Turn information<br>into <span>understanding.</span></h1>
          <p>Bring your documents, research and ideas into one calm, intelligent workspace. Ask better questions. Find clearer answers.</p>
          <div class="preview-card">
            <div class="preview-top"><span>✦ &nbsp; Research assistant</span><span class="preview-pills"><i></i><i></i><i></i></span></div>
            <div class="preview-line"></div><div class="preview-line short"></div>
            <div class="preview-answer"><div class="preview-avatar">✦</div><p>I've reviewed your document and found three key themes. Here's a concise overview, with the relevant context gathered for you.</p></div>
          </div>
        </div>
        <div class="auth-foot">© ${new Date().getFullYear()} ChatPilot. Built for curious minds.</div>
      </section>
      <section class="auth-panel">
        <div class="auth-form-wrap">
          <div class="auth-mobile-brand">${logo()}</div>
          ${step === 'forgot' ? forgotFormMarkup() : step === 'reset' ? resetFormMarkup() : `
            <h2>${isSignup ? 'Create your account' : 'Welcome back'}</h2>
            <p class="auth-subtitle">${isSignup ? 'Start building your personal research space.' : 'Sign in to continue to your workspace.'}</p>
            <div class="auth-tabs"><button class="${!isSignup ? 'active' : ''}" data-auth-mode="login">Sign in</button><button class="${isSignup ? 'active' : ''}" data-auth-mode="signup">Create account</button></div>
            <form id="auth-form">
              ${isSignup ? `<div class="field"><label for="name">Full name</label><input id="name" name="name" autocomplete="name" placeholder="Your name" required></div>` : ''}
              <div class="field"><label for="email">Email address</label><input id="email" name="email" type="email" autocomplete="email" placeholder="you@example.com" required></div>
              ${isSignup ? `<div class="field"><label for="phone_number">Phone number</label><input id="phone_number" name="phone_number" type="tel" autocomplete="tel" placeholder="Phone number" required></div>` : ''}
              <div class="field"><label for="password">Password</label><input id="password" name="password" type="password" autocomplete="${isSignup ? 'new-password' : 'current-password'}" placeholder="${isSignup ? 'Create a strong password' : 'Enter your password'}" required minlength="${isSignup ? '8' : '1'}"></div>
              ${!isSignup ? `<div class="field-row"><span></span><button class="text-link" type="button" data-auth-step="forgot">Forgot password?</button></div>` : ''}
              <button class="btn full-btn" type="submit">${isSignup ? 'Create account' : 'Sign in'} ${icon('arrow')}</button>
            </form>
            <p class="auth-note">By continuing, you agree to use ChatPilot responsibly.<br>Your research workspace is private to your account.</p>
          `}
        </div>
      </section>
    </div>`;

  app.querySelectorAll('[data-auth-mode]').forEach(button => button.addEventListener('click', () => showAuth(button.dataset.authMode)));
  app.querySelector('[data-auth-step="forgot"]')?.addEventListener('click', () => showAuth('login', 'forgot'));
  app.querySelector('#auth-form')?.addEventListener('submit', handleAuthSubmit);
  app.querySelector('#forgot-form')?.addEventListener('submit', handleForgotSubmit);
  app.querySelector('#reset-form')?.addEventListener('submit', handleResetSubmit);
}

function forgotFormMarkup() {
  return `<h2>Reset your password</h2><p class="auth-subtitle">Enter your account email. We'll send you a one-time code.</p><form id="forgot-form"><div class="field"><label for="forgot-email">Email address</label><input id="forgot-email" name="email" type="email" required placeholder="you@example.com"></div><button class="btn full-btn" type="submit">Send OTP ${icon('arrow')}</button></form><p class="auth-note"><button class="text-link" type="button" data-auth-mode="login">Back to sign in</button></p>`;
}

function resetFormMarkup() {
  return `<h2>Choose a new password</h2><p class="auth-subtitle">Enter the OTP sent to your email and set a new password.</p><form id="reset-form"><div class="field"><label for="reset-email">Email address</label><input id="reset-email" name="email" type="email" required placeholder="you@example.com"></div><div class="field"><label for="otp">One-time password</label><input id="otp" name="otp" inputmode="numeric" required placeholder="Enter OTP"></div><div class="field"><label for="new-password">New password</label><input id="new-password" name="new_password" type="password" minlength="8" required placeholder="At least 8 characters"></div><button class="btn full-btn" type="submit">Update password ${icon('arrow')}</button></form><p class="auth-note"><button class="text-link" type="button" data-auth-mode="login">Back to sign in</button></p>`;
}

async function handleAuthSubmit(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const values = Object.fromEntries(new FormData(form).entries());
  const signup = Boolean(values.name);
  const button = form.querySelector('button[type="submit"]');
  button.disabled = true;
  button.innerHTML = '<span class="spinner"></span> Please wait';
  try {
    if (signup) {
      await apiJson('/authentication/register', { method: 'POST', body: JSON.stringify(values) });
      toast('Account created. Sign in to continue.');
      showAuth('login');
    } else {
      const tokens = await apiJson('/authentication/login', { method: 'POST', body: JSON.stringify({ email: values.email, password: values.password }) });
      setTokens(tokens);
      await startWorkspace();
    }
  } catch (error) {
    toast(error.message, 'error');
    button.disabled = false;
    button.innerHTML = `${signup ? 'Create account' : 'Sign in'} ${icon('arrow')}`;
  }
}

async function handleForgotSubmit(event) {
  event.preventDefault();
  const email = new FormData(event.currentTarget).get('email');
  const button = event.currentTarget.querySelector('button[type="submit"]');
  button.disabled = true;
  try {
    const result = await apiJson('/authentication/forgot-password', { method: 'POST', body: JSON.stringify({ email }) });
    toast(result.message || 'OTP request submitted.');
    showAuth('login', 'reset');
    document.getElementById('reset-email').value = email;
  } catch (error) {
    toast(error.message, 'error');
    button.disabled = false;
  }
}

async function handleResetSubmit(event) {
  event.preventDefault();
  const values = Object.fromEntries(new FormData(event.currentTarget).entries());
  const button = event.currentTarget.querySelector('button[type="submit"]');
  button.disabled = true;
  try {
    const result = await apiJson('/authentication/reset-password', { method: 'POST', body: JSON.stringify(values) });
    toast(result.message || 'Password updated. Please sign in.');
    showAuth('login');
  } catch (error) {
    toast(error.message, 'error');
    button.disabled = false;
  }
}

async function startWorkspace() {
  try {
    state.user = await apiJson('/authentication/me');
    renderShell();
    await loadDashboard();
  } catch (error) {
    clearTokens();
    showAuth('login');
    if (error.status !== 401) toast(error.message, 'error');
  }
}

function initials(name = 'U') {
  return name.trim().split(/\s+/).slice(0, 2).map(part => part[0]?.toUpperCase() || '').join('') || 'U';
}

function renderShell() {
  app.innerHTML = `
    <div class="app-shell">
      <aside class="sidebar" id="sidebar">
        ${logo()}
        <div class="workspace-label">Workspace</div>
        <nav class="nav-list" aria-label="Main navigation">
          <button class="nav-item active" data-page="dashboard">${icon('grid')} Overview</button>
          <button class="nav-item" data-page="library">${icon('file')} My library <span class="nav-badge" id="library-count">0</span></button>
          <button class="nav-item" data-page="chats">${icon('message')} Chat history</button>
          <button class="nav-item" data-page="web">${icon('globe')} Web research</button>
        </nav>
        <div class="sidebar-spacer"></div>
        <div class="plan-card"><strong>Make room for ideas</strong><p>Your research, notes and AI conversations — all in one place.</p><div class="plan-progress"><span></span></div></div>
        <div class="sidebar-user"><div class="user-avatar" id="user-avatar">${initials(state.user?.name || state.user?.email || 'U')}</div><div class="user-meta"><strong id="user-name">${escapeHtml(state.user?.name || 'Researcher')}</strong><span id="user-email">${escapeHtml(state.user?.email || '')}</span></div><button class="user-menu" id="logout-btn" title="Sign out">${icon('logout')}</button></div>
      </aside>
      <main class="main-area">
        <header class="topbar">
          <div class="topbar-right"><button class="icon-btn mobile-menu" id="mobile-menu" aria-label="Open menu">${icon('menu')}</button><div class="breadcrumb">Workspace <span style="padding:0 7px;color:#c0c6d1">/</span> <strong id="breadcrumb-current">Overview</strong></div></div>
          <div class="topbar-right"><label class="topbar-search">${icon('search')}<input id="global-search" placeholder="Search your documents..." /></label><button class="icon-btn" id="header-upload" title="Upload PDF">${icon('upload')}</button><div class="user-avatar" style="width:32px;height:32px;flex-basis:32px">${initials(state.user?.name || state.user?.email || 'U')}</div></div>
        </header>
        <section class="content" id="page-content"></section>
      </main>
    </div>`;

  app.querySelectorAll('[data-page]').forEach(button => button.addEventListener('click', () => navigate(button.dataset.page)));
  document.getElementById('logout-btn').addEventListener('click', logout);
  document.getElementById('header-upload').addEventListener('click', () => {
    const input = document.getElementById('pdf-file-input');
    if (input) input.click();
    else openUploadPicker();
  });
  document.getElementById('mobile-menu').addEventListener('click', () => document.getElementById('sidebar').classList.toggle('open'));
  document.getElementById('global-search').addEventListener('keydown', event => {
    if (event.key === 'Enter' && event.currentTarget.value.trim()) {
      const query = event.currentTarget.value.trim().toLowerCase();
      navigate('library').then(() => renderLibrary(query));
    }
  });
}

async function logout() {
  try {
    if (state.refreshToken) {
      await rawRequest('/authentication/logout', {
        method: 'POST', body: JSON.stringify({ refresh_token: state.refreshToken })
      });
    }
  } catch (error) {
    console.warn('Logout request failed:', error);
  }
  clearTokens();
  state.user = null;
  showAuth('login');
}

async function navigate(page) {
  state.page = page;
  document.querySelectorAll('[data-page]').forEach(button => button.classList.toggle('active', button.dataset.page === page));
  document.getElementById('breadcrumb-current').textContent = ({ dashboard: 'Overview', library: 'My library', chats: 'Chat history', web: 'Web research' })[page] || 'Overview';
  document.getElementById('sidebar')?.classList.remove('open');
  if (page === 'dashboard') await loadDashboard();
  if (page === 'library') await loadLibrary();
  if (page === 'chats') await loadChats();
  if (page === 'web') renderWebResearch();
}

async function loadDocuments() {
  const data = await apiJson('/documents/?skip=0&limit=100');
  state.documents = data.documents || [];
  const count = document.getElementById('library-count');
  if (count) count.textContent = data.total ?? state.documents.length;
  return state.documents;
}

async function loadChatsData() {
  const data = await apiJson('/chats/?skip=0&limit=100');
  state.chats = data.chats || [];
  return state.chats;
}

async function loadDashboard() {
  const content = document.getElementById('page-content');
  content.innerHTML = '<div class="empty-state"><span class="spinner" style="color:#6558e8;border-color:#e7e4ff;border-top-color:#6558e8"></span><p>Loading your workspace...</p></div>';
  try {
    await Promise.all([loadDocuments(), loadChatsData()]);
    renderDashboard();
  } catch (error) {
    content.innerHTML = `<div class="empty-state"><h3>Couldn't load your workspace</h3><p>${escapeHtml(error.message)}</p><button class="btn" id="retry-dashboard">Try again</button></div>`;
    document.getElementById('retry-dashboard')?.addEventListener('click', loadDashboard);
  }
}

function pageHeading(title, subtitle, actions = '') {
  return `<div class="page-heading"><div><h1>${title}</h1><p>${subtitle}</p></div><div class="heading-actions">${actions}</div></div>`;
}

function uploadZone() {
  return `<div class="upload-zone" id="upload-zone"><div class="upload-zone-icon">${icon('upload')}</div><div class="upload-zone-copy"><strong>Bring a document into your workspace</strong><span>PDF files up to 10 MB · Your files stay attached to your account</span></div><button class="btn" id="choose-pdf">${icon('plus')} Upload PDF</button><input type="file" id="pdf-file-input" accept="application/pdf,.pdf" hidden></div>`;
}

function documentCard(document) {
  const date = document.created_at ? new Date(document.created_at).toLocaleDateString() : 'Recently added';
  const status = String(document.status || 'unknown').toLowerCase();
  return `<article class="document-card">
    <div class="doc-top"><div class="pdf-icon">${icon('fileText')}</div><div class="doc-info"><strong title="${escapeHtml(document.filename)}">${escapeHtml(document.filename)}</strong><span>Added ${escapeHtml(date)}</span></div></div>
    <div class="doc-card-bottom"><span class="status ${escapeHtml(status)}">${escapeHtml(status)}</span><div class="doc-actions"><button class="btn small secondary" data-doc-action="ask" data-id="${document.id}">Ask AI</button><button class="icon-btn" data-doc-action="more" data-id="${document.id}" title="More actions">${icon('more')}</button></div></div>
  </article>`;
}

function renderDashboard() {
  const documents = state.documents;
  const recent = documents.slice(0, 4);
  document.getElementById('page-content').innerHTML = `
    <div class="hero"><div class="hero-copy"><div class="hero-kicker">Your ideas, in one place</div><h2>Good to see you, ${escapeHtml((state.user?.name || 'Researcher').split(' ')[0])}.</h2><p>Pick up where you left off, explore a document or start a fresh line of research.</p></div><div class="hero-actions"><button class="btn" id="hero-upload">${icon('upload')} Upload a PDF</button><button class="btn secondary" id="hero-web">${icon('globe')} Explore the web</button></div></div>
    <div class="stats-grid"><div class="stat-card"><div class="stat-icon">${icon('file')}</div><div class="stat-copy"><span>Documents</span><strong>${documents.length}</strong></div></div><div class="stat-card"><div class="stat-icon mint">${icon('message')}</div><div class="stat-copy"><span>Conversations</span><strong>${state.chats.length}</strong></div></div><div class="stat-card"><div class="stat-icon amber">${icon('sparkles')}</div><div class="stat-copy"><span>Workspace status</span><strong style="font-size:16px">Ready to explore</strong></div></div></div>
    ${uploadZone()}
    <div class="section-head"><div><h3>Recently added</h3><p>Your latest documents, ready to explore.</p></div><button class="view-link" data-page="library">View library ${icon('arrow')}</button></div>
    ${recent.length ? `<div class="document-grid">${recent.map(documentCard).join('')}</div>` : `<div class="empty-state"><div class="empty-icon">${icon('file')}</div><h3>Your library starts here</h3><p>Upload a PDF to ask questions, generate summaries and explore the ideas inside it.</p><button class="btn" id="empty-upload">${icon('upload')} Upload your first PDF</button></div>`}
  `;
  bindUpload();
  document.getElementById('hero-upload')?.addEventListener('click', openUploadPicker);
  document.getElementById('empty-upload')?.addEventListener('click', openUploadPicker);
  document.getElementById('hero-web')?.addEventListener('click', () => navigate('web'));
  document.querySelector('[data-page="library"]:not(.nav-item)')?.addEventListener('click', () => navigate('library'));
  bindDocumentActions();
}

async function loadLibrary() {
  try {
    await loadDocuments();
    renderLibrary();
  } catch (error) {
    document.getElementById('page-content').innerHTML = `<div class="empty-state"><h3>Couldn't load your library</h3><p>${escapeHtml(error.message)}</p><button class="btn" onclick="location.reload()">Reload</button></div>`;
  }
}

function renderLibrary(filter = '') {
  const docs = state.documents.filter(document => String(document.filename).toLowerCase().includes(filter));
  document.getElementById('page-content').innerHTML = `
    ${pageHeading('My library', 'A tidy home for the documents you are researching.', `<button class="btn" id="library-upload">${icon('upload')} Upload PDF</button>`)}
    ${uploadZone()}
    <div class="section-head"><div><h3>All documents</h3><p>${docs.length} ${docs.length === 1 ? 'document' : 'documents'} in this view</p></div><span class="breadcrumb">Sorted by newest first</span></div>
    ${docs.length ? `<div class="panel"><div class="doc-list">${docs.map(documentRow).join('')}</div></div>` : `<div class="empty-state" style="margin-top:15px"><div class="empty-icon">${icon('file')}</div><h3>${filter ? 'No matching documents' : 'No documents yet'}</h3><p>${filter ? 'Try another search term.' : 'Upload a PDF and it will appear here.'}</p><button class="btn" id="library-empty-upload">${icon('upload')} Upload PDF</button></div>`}
  `;
  bindUpload();
  document.getElementById('library-upload')?.addEventListener('click', openUploadPicker);
  document.getElementById('library-empty-upload')?.addEventListener('click', openUploadPicker);
  bindDocumentActions();
}

function documentRow(document) {
  const date = document.created_at ? new Date(document.created_at).toLocaleDateString() : '—';
  const status = String(document.status || 'unknown').toLowerCase();
  return `<div class="doc-row"><div class="pdf-icon">${icon('fileText')}</div><div class="doc-info"><strong title="${escapeHtml(document.filename)}">${escapeHtml(document.filename)}</strong><span>Added ${escapeHtml(date)}</span></div><div class="doc-status"><span class="status ${escapeHtml(status)}">${escapeHtml(status)}</span></div><div class="doc-actions"><button class="btn small secondary" data-doc-action="ask" data-id="${document.id}">Ask AI</button><button class="btn small secondary" data-doc-action="summary" data-id="${document.id}">Summary</button><button class="icon-btn" data-doc-action="search" data-id="${document.id}" title="Search in PDF">${icon('fileSearch')}</button><button class="icon-btn" data-doc-action="delete" data-id="${document.id}" title="Delete PDF">${icon('trash')}</button></div></div>`;
}

function bindUpload() {
  const button = document.getElementById('choose-pdf');
  const input = document.getElementById('pdf-file-input');
  button?.addEventListener('click', openUploadPicker);
  input?.addEventListener('change', event => {
    const file = event.target.files?.[0];
    if (file) uploadDocument(file);
  });
  const zone = document.getElementById('upload-zone');
  if (zone) {
    zone.addEventListener('dragover', event => { event.preventDefault(); zone.classList.add('dragover'); });
    zone.addEventListener('dragleave', () => zone.classList.remove('dragover'));
    zone.addEventListener('drop', event => {
      event.preventDefault(); zone.classList.remove('dragover');
      const file = event.dataTransfer.files?.[0];
      if (file) uploadDocument(file);
    });
  }
}

function openUploadPicker() {
  let input = document.getElementById('pdf-file-input');
  if (!input) {
    input = document.createElement('input');
    input.type = 'file'; input.accept = 'application/pdf,.pdf'; input.hidden = true;
    input.id = 'pdf-file-input'; document.body.appendChild(input);
    input.addEventListener('change', event => { if (event.target.files?.[0]) uploadDocument(event.target.files[0]); });
  }
  input.click();
}

async function uploadDocument(file) {
  if (!file.name.toLowerCase().endsWith('.pdf')) return toast('Please choose a PDF file.', 'error');
  if (file.size > 10 * 1024 * 1024) return toast('The PDF must be smaller than 10 MB.', 'error');
  const form = new FormData(); form.append('file', file);
  toast('Uploading and processing your PDF…');
  try {
    const result = await apiJson('/documents/upload', { method: 'POST', body: form });
    toast(result.message || 'PDF processed successfully.');
    await loadDocuments();
    if (state.page === 'library') renderLibrary(); else renderDashboard();
  } catch (error) {
    toast(error.message, 'error');
  }
}

function bindDocumentActions() {
  document.querySelectorAll('[data-doc-action]').forEach(button => button.addEventListener('click', async () => {
    const id = Number(button.dataset.id);
    const document = state.documents.find(item => Number(item.id) === id);
    if (!document) return;
    const action = button.dataset.docAction;
    if (action === 'ask') return createChatForDocument(document);
    if (action === 'summary') return summarizeDocument(document);
    if (action === 'search') return openDocumentSearch(document);
    if (action === 'delete') return deleteDocument(document);
    if (action === 'more') return openDocumentActions(document);
  }));
}

async function createChatForDocument(document) {
  if (document.status !== 'completed') return toast('This PDF is not ready yet.', 'error');
  try {
    const chat = await apiJson('/chats/', { method: 'POST', body: JSON.stringify({ document_id: document.id, title: `Chat: ${document.filename}` }) });
    state.activeChat = { chat_id: chat.chat_id, title: chat.title, document_id: document.id };
    state.activeDocument = document;
    state.chatMessages = [];
    await navigate('chats');
    await openChat(state.activeChat);
  } catch (error) {
    toast(error.message, 'error');
  }
}

async function deleteDocument(document) {
  if (!confirm(`Delete “${document.filename}” and its related chats? This cannot be undone.`)) return;
  try {
    const result = await apiJson(`/documents/${document.id}`, { method: 'DELETE' });
    toast(result.message || 'Document deleted.');
    await loadDocuments();
    await loadChatsData();
    if (state.page === 'library') renderLibrary(); else renderDashboard();
  } catch (error) {
    toast(error.message, 'error');
  }
}

function openDocumentActions(doc) {
  showModal(`Actions · ${doc.filename}`, `<div style="display:grid;gap:10px"><button class="btn secondary" data-modal-action="ask">${icon('message')} Ask AI</button><button class="btn secondary" data-modal-action="summary">${icon('fileText')} Generate summary</button><button class="btn secondary" data-modal-action="search">${icon('fileSearch')} Search inside PDF</button><button class="btn danger" data-modal-action="delete">${icon('trash')} Delete document</button></div>`);
  document.querySelectorAll('[data-modal-action]').forEach(button => button.addEventListener('click', () => {
    closeModal();
    ({ ask: () => createChatForDocument(doc), summary: () => summarizeDocument(doc), search: () => openDocumentSearch(doc), delete: () => deleteDocument(doc) })[button.dataset.modalAction]?.();
  }));
}

function showModal(title, body) {
  closeModal();
  const backdrop = document.createElement('div'); backdrop.className = 'modal-backdrop'; backdrop.id = 'active-modal';
  backdrop.innerHTML = `<div class="modal" role="dialog" aria-modal="true"><div class="modal-head"><h3>${escapeHtml(title)}</h3><button class="icon-btn" id="modal-close" aria-label="Close">${icon('close')}</button></div><div class="modal-body">${body}</div></div>`;
  document.body.appendChild(backdrop);
  backdrop.addEventListener('click', event => { if (event.target === backdrop) closeModal(); });
  document.getElementById('modal-close').addEventListener('click', closeModal);
}
function closeModal() { document.getElementById('active-modal')?.remove(); }

async function summarizeDocument(doc) {
  showModal(`Summary · ${doc.filename}`, '<div class="result-text" id="summary-output">Preparing your summary…</div>');
  const output = document.getElementById('summary-output');
  try {
    await streamText(`/documents/${doc.id}/summary`, { method: 'POST' }, full => { if (output) output.textContent = full || 'Generating…'; });
  } catch (error) {
    if (output) output.textContent = error.message;
  }
}

function openDocumentSearch(doc) {
  showModal(`Search · ${doc.filename}`, `<form id="pdf-search-form"><div class="field"><label for="pdf-search-question">What would you like to find?</label><input id="pdf-search-question" name="question" required minlength="3" placeholder="e.g. Which technologies are mentioned?" /></div><button class="btn" type="submit">${icon('search')} Search document</button></form><div id="pdf-search-results"></div>`);
  document.getElementById('pdf-search-form').addEventListener('submit', async event => {
    event.preventDefault();
    const question = new FormData(event.currentTarget).get('question');
    const result = document.getElementById('pdf-search-results');
    result.innerHTML = '<p class="result-text">Searching your document…</p>';
    try {
      const data = await apiJson(`/documents/${doc.id}/search`, { method: 'POST', body: JSON.stringify({ question }) });
      result.innerHTML = data.results?.length ? `<div style="margin-top:15px"><strong style="font-size:11px">${data.total_results} relevant passages</strong>${data.results.map(item => `<div style="margin-top:10px;padding:12px;border:1px solid #eceef4;border-radius:10px"><span class="status">Page ${item.page_number}</span><p class="result-text" style="margin-bottom:0">${escapeHtml(item.content)}</p></div>`).join('')}</div>` : '<p class="result-text">No matching passages found.</p>';
    } catch (error) { result.innerHTML = `<p class="result-text">${escapeHtml(error.message)}</p>`; }
  });
}

async function loadChats() {
  try {
    await loadChatsData();
    renderChats();
  } catch (error) {
    document.getElementById('page-content').innerHTML = `<div class="empty-state"><h3>Couldn't load chats</h3><p>${escapeHtml(error.message)}</p></div>`;
  }
}

function renderChats() {
  const chats = state.chats;
  document.getElementById('page-content').innerHTML = `${pageHeading('Chat history', 'Pick up a conversation or start from one of your documents.')}
    ${chats.length ? `<div class="chat-list">${chats.map(chat => `<button class="chat-list-item" data-chat-id="${chat.chat_id}"><span class="chat-list-icon">${icon('message')}</span><span class="chat-list-copy"><strong>${escapeHtml(chat.title || 'Untitled conversation')}</strong><span>Document #${chat.document_id} · ${chat.created_at ? new Date(chat.created_at).toLocaleString() : 'Recently created'}</span></span><span class="chat-list-arrow">${icon('chevron')}</span></button>`).join('')}</div>` : `<div class="empty-state"><div class="empty-icon">${icon('message')}</div><h3>No conversations yet</h3><p>Open a PDF from your library and choose Ask AI to start a conversation.</p><button class="btn" id="go-library">Open my library ${icon('arrow')}</button></div>`}`;
  document.querySelectorAll('[data-chat-id]').forEach(button => button.addEventListener('click', () => {
    const chat = state.chats.find(item => Number(item.chat_id) === Number(button.dataset.chatId));
    if (chat) openChat(chat);
  }));
  document.getElementById('go-library')?.addEventListener('click', () => navigate('library'));
}

async function openChat(chat) {
  state.activeChat = chat;
  state.activeDocument = state.documents.find(item => Number(item.id) === Number(chat.document_id)) || { filename: `Document #${chat.document_id}` };
  try {
    const data = await apiJson(`/chats/${chat.chat_id}/messages?skip=0&limit=100`);
    state.chatMessages = data.messages || [];
    renderChatConversation(data.title || chat.title || 'Research conversation');
  } catch (error) {
    toast(error.message, 'error');
  }
}

function renderChatConversation(title) {
  const messages = state.chatMessages.map(message => messageMarkup(message.role, message.content)).join('');
  document.getElementById('page-content').innerHTML = `${pageHeading('Research conversation', 'Ask follow-up questions grounded in your selected PDF.', `<button class="btn secondary" id="back-chats">${icon('arrow')} All chats</button>`)}
    <div class="chat-layout"><aside class="panel chat-context"><div class="context-label">Source document</div><div class="context-doc"><div class="pdf-icon">${icon('fileText')}</div><div><strong title="${escapeHtml(state.activeDocument?.filename)}">${escapeHtml(state.activeDocument?.filename || 'PDF document')}</strong><span>Private to your workspace</span></div></div><div class="context-label">Conversation</div><p style="margin:8px 0;color:#3b465c;font-size:11px;font-weight:700">${escapeHtml(title)}</p><div class="context-tip">✦ &nbsp; Ask specific questions about the content. The assistant will use relevant passages from your PDF.</div></aside>
    <section class="panel chat-panel"><div class="chat-panel-head"><div><strong>${escapeHtml(title)}</strong><span>AI research assistant · ${escapeHtml(state.activeDocument?.filename || 'Your PDF')}</span></div><span class="status">Ready</span></div><div class="chat-messages" id="chat-messages">${messages || `<div class="empty-state" style="border:0;background:transparent;padding:50px 15px"><div class="empty-icon">${icon('sparkles')}</div><h3>What would you like to know?</h3><p>Ask for a summary, find a specific detail or explore an idea in this document.</p></div>`}</div><form class="chat-composer" id="chat-form"><textarea name="content" id="chat-input" placeholder="Ask something about this document…" required></textarea><button class="btn" type="submit" title="Send message">${icon('send')}</button></form></section></div>`;
  document.getElementById('back-chats').addEventListener('click', () => navigate('chats'));
  document.getElementById('chat-form').addEventListener('submit', sendChatMessage);
  scrollChatToBottom();
}

function messageMarkup(role, content) {
  const user = role === 'user';
  return `<div class="message ${user ? 'user' : 'assistant'}"><div class="message-avatar">${user ? initials(state.user?.name || 'U') : '✦'}</div><div class="message-bubble">${escapeHtml(content)}</div></div>`;
}

function scrollChatToBottom() {
  const box = document.getElementById('chat-messages');
  if (box) box.scrollTop = box.scrollHeight;
}

async function sendChatMessage(event) {
  event.preventDefault();
  if (state.busy || !state.activeChat) return;
  const form = event.currentTarget;
  const input = form.querySelector('textarea');
  const content = input.value.trim();
  if (!content) return;
  state.busy = true;
  input.value = '';
  const messages = document.getElementById('chat-messages');
  messages.insertAdjacentHTML('beforeend', messageMarkup('user', content));
  messages.insertAdjacentHTML('beforeend', `<div class="message assistant" id="streaming-message"><div class="message-avatar">✦</div><div class="message-bubble">Thinking…</div></div>`);
  const answerBubble = document.querySelector('#streaming-message .message-bubble');
  const sendButton = form.querySelector('button'); sendButton.disabled = true;
  scrollChatToBottom();
  try {
    await streamText(`/chats/${state.activeChat.chat_id}/messages`, {
      method: 'POST', body: JSON.stringify({ content })
    }, full => { if (answerBubble) answerBubble.textContent = full || '…'; scrollChatToBottom(); });
    state.chatMessages.push({ role: 'user', content }, { role: 'assistant', content: answerBubble?.textContent || '' });
  } catch (error) {
    if (answerBubble) answerBubble.textContent = `Sorry, the response could not be completed: ${error.message}`;
  } finally {
    document.getElementById('streaming-message')?.removeAttribute('id');
    state.busy = false; sendButton.disabled = false; input.focus();
  }
}

function renderWebResearch() {
  document.getElementById('page-content').innerHTML = `${pageHeading('Web research', 'Explore the web and turn useful sources into a clear answer.')}
    <div class="panel research-box"><div class="eyebrow" style="color:#7569dd">${icon('globe')} LIVE WEB DISCOVERY</div><h2 style="margin:12px 0 7px;font:800 21px Manrope;letter-spacing:-.6px">What are you researching?</h2><p style="margin:0;color:var(--muted);font-size:11px;line-height:1.7">Ask a question, explore a topic or look for recent information. ChatPilot will search the web and stream a synthesized response.</p><form class="research-form" id="web-search-form"><input name="query" minlength="3" maxlength="300" required placeholder="e.g. Recent advances in retrieval-augmented generation" /><button class="btn" type="submit">${icon('search')} Research</button></form></div>
    <div class="result-area hidden" id="web-result-area"><h3>Research answer</h3><div class="result-text" id="web-result-text"></div></div>`;
  document.getElementById('web-search-form').addEventListener('submit', runWebSearch);
}

async function runWebSearch(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const query = new FormData(form).get('query').trim();
  const button = form.querySelector('button');
  const area = document.getElementById('web-result-area');
  const output = document.getElementById('web-result-text');
  area.classList.remove('hidden'); output.textContent = 'Searching the web and preparing your answer…';
  button.disabled = true;
  try {
    await streamText('/web/search', { method: 'POST', body: JSON.stringify({ query }) }, full => { output.textContent = full || 'Searching…'; });
  } catch (error) {
    output.textContent = error.message;
    toast(error.message, 'error');
  } finally { button.disabled = false; }
}

(async function boot() {
  if (state.accessToken || state.refreshToken) {
    if (!state.accessToken && state.refreshToken) await refreshAccessToken();
    if (state.accessToken) return startWorkspace();
  }
  showAuth('login');
})();
