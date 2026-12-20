/**
 * Public landing page showcasing Get Good Guide's 4-stage architecture,
 * explainability promise, and one-click pilot demo access.
 */

import { api } from '../api.js';
import { escapeHtml, ICONS } from '../charts.js';
import { t } from '../i18n.js';

export async function renderLanding(container, ctx) {
  let stats = {
    careers_count: 12,
    courses_count: 20,
    verified_jobs_count: 12,
    scams_blocked_count: 3,
    mentors_count: 7,
    fields: ['Engineering & CS', 'Business & Finance', 'Healthcare & Life Sciences', 'Design & Creative Media', 'Arts & Humanities'],
  };
  try {
    const res = await api.get('/api/public/overview');
    if (res.stats) stats = res.stats;
  } catch {
    // Fallback to initial values
  }

  container.innerHTML = `
    <div class="landing-wrap">
      <section class="hero">
        <div>
          <div class="hero-eyebrow">${ICONS.sparkles} ${escapeHtml(t('heroEyebrow'))}</div>
          <h1>${t('heroTitle')}</h1>
          <p class="hero-desc">${escapeHtml(t('heroDesc'))}</p>
          <div class="hero-actions">
            <button class="btn btn-primary btn-lg" data-nav="signup">${escapeHtml(t('getStarted'))}</button>
            <button class="btn btn-secondary btn-lg" data-nav="login">${escapeHtml(t('signIn'))}</button>
          </div>
          <div class="hero-trust-row">
            <span>${ICONS.check} Reasoning shown for every career</span>
            <span>${ICONS.shield} 8-point anti-scam job filter</span>
            <span>${ICONS.users} Optional human mentor review</span>
          </div>
        </div>

        <div class="hero-panel">
          <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:14px;">
            <strong style="font-size:0.95rem;">Pilot-Ready Platform Snapshot</strong>
            <span class="badge badge-success">Live Database</span>
          </div>
          <div class="hero-stat-grid">
            <div class="hero-stat">
              <strong>${stats.careers_count}</strong>
              <span>Career Paths Mapped</span>
            </div>
            <div class="hero-stat">
              <strong>${stats.courses_count}</strong>
              <span>Curated Courses</span>
            </div>
            <div class="hero-stat">
              <strong>${stats.verified_jobs_count}</strong>
              <span>Verified Jobs &amp; Internships</span>
            </div>
            <div class="hero-stat">
              <strong>${stats.mentors_count}</strong>
              <span>Active Field Mentors</span>
            </div>
          </div>
          <div class="chips" style="margin-bottom:14px;">
            ${stats.fields.map((f) => `<span class="chip chip-crimson">${escapeHtml(f)}</span>`).join('')}
          </div>
          <div class="why-box" style="margin:0;">
            <div class="why-box-title">${ICONS.sparkles} ${escapeHtml(t('whyRecommended'))}</div>
            <div style="font-size:0.83rem;color:#524A47;">
              Every recommendation connects <strong>Interests + Personality + Ability</strong> directly to your degree, skill-gap plan, and scam-free jobs—never a black box.
            </div>
          </div>
        </div>
      </section>

      <div class="disclaimer-banner">
        ${ICONS.info}
        <div><strong>${escapeHtml(t('disclaimerLabel'))}</strong> ${escapeHtml(t('disclaimerText'))}</div>
      </div>

      <section class="flow-section">
        <div class="section-head">
          <h2>${escapeHtml(t('pipelineTitle'))}</h2>
          <p>${escapeHtml(t('pipelineDesc'))}</p>
        </div>
        <div class="pipeline-grid">
          <div class="pipeline-step">
            <div class="pipeline-step-num">1</div>
            <h3>${escapeHtml(t('s1Title'))}</h3>
            <p>${escapeHtml(t('s1Desc'))}</p>
          </div>
          <div class="pipeline-step">
            <div class="pipeline-step-num">2</div>
            <h3>${escapeHtml(t('s2Title'))}</h3>
            <p>${escapeHtml(t('s2Desc'))}</p>
          </div>
          <div class="pipeline-step">
            <div class="pipeline-step-num">3</div>
            <h3>${escapeHtml(t('s3Title'))}</h3>
            <p>${escapeHtml(t('s3Desc'))}</p>
          </div>
          <div class="pipeline-step">
            <div class="pipeline-step-num">4</div>
            <h3>${escapeHtml(t('s4Title'))}</h3>
            <p>${escapeHtml(t('s4Desc'))}</p>
          </div>
        </div>
      </section>

      <section class="flow-section">
        <div class="section-head">
          <h2>Four Connected Modules Across Every Field</h2>
          <p>Designed for both school/college students exploring options and graduates landing safe, verified roles.</p>
        </div>
        <div class="module-grid">
          <div class="card module-card">
            <div class="module-icon">${ICONS.compass}</div>
            <div>
              <h3 class="card-title">A. Student Guidance Module</h3>
              <p class="card-subtitle">Interactive interest, personality, and ability quizzes feeding an explainable career &amp; course recommendation engine plus a trackable admissions &amp; certification action plan.</p>
            </div>
          </div>
          <div class="card module-card">
            <div class="module-icon">${ICONS.fileText}</div>
            <div>
              <h3 class="card-title">B. Graduate Job Readiness</h3>
              <p class="card-subtitle">Real PDF/DOCX/TXT resume upload, 5-dimension ATS scorer, and visual Skill-Gap Analyzer linking each missing skill to concrete courses and portfolio projects.</p>
            </div>
          </div>
          <div class="card module-card">
            <div class="module-icon">${ICONS.shield}</div>
            <div>
              <h3 class="card-title">C. Safer Job Search &amp; Scam Filter</h3>
              <p class="card-subtitle">Verified jobs matched directly to your recommended careers—protected by an 8-check scam filter with trust badges and an on-demand listing checker.</p>
            </div>
          </div>
          <div class="card module-card">
            <div class="module-icon">${ICONS.users}</div>
            <div>
              <h3 class="card-title">D. Optional Human Mentors</h3>
              <p class="card-subtitle">Browse and book mentors across CS, Business, Healthcare, Design, and Arts. Share your AI snapshot securely so mentors can add personalized human guidance.</p>
            </div>
          </div>
        </div>
      </section>

      <section class="demo-strip">
        <div style="max-width:520px;">
          <h3>${escapeHtml(t('demoTitle'))}</h3>
          <p>${escapeHtml(t('demoDesc'))}</p>
          <p style="font-size:0.78rem;opacity:0.8;margin-top:8px;">All demo accounts use seeded private data—switch roles anytime.</p>
        </div>
        <div class="demo-btns">
          <button class="btn btn-white" data-demo="student@getgoodguide.org">${escapeHtml(t('demoStudent'))}</button>
          <button class="btn btn-outline-white" data-demo="graduate@getgoodguide.org">${escapeHtml(t('demoGraduate'))}</button>
          <button class="btn btn-outline-white" data-demo="mentor.priya@getgoodguide.org">${escapeHtml(t('demoMentor'))}</button>
        </div>
      </section>
    </div>
  `;

  container.querySelectorAll('[data-nav]').forEach((btn) => {
    btn.addEventListener('click', () => ctx.navigate(btn.dataset.nav));
  });
  container.querySelectorAll('[data-demo]').forEach((btn) => {
    btn.addEventListener('click', () => ctx.quickDemoLogin(btn.dataset.demo));
  });
}
