/**
 * Main SPA shell, router, state store, language switcher, modal & toast utilities.
 */

import { api, getToken, setToken } from './api.js';
import { escapeHtml, ICONS } from './charts.js';
import { getLang, LANGUAGES, setLang, t } from './i18n.js';
import { renderAuth } from './views/auth.js';
import { renderDashboard } from './views/dashboard.js';
import { renderGuidance } from './views/guidance.js';
import { renderJobs } from './views/jobs.js';
import { renderLanding } from './views/landing.js';
import { renderMentors } from './views/mentors.js';
import { renderProfile } from './views/profile.js';
import { renderReadiness } from './views/readiness.js';

const state = {
  user: null,
  route: 'landing',
  sidebarOpen: false,
};

function toast(message, type = 'info') {
  const root = document.getElementById('toast-root');
  if (!root) return;
  const el = document.createElement('div');
  el.className = `toast ${type}`;
  el.textContent = message;
  root.appendChild(el);
  setTimeout(() => {
    el.style.opacity = '0';
    el.style.transition = 'opacity 0.25s';
    setTimeout(() => el.remove(), 260);
  }, 3600);
}

function openModal({ title, subtitle = '', bodyHtml = '', onBind = null }) {
  const root = document.getElementById('modal-root');
  root.innerHTML = `
    <div class="modal-backdrop" id="active-modal-backdrop">
      <div class="modal-dialog" role="dialog" aria-modal="true">
        <div class="modal-head">
          <div>
            <h2 class="serif" style="font-size:1.35rem;">${escapeHtml(title)}</h2>
            ${subtitle ? `<p style="font-size:0.84rem;color:var(--text-muted);margin:4px 0 0;">${escapeHtml(subtitle)}</p>` : ''}
          </div>
          <button type="button" class="modal-close" id="modal-close-btn" aria-label="Close">&times;</button>
        </div>
        <div id="modal-body-slot">${bodyHtml}</div>
      </div>
    </div>
  `;
  const close = () => { root.innerHTML = ''; };
  root.querySelector('#modal-close-btn').addEventListener('click', close);
  root.querySelector('#active-modal-backdrop').addEventListener('click', (e) => {
    if (e.target.id === 'active-modal-backdrop') close();
  });
  if (onBind) onBind(root.querySelector('.modal-dialog'));
}

function closeModal() {
  document.getElementById('modal-root').innerHTML = '';
}

function openShareModal() {
  const activeUrl = window.location.origin + '/';
  openModal({
    title: 'Quick Share & QR Scanner',
    subtitle: 'Scan with any phone camera to open Get Good Guide, or copy the single link below.',
    bodyHtml: `
      <div style="text-align:center;padding:12px 0;">
        <div style="display:inline-block;padding:14px;background:#fff;border:2px solid var(--crimson-border);border-radius:16px;box-shadow:var(--shadow-sm);">
          <img id="qr-img" src="/api/share/qr?url=${encodeURIComponent(activeUrl)}" alt="Get Good Guide QR Code" style="width:210px;height:210px;display:block;" />
        </div>
      </div>
      <div class="field-group mt-2">
        <label for="share-url-input">Website Link (Editable if sharing public/LAN URL)</label>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <input id="share-url-input" class="input" style="flex:1;min-width:200px;" value="${escapeHtml(activeUrl)}" />
          <button type="button" class="btn btn-primary btn-sm" id="copy-share-url">Copy Link</button>
        </div>
      </div>
      <p style="font-size:0.8rem;color:var(--text-muted);margin:8px 0 0;">
        Tip: To share with teammates outside this PC, double-click <code>Share-GetGoodGuide.bat</code> in the project folder to get one public <code>https://</code> link and QR scanner.
      </p>
    `,
    onBind: (modalEl) => {
      const inp = modalEl.querySelector('#share-url-input');
      const img = modalEl.querySelector('#qr-img');
      inp.addEventListener('input', () => {
        const val = inp.value.trim();
        if (val) img.src = `/api/share/qr?url=${encodeURIComponent(val)}`;
      });
      modalEl.querySelector('#copy-share-url').addEventListener('click', async () => {
        try {
          await navigator.clipboard.writeText(inp.value.trim());
          toast('Website link copied!', 'success');
        } catch {
          inp.select();
          document.execCommand('copy');
          toast('Website link copied!', 'success');
        }
      });
    },
  });
}

