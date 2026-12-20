/**
 * Unified Dashboard separating Student Guidance, Job Readiness,
 * Safer Job Search, and Human Mentors with the 4-stage flow bar.
 */

import { api } from '../api.js';
import { escapeHtml, ICONS } from '../charts.js';
import { t } from '../i18n.js';

export async function renderDashboard(container, ctx) {
  container.innerHTML = `<div class="loading-block"><div class="spinner"></div><p>Loading your dashboard...</p></div>`;
  const user = ctx.user;

  let summary = {};
  try {
    const res = await api.get('/api/dashboard');
    summary = res.summary || {};
  } catch (err) {
    container.innerHTML = `<div class="card">${escapeHtml(err.message)}</div>`;
    return;
  }

  const firstName = (user.full_name || 'Learner').split(' ')[0];
  const isMentor = user.role === 'mentor';
  const topRec = summary.top_recommendation;
  const planPct = summary.action_plan_total
    ? Math.round((summary.action_plan_done / summary.action_plan_total) * 100)
    : 0;

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1>Welcome back, ${escapeHtml(firstName)}</h1>
        <p>${escapeHtml(
          isMentor
            ? 'Review mentee AI snapshots and provide personalized human guidance.'
            : 'Follow the 4-stage journey from self-discovery to resume readiness, scam-free jobs, and optional mentor review.'
        )}</p>
      </div>
      <div class="chips">
        <span class="badge badge-crimson" style="text-transform:capitalize;">${escapeHtml(user.role)}</span>
        ${user.profile?.field_of_interest ? `<span class="badge badge-neutral">${escapeHtml(user.profile.field_of_interest)}</span>` : ''}
      </div>
    </div>

    <div class="disclaimer-banner">
      ${ICONS.info}
      <div><strong>${escapeHtml(t('disclaimerLabel'))}</strong> ${escapeHtml(t('disclaimerText'))}</div>
    </div>

    ${isMentor ? `
      <div class="card card-accent card-soft mb-3">
        <div class="card-header" style="margin-bottom:8px;">
          <div>
            <h2 class="card-title">Mentor Review Queue</h2>
            <p class="card-subtitle">You have <strong>${summary.pending_reviews_count || 0}</strong> pending student/graduate review request(s).</p>
          </div>
          <button class="btn btn-primary" data-nav="mentor-portal">Open Mentor Reviews</button>
        </div>
      </div>
    ` : ''}

    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-label">Career Guidance</div>
        <div class="kpi-val">${topRec ? `${topRec.match_score}%` : '—'}</div>
        <div class="kpi-sub">${topRec ? escapeHtml(topRec.title) : 'Take the 3-part assessment'}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">ATS Resume Score</div>
        <div class="kpi-val">${summary.latest_ats_score !== null && summary.latest_ats_score !== undefined ? `${summary.latest_ats_score}` : '—'}</div>
        <div class="kpi-sub">${summary.latest_ats_score !== null && summary.latest_ats_score !== undefined ? 'Out of 100 · Upload anytime' : 'Upload PDF/DOCX/TXT resume'}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Verified Job Pool</div>
        <div class="kpi-val">${summary.verified_jobs_count || 0}</div>
        <div class="kpi-sub">${summary.scams_blocked_count || 0} scam listings auto-blocked</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Mentor Sessions</div>
        <div class="kpi-val">${summary.bookings_count || 0}</div>
        <div class="kpi-sub">Optional human expert reviews</div>
      </div>
    </div>

    <div class="card mb-3">
      <div class="card-header">
        <div>
          <h2 class="card-title">Your 4-Stage Architecture Progress</h2>
          <p class="card-subtitle">Users → Input → Explainable AI Modules → Actionable Output</p>
        </div>
      </div>
      <div class="pipeline-grid">
        <div class="pipeline-step" style="border-top:3px solid var(--success);">
          <div class="pipeline-step-num" style="background:var(--success);">1</div>
          <h3>Users &amp; Profile</h3>
          <p>Private ${escapeHtml(user.role)} account active with mentor sharing ${user.profile?.privacy_share_with_mentor ? 'enabled' : 'disabled'}.</p>
        </div>
        <div class="pipeline-step" style="border-top:3px solid ${(summary.has_assessment || summary.has_resume) ? 'var(--success)' : 'var(--crimson)'};">
          <div class="pipeline-step-num" style="background:${(summary.has_assessment || summary.has_resume) ? 'var(--success)' : 'var(--crimson)'};">2</div>
          <h3>Input Captured</h3>
          <p>${summary.has_assessment ? 'Assessment completed.' : 'Quiz pending.'} ${summary.has_resume ? 'Resume uploaded.' : 'Resume pending.'}</p>
        </div>
        <div class="pipeline-step" style="border-top:3px solid var(--crimson);">
          <div class="pipeline-step-num">3</div>
          <h3>AI Modules Ready</h3>
          <p>Explainable matcher, skill-gap analyzer, ATS scorer &amp; 8-point scam filter active.</p>
        </div>
        <div class="pipeline-step" style="border-top:3px solid var(--crimson);">
          <div class="pipeline-step-num">4</div>
          <h3>Clear Output</h3>
          <p>${summary.action_plan_total ? `Action plan: ${summary.action_plan_done}/${summary.action_plan_total} done (${planPct}%).` : 'Explore ranked paths & verified jobs.'}</p>
        </div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card card-hover card-accent">
        <div class="card-header">
          <div class="module-icon">${ICONS.compass}</div>
          <span class="badge ${summary.has_assessment ? 'badge-success' : 'badge-warn'}">${summary.has_assessment ? 'Completed' : 'Start Here'}</span>
        </div>
        <h3 class="card-title">A. Student Guidance Module</h3>
        <p class="card-subtitle mb-2">Interactive interest, personality, and ability quizzes producing ranked careers with exact "why this is recommended" reasoning and an admissions/certification action plan.</p>
        ${summary.action_plan_total ? `
          <div class="bar-row">
            <div class="bar-row-top"><span>Action Plan Progress</span><span>${planPct}%</span></div>
            <div class="progress-track"><div class="progress-fill success" style="width:${planPct}%;"></div></div>
          </div>
        ` : ''}
        <button class="btn btn-primary btn-sm mt-1" data-nav="guidance">${summary.has_assessment ? 'View Recommendations' : escapeHtml(t('startQuiz'))}</button>
      </div>

      <div class="card card-hover card-accent">
        <div class="card-header">
          <div class="module-icon">${ICONS.fileText}</div>
          <span class="badge ${summary.has_resume ? 'badge-success' : 'badge-neutral'}">${summary.has_resume ? `ATS ${summary.latest_ats_score}/100` : 'Ready'}</span>
        </div>
        <h3 class="card-title">B. Graduate Job Readiness</h3>
        <p class="card-subtitle mb-2">Upload a PDF, DOCX, or TXT resume to get an ATS score card, matched vs. missing skills visual breakdown, and specific courses &amp; projects to close every gap.</p>
        ${summary.latest_skill_match !== null && summary.latest_skill_match !== undefined ? `
          <div class="bar-row">
            <div class="bar-row-top"><span>${escapeHtml(summary.target_role_title || 'Target Role')} Skill Match</span><span>${summary.latest_skill_match}%</span></div>
            <div class="progress-track"><div class="progress-fill" style="width:${summary.latest_skill_match}%;"></div></div>
          </div>
        ` : ''}
        <button class="btn btn-primary btn-sm mt-1" data-nav="readiness">${summary.has_resume ? 'Open Readiness Report' : 'Upload Resume & Analyze'}</button>
      </div>

      <div class="card card-hover card-accent">
        <div class="card-header">
          <div class="module-icon">${ICONS.shield}</div>
          <span class="badge badge-success">${summary.verified_jobs_count || 0} Verified</span>
        </div>
        <h3 class="card-title">C. Safer Job Search</h3>
        <p class="card-subtitle mb-2">Explore verified jobs and internships linked to your recommended career paths. Our 8-point scam filter automatically flags upfront fees, fake domains, and suspicious recruiters.</p>
        <div style="display:flex;gap:8px;flex-wrap:wrap;" class="mt-2">
          <button class="btn btn-primary btn-sm" data-nav="jobs">Browse Verified Jobs</button>
          <span class="badge badge-neutral">${summary.saved_jobs_count || 0} saved/applied</span>
        </div>
      </div>

      <div class="card card-hover card-accent">
        <div class="card-header">
          <div class="module-icon">${ICONS.users}</div>
          <span class="badge badge-crimson">Optional Support</span>
        </div>
        <h3 class="card-title">D. Human Mentor Support</h3>
        <p class="card-subtitle mb-2">Pair AI speed with real human empathy. Book an experienced mentor from your field to review your assessment, skill gap, or resume score and add personalized next steps.</p>
        <div style="display:flex;gap:8px;flex-wrap:wrap;" class="mt-2">
          <button class="btn btn-primary btn-sm" data-nav="mentors">Browse Mentors</button>
          ${isMentor ? `<button class="btn btn-soft btn-sm" data-nav="mentor-portal">Mentor Review Queue</button>` : ''}
        </div>
      </div>
    </div>
  `;

  container.querySelectorAll('[data-nav]').forEach((btn) => {
    btn.addEventListener('click', () => ctx.navigate(btn.dataset.nav));
  });
}
