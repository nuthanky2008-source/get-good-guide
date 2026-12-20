/**
 * Sign-in and Sign-up view for Students, Graduates/Job Seekers, and Mentors.
 */

import { api, setToken } from '../api.js';
import { escapeHtml, ICONS } from '../charts.js';
import { getLang, t } from '../i18n.js';

const DEFAULT_FIELDS = [
  'Agriculture & Sustainability',
  'Architecture & Urban Planning',
  'Arts & Humanities',
  'Business & Finance',
  'Design & Creative Media',
  'Education & Teaching',
  'Engineering & CS',
  'Healthcare & Life Sciences',
  'Hospitality & Culinary',
  'Law & Legal Studies',
  'Media & Journalism',
  'Psychology & Social Work',
  'Science & Research',
  'Sports & Performing Arts',
];

export async function renderAuth(container, ctx, mode = 'login') {
  let activeMode = mode;
  let selectedRole = 'student';
  let FIELDS = DEFAULT_FIELDS;
  try {
    const ov = await api.get('/api/public/overview');
    if (ov.stats?.fields?.length) FIELDS = ov.stats.fields;
  } catch {
    // use defaults
  }

  function draw() {
    container.innerHTML = `
      <div class="auth-page">
        <div class="auth-card">
          <div style="text-align:center;margin-bottom:18px;">
            <div class="brand-mark" style="margin:0 auto 10px;">${ICONS.logo}</div>
            <h1 class="serif" style="font-size:1.55rem;">
              ${escapeHtml(activeMode === 'login' ? t('loginTitle') : t('signupTitle'))}
            </h1>
            <p style="font-size:0.86rem;color:var(--text-muted);margin:4px 0 0;">
              ${escapeHtml(t('tagline'))}
            </p>
          </div>

          <div class="auth-tabs">
            <button type="button" class="auth-tab ${activeMode === 'login' ? 'active' : ''}" data-mode="login">${escapeHtml(t('loginTab'))}</button>
            <button type="button" class="auth-tab ${activeMode === 'signup' ? 'active' : ''}" data-mode="signup">${escapeHtml(t('signupTab'))}</button>
          </div>

          <div id="auth-error" class="check-row fail mb-2" style="display:none;"></div>

          <form id="auth-form">
            ${activeMode === 'signup' ? `
              <div class="role-picker">
                <button type="button" class="role-option ${selectedRole === 'student' ? 'selected' : ''}" data-role="student">
                  <strong>${escapeHtml(t('roleStudent'))}</strong>
                  <span>${escapeHtml(t('roleStudentSub'))}</span>
                </button>
                <button type="button" class="role-option ${selectedRole === 'graduate' ? 'selected' : ''}" data-role="graduate">
                  <strong>${escapeHtml(t('roleGraduate'))}</strong>
                  <span>${escapeHtml(t('roleGraduateSub'))}</span>
                </button>
              </div>
              <div class="field-group">
                <label for="f-name">${escapeHtml(t('fullName'))}</label>
                <input id="f-name" class="input" type="text" required placeholder="e.g., Jordan Patel" />
              </div>
              <div class="form-row">
                <div class="field-group">
                  <label for="f-field">${escapeHtml(t('fieldOfInterest'))}</label>
                  <select id="f-field" class="select">
                    ${FIELDS.map((f) => `<option value="${escapeHtml(f)}">${escapeHtml(f)}</option>`).join('')}
                  </select>
                </div>
                <div class="field-group">
                  <label for="f-edu">${escapeHtml(t('educationLevel'))}</label>
                  <input id="f-edu" class="input" type="text" placeholder="${selectedRole === 'student' ? 'High School / Undergrad' : 'B.S. / M.S. Graduate'}" />
                </div>
              </div>
            ` : ''}

            <div class="field-group">
              <label for="f-email">${escapeHtml(t('email'))}</label>
              <input id="f-email" class="input" type="email" required placeholder="you@example.edu" autocomplete="email" />
            </div>

            <div class="field-group">
              <label for="f-pass">${escapeHtml(t('password'))}</label>
              <input id="f-pass" class="input" type="password" required minlength="${activeMode === 'signup' ? 8 : 1}" placeholder="${activeMode === 'signup' ? 'At least 8 characters' : 'Enter your password'}" autocomplete="${activeMode === 'signup' ? 'new-password' : 'current-password'}" />
            </div>

            <button type="submit" class="btn btn-primary btn-block btn-lg" id="auth-submit">
              ${escapeHtml(activeMode === 'login' ? t('loginTab') : t('signupTab'))}
            </button>
          </form>

          <p style="font-size:0.77rem;color:var(--text-muted);text-align:center;margin:14px 0 0;">
            ${ICONS.shield} Your resume, assessment, and profile data stay private and are shared with mentors only with your consent.
          </p>

          <div class="demo-box">
            <div class="demo-box-title">One-Click Pilot Demo Accounts</div>
            <div class="demo-quick-grid">
              <button type="button" class="btn btn-soft btn-sm" data-demo="student@getgoodguide.org">${escapeHtml(t('demoStudent'))}</button>
              <button type="button" class="btn btn-soft btn-sm" data-demo="graduate@getgoodguide.org">${escapeHtml(t('demoGraduate'))}</button>
              <button type="button" class="btn btn-soft btn-sm" data-demo="mentor.priya@getgoodguide.org">${escapeHtml(t('demoMentor'))}</button>
            </div>
            <div style="font-size:0.72rem;color:var(--text-muted);text-align:center;margin-top:8px;">
              Demo password: <code>DemoPass123!</code>
            </div>
          </div>
        </div>
      </div>
    `;

    container.querySelectorAll('.auth-tab').forEach((btn) => {
      btn.addEventListener('click', () => {
        activeMode = btn.dataset.mode;
        draw();
      });
    });

    container.querySelectorAll('.role-option').forEach((btn) => {
      btn.addEventListener('click', () => {
        selectedRole = btn.dataset.role;
        draw();
      });
    });

    container.querySelectorAll('[data-demo]').forEach((btn) => {
      btn.addEventListener('click', () => ctx.quickDemoLogin(btn.dataset.demo));
    });

    const form = container.querySelector('#auth-form');
    const errBox = container.querySelector('#auth-error');
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      errBox.style.display = 'none';
      const submitBtn = container.querySelector('#auth-submit');
      submitBtn.disabled = true;
      try {
        if (activeMode === 'login') {
          const res = await api.post('/api/auth/login', {
            email: container.querySelector('#f-email').value.trim(),
            password: container.querySelector('#f-pass').value,
          });
          setToken(res.token);
          ctx.onAuthSuccess(res.user);
        } else {
          const res = await api.post('/api/auth/signup', {
            full_name: container.querySelector('#f-name').value.trim(),
            email: container.querySelector('#f-email').value.trim(),
            password: container.querySelector('#f-pass').value,
            role: selectedRole,
            field_of_interest: container.querySelector('#f-field').value,
            education_level: container.querySelector('#f-edu').value.trim(),
            preferred_language: getLang(),
          });
          setToken(res.token);
          ctx.toast('Welcome to Get Good Guide! Your private account is ready.', 'success');
          ctx.onAuthSuccess(res.user);
        }
      } catch (err) {
        errBox.textContent = err.message;
        errBox.style.display = 'flex';
      } finally {
        submitBtn.disabled = false;
      }
    });
  }

  draw();
}