function langSelectorHtml() {
  const active = getLang();
  return `
    <label class="lang-select" title="Language">
      ${ICONS.globe}
      <select class="js-lang-switch" aria-label="Select Language">
        ${LANGUAGES.map((l) => `<option value="${l.code}" ${active === l.code ? 'selected' : ''}>${escapeHtml(l.label)}</option>`).join('')}
      </select>
    </label>
  `;
}

async function changeLanguage(code, persist = true) {
  setLang(code);
  if (persist && state.user) {
    try {
      await api.put('/api/profile/language', { language: code });
      state.user.preferred_language = code;
    } catch {
      // non-fatal
    }
  }
  renderApp();
}

function navigate(route) {
  state.route = route;
  state.sidebarOpen = false;
  window.location.hash = `#/${route}`;
  renderApp();
  window.scrollTo(0, 0);
}

function setUser(user) {
  state.user = user;
}

async function quickDemoLogin(email) {
  try {
    const res = await api.post('/api/auth/login', {
      email,
      password: 'DemoPass123!',
    });
    setToken(res.token);
    state.user = res.user;
    if (res.user.preferred_language) {
      setLang(res.user.preferred_language);
    }
    toast(`Signed in as ${res.user.full_name} (${res.user.role}).`, 'success');
    navigate(res.user.role === 'mentor' ? 'mentor-portal' : 'dashboard');
  } catch (err) {
    toast(err.message, 'error');
  }
}

async function logout() {
  try {
    await api.post('/api/auth/logout', {});
  } catch {
    // ignore
  }
  setToken('');
  state.user = null;
  toast('Signed out securely.', 'info');
  navigate('landing');
}

function onAuthSuccess(user) {
  state.user = user;
  if (user.preferred_language) setLang(user.preferred_language);
  navigate(user.role === 'mentor' ? 'mentor-portal' : 'dashboard');
}

const ctx = {
  get user() { return state.user; },
  navigate,
  toast,
  openModal,
  closeModal,
  setUser,
  onAuthSuccess,
  quickDemoLogin,
  changeLanguage,
};

function bindLangSwitches(root) {
  root.querySelectorAll('.js-lang-switch').forEach((sel) => {
    sel.addEventListener('change', (e) => changeLanguage(e.target.value, true));
  });
}

function getRouteLabel(route) {
  const map = {
    dashboard: t('navOverview'),
    guidance: t('navGuidance'),
    readiness: t('navReadiness'),
    jobs: t('navJobs'),
    mentors: t('navMentors'),
    'mentor-portal': t('navMentorPortal'),
    profile: t('navProfile'),
  };
  return map[route] || 'Get Good Guide';
}

function getUserInitials(name) {
  return (name || 'U')
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0].toUpperCase())
    .join('');
}

async function renderApp() {
  const appEl = document.getElementById('app');

  // Public routes (or unauthenticated access)
  const isProtected = ['dashboard', 'guidance', 'readiness', 'jobs', 'mentors', 'mentor-portal', 'profile'].includes(state.route);
  if (!state.user && isProtected) {
    state.route = 'login';
  }

  if (!state.user) {
    appEl.innerHTML = `
      <header class="public-header">
        <div class="public-header-inner">
          <div class="brand" id="brand-home">
            <div class="brand-mark">${ICONS.logo}</div>
            <div class="brand-text">
              <span>Get Good Guide</span>
              <span class="brand-sub">${escapeHtml(t('brandSub'))}</span>
            </div>
          </div>
          <nav class="public-nav">
            <button class="btn btn-soft btn-sm js-share-qr" type="button">Share &amp; QR</button>
            ${langSelectorHtml()}
            <button class="btn btn-ghost btn-sm" data-pub-nav="login">${escapeHtml(t('signIn'))}</button>
            <button class="btn btn-primary btn-sm" data-pub-nav="signup">${escapeHtml(t('getStarted'))}</button>
          </nav>
        </div>
      </header>
      <main id="view-root"></main>
    `;
    appEl.querySelector('#brand-home').addEventListener('click', () => navigate('landing'));
    appEl.querySelectorAll('[data-pub-nav]').forEach((b) => b.addEventListener('click', () => navigate(b.dataset.pubNav)));
    appEl.querySelectorAll('.js-share-qr').forEach((b) => b.addEventListener('click', openShareModal));
    appEl.querySelectorAll('.js-share-qr').forEach((b) => b.addEventListener('click', openShareModal));
  bindLangSwitches(appEl);

    const viewRoot = appEl.querySelector('#view-root');
    if (state.route === 'login' || state.route === 'signup') {
      renderAuth(viewRoot, ctx, state.route);
    } else {
      await renderLanding(viewRoot, ctx);
    }
    return;
  }

  // Authenticated workspace shell
  if (!isProtected) state.route = state.user.role === 'mentor' ? 'mentor-portal' : 'dashboard';
  const isMentor = state.user.role === 'mentor';

  const navItems = [
    { id: 'dashboard', label: t('navOverview'), icon: ICONS.home },
    { id: 'guidance', label: t('navGuidance'), icon: ICONS.compass },
    { id: 'readiness', label: t('navReadiness'), icon: ICONS.fileText },
    { id: 'jobs', label: t('navJobs'), icon: ICONS.shield },
    { id: 'mentors', label: t('navMentors'), icon: ICONS.users },
  ];
  if (isMentor) {
    navItems.push({ id: 'mentor-portal', label: t('navMentorPortal'), icon: ICONS.clipboard });
  }

  appEl.innerHTML = `
    <div class="app-shell">
      <div class="sidebar-overlay ${state.sidebarOpen ? 'open' : ''}" id="sb-overlay"></div>
      <aside class="sidebar ${state.sidebarOpen ? 'open' : ''}" id="sidebar">
        <div class="sidebar-top">
          <div class="brand" data-nav="dashboard">
            <div class="brand-mark">${ICONS.logo}</div>
            <div class="brand-text">
              <span>Get Good Guide</span>
              <span class="brand-sub">AI Career Platform</span>
            </div>
          </div>
        </div>
        <nav class="sidebar-nav">
          <div class="nav-section-label">${escapeHtml(t('navSectionCore'))}</div>
          ${navItems.map((item) => `
            <button type="button" class="nav-item ${state.route === item.id ? 'active' : ''}" data-nav="${item.id}">
              ${item.icon}
              <span>${escapeHtml(item.label)}</span>
            </button>
          `).join('')}

          <div class="nav-section-label">${escapeHtml(t('navSectionAccount'))}</div>
          <button type="button" class="nav-item ${state.route === 'profile' ? 'active' : ''}" data-nav="profile">
            ${ICONS.user}
            <span>${escapeHtml(t('navProfile'))}</span>
          </button>
        </nav>
        <div class="sidebar-footer">
          <div class="user-chip">
            <div class="avatar">${escapeHtml(getUserInitials(state.user.full_name))}</div>
            <div class="user-chip-info">
              <strong>${escapeHtml(state.user.full_name)}</strong>
              <span>${escapeHtml(state.user.role)}</span>
            </div>
          </div>
          <button type="button" class="btn btn-secondary btn-sm btn-block" id="logout-btn">
            ${ICONS.logout} ${escapeHtml(t('logout'))}
          </button>
        </div>
      </aside>

      <div class="app-main">
        <header class="topbar">
          <div class="topbar-left">
            <button type="button" class="menu-btn" id="menu-toggle" aria-label="Menu">${ICONS.menu}</button>
            <div class="topbar-title">${escapeHtml(getRouteLabel(state.route))}</div>
          </div>
          <div class="topbar-right">
            <button type="button" class="btn btn-soft btn-sm js-share-qr">Share &amp; QR</button>
            ${langSelectorHtml()}
          </div>
        </header>
        <main class="content-area" id="view-root"></main>
      </div>

      <nav class="mobile-nav" aria-label="Mobile Navigation">
        ${[
          { id: 'dashboard', label: 'Home', icon: ICONS.home },
          { id: 'guidance', label: 'Guide', icon: ICONS.compass },
          { id: 'readiness', label: 'Resume', icon: ICONS.fileText },
          { id: 'jobs', label: 'Jobs', icon: ICONS.shield },
          { id: isMentor ? 'mentor-portal' : 'mentors', label: 'Mentors', icon: ICONS.users },
        ].map((item) => `
          <button type="button" class="mobile-nav-btn ${state.route === item.id ? 'active' : ''}" data-nav="${item.id}">
            ${item.icon}
            <span>${item.label}</span>
          </button>
        `).join('')}
      </nav>
    </div>
  `;

  appEl.querySelectorAll('[data-nav]').forEach((el) => {
    el.addEventListener('click', () => navigate(el.dataset.nav));
  });
  appEl.querySelector('#logout-btn').addEventListener('click', logout);
  appEl.querySelector('#menu-toggle').addEventListener('click', () => {
    state.sidebarOpen = !state.sidebarOpen;
    appEl.querySelector('#sidebar').classList.toggle('open', state.sidebarOpen);
    appEl.querySelector('#sb-overlay').classList.toggle('open', state.sidebarOpen);
  });
  appEl.querySelector('#sb-overlay').addEventListener('click', () => {
    state.sidebarOpen = false;
    appEl.querySelector('#sidebar').classList.remove('open');
    appEl.querySelector('#sb-overlay').classList.remove('open');
  });
  appEl.querySelectorAll('.js-share-qr').forEach((b) => b.addEventListener('click', openShareModal));
  bindLangSwitches(appEl);

  const viewRoot = appEl.querySelector('#view-root');
  switch (state.route) {
    case 'dashboard':
      await renderDashboard(viewRoot, ctx);
      break;
    case 'guidance':
      await renderGuidance(viewRoot, ctx);
      break;
    case 'readiness':
      await renderReadiness(viewRoot, ctx);
      break;
    case 'jobs':
      await renderJobs(viewRoot, ctx);
      break;
    case 'mentors':
      await renderMentors(viewRoot, ctx, 'browse');
      break;
    case 'mentor-portal':
      await renderMentors(viewRoot, ctx, 'portal');
      break;
    case 'profile':
      await renderProfile(viewRoot, ctx);
      break;
    default:
      await renderDashboard(viewRoot, ctx);
  }
}

async function bootstrap() {
  const rawHash = window.location.hash.replace(/^#\/?/, '').trim();
  if (rawHash) state.route = rawHash;

  window.addEventListener('hashchange', () => {
    const next = window.location.hash.replace(/^#\/?/, '').trim();
    if (next && next !== state.route) {
      state.route = next;
      renderApp();
    }
  });

  if (getToken()) {
    try {
      const res = await api.get('/api/auth/me');
      state.user = res.user;
      if (res.user.preferred_language && !localStorage.getItem('ggg_lang')) {
        setLang(res.user.preferred_language);
      }
    } catch {
      setToken('');
      state.user = null;
    }
  } else {
    // Also try cookie session silently
    try {
      const res = await api.get('/api/auth/me');
      if (res.user) state.user = res.user;
    } catch {
      // unauthenticated
    }
  }

  await renderApp();
}

bootstrap();
