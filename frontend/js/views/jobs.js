/**
 * C. Safer Job Search Module
 * Verified job matching linked to career guidance + 8-point anti-scam filter
 * + Live "Check Any Job Listing" security scanner.
 */

import { api } from '../api.js';
import { escapeHtml, ICONS } from '../charts.js';
import { t } from '../i18n.js';

let FIELDS = [
  'All',
  'Engineering & CS',
  'Business & Finance',
  'Healthcare & Life Sciences',
  'Design & Creative Media',
  'Arts & Humanities',
];

function statusBadge(status, score) {
  if (status === 'verified') {
    return `<span class="badge badge-success">✓ Verified · ${score}/100</span>`;
  }
  if (status === 'review') {
    return `<span class="badge badge-warn">! Needs Review · ${score}/100</span>`;
  }
  return `<span class="badge badge-danger">✕ Scam Flagged · ${score}/100</span>`;
}

function renderChecksList(checks = []) {
  return `
    <div class="check-list">
      ${checks.map((c) => {
        const icon = c.status === 'pass' ? '✓' : c.status === 'warn' ? '!' : '✕';
        return `
          <div class="check-row ${escapeHtml(c.status)}">
            <span class="check-icon">${icon}</span>
            <div>
              <strong>${escapeHtml(c.name)}</strong>
              <div style="font-size:0.81rem;color:var(--text-secondary);margin-top:2px;">${escapeHtml(c.detail)}</div>
            </div>
          </div>
        `;
      }).join('')}
    </div>
  `;
}

export async function renderJobs(container, ctx) {
  try {
    const ov = await api.get('/api/public/overview');
    if (ov.stats?.fields?.length) FIELDS = ['All', ...ov.stats.fields];
  } catch {
    // keep default
  }
  let state = {
    field: 'All',
    type: 'All',
    q: '',
    includeFlagged: false,
    recommendedOnly: false,
  };
  let jobs = [];
  let stats = { verified: 0, review: 0, scam_flagged: 0 };

  async function loadJobs() {
    const params = new URLSearchParams();
    if (state.field !== 'All') params.set('field', state.field);
    if (state.type !== 'All') params.set('type', state.type);
    if (state.q.trim()) params.set('q', state.q.trim());
    if (state.includeFlagged) params.set('include_flagged', '1');
    if (state.recommendedOnly) params.set('recommended_only', '1');

    const res = await api.get(`/api/jobs?${params.toString()}`);
    jobs = res.jobs || [];
    stats = res.stats || stats;
  }

  function openAuditModal(job) {
    ctx.openModal({
      title: `Trust & Scam Check: ${job.company}`,
      subtitle: `${job.title} · Domain: ${job.company_domain} · Email: ${job.contact_email}`,
      bodyHtml: `
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:14px;flex-wrap:wrap;gap:8px;">
          ${statusBadge(job.status, job.trust_score)}
          <span style="font-size:0.82rem;color:var(--text-muted);">${(job.scam_checks || []).filter((c) => c.status === 'pass').length} / ${(job.scam_checks || []).length} checks passed</span>
        </div>
        ${renderChecksList(job.scam_checks || [])}
        <div class="disclaimer-banner mt-2" style="margin-bottom:0;">
          ${ICONS.info}
          <div><strong>Safety reminder:</strong> Never pay registration/training fees or send bank details before a verified contract.</div>
        </div>
      `,
    });
  }

  function openLiveScanner() {
    ctx.openModal({
      title: 'Live Job Scam Checker',
      subtitle: 'Paste any external job listing details to run all 8 transparent safety checks.',
      bodyHtml: `
        <form id="live-check-form">
          <div class="form-row">
            <div class="field-group">
              <label>Job Title</label>
              <input class="input" id="sc-title" placeholder="e.g., Remote Data Entry Clerk" required />
            </div>
            <div class="field-group">
              <label>Company Name</label>
              <input class="input" id="sc-company" placeholder="e.g., Acme Corp" required />
            </div>
          </div>
          <div class="form-row">
            <div class="field-group">
              <label>Company Domain</label>
              <input class="input" id="sc-domain" placeholder="e.g., acmecorp.com or fastjobs.xyz" />
            </div>
            <div class="field-group">
              <label>Recruiter Email</label>
              <input class="input" id="sc-email" placeholder="e.g., hr@acmecorp.com or boss@gmail.com" />
            </div>
          </div>
          <div class="field-group">
            <label>Advertised Salary / Pay</label>
            <input class="input" id="sc-salary" placeholder="e.g., $25/hr or $5,000 per week no experience" />
          </div>
          <div class="field-group">
            <label>Job Description / Message</label>
            <textarea class="textarea" id="sc-desc" required placeholder="Paste the job post, WhatsApp/Telegram message, or email text..."></textarea>
          </div>
          <button type="submit" class="btn btn-primary btn-block">${ICONS.shield} Run 8-Point Scam Analysis</button>
        </form>
        <div id="live-check-result" class="mt-2"></div>
      `,
      onBind: (modalEl) => {
        modalEl.querySelector('#live-check-form').addEventListener('submit', async (e) => {
          e.preventDefault();
          const resBox = modalEl.querySelector('#live-check-result');
          resBox.innerHTML = `<div class="loading-block"><div class="spinner"></div></div>`;
          try {
            const resp = await api.post('/api/jobs/check', {
              title: modalEl.querySelector('#sc-title').value,
              company: modalEl.querySelector('#sc-company').value,
              company_domain: modalEl.querySelector('#sc-domain').value,
              contact_email: modalEl.querySelector('#sc-email').value,
              salary_text: modalEl.querySelector('#sc-salary').value,
              description: modalEl.querySelector('#sc-desc').value,
              verified_employer: false,
            });
            const r = resp.result;
            resBox.innerHTML = `
              <div style="border-top:1px solid var(--border);padding-top:14px;">
                <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;">
                  <strong>Analysis Result</strong>
                  ${statusBadge(r.status, r.trust_score)}
                </div>
                ${renderChecksList(r.scam_checks)}
              </div>
            `;
          } catch (err) {
            resBox.innerHTML = `<div class="check-row fail">${escapeHtml(err.message)}</div>`;
          }
        });
      },
    });
  }

  function draw() {
    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1>${escapeHtml(t('navJobs'))}</h1>
          <p>Verified jobs and internships linked to your guidance—protected by our automated 8-point scam filter.</p>
        </div>
        <button class="btn btn-primary" id="open-scanner-btn">${ICONS.shield} ${escapeHtml(t('checkSuspiciousJob'))}</button>
      </div>

      <div class="kpi-grid" style="grid-template-columns:repeat(3,minmax(0,1fr));">
        <div class="kpi-card">
          <div class="kpi-label">Verified Safe Listings</div>
          <div class="kpi-val" style="color:var(--success);">${stats.verified}</div>
          <div class="kpi-sub">Passed domain, email &amp; zero-fee checks</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Needs Manual Review</div>
          <div class="kpi-val" style="color:var(--warn);">${stats.review}</div>
          <div class="kpi-sub">Minor warnings flagged transparently</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Scams Auto-Blocked</div>
          <div class="kpi-val" style="color:var(--danger);">${stats.scam_flagged}</div>
          <div class="kpi-sub">Hidden by default for your safety</div>
        </div>
      </div>

      <div class="filter-bar">
        <input type="text" class="input" id="job-search" placeholder="Search role, company, location..." value="${escapeHtml(state.q)}" />
        <select class="select" id="job-field">
          ${FIELDS.map((f) => `<option value="${escapeHtml(f)}" ${state.field === f ? 'selected' : ''}>${escapeHtml(f === 'All' ? 'All Fields' : f)}</option>`).join('')}
        </select>
        <select class="select" id="job-type">
          ${['All', 'Full-time', 'Internship', 'Fellowship', 'Part-time'].map((jt) => `<option value="${jt}" ${state.type === jt ? 'selected' : ''}>${jt === 'All' ? 'All Types' : jt}</option>`).join('')}
        </select>
        <label class="toggle-label">
          <input type="checkbox" id="job-rec-only" ${state.recommendedOnly ? 'checked' : ''} />
          Matched to my guidance
        </label>
        <label class="toggle-label">
          <input type="checkbox" id="job-flagged" ${state.includeFlagged ? 'checked' : ''} />
          ${escapeHtml(t('scamFilterLabel'))}
        </label>
      </div>

      <div class="stack" id="jobs-list">
        ${jobs.length ? jobs.map((j) => {
          const passedCount = (j.scam_checks || []).filter((c) => c.status === 'pass').length;
          const totalChecks = (j.scam_checks || []).length;
          return `
            <div class="card job-card status-${escapeHtml(j.status)}">
              <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:14px;flex-wrap:wrap;">
                <div style="flex:1;min-width:240px;">
                  <div class="chips mb-1">
                    ${statusBadge(j.status, j.trust_score)}
                    ${j.matches_guidance ? `<span class="badge badge-crimson">${ICONS.sparkles} Matches Your Guidance</span>` : ''}
                    <span class="badge badge-neutral">${escapeHtml(j.field)}</span>
                    <span class="badge badge-neutral">${escapeHtml(j.job_type)}</span>
                  </div>
                  <h3 style="font-size:1.12rem;margin-top:6px;">${escapeHtml(j.title)}</h3>
                  <div class="job-meta">
                    <strong>${escapeHtml(j.company)}</strong>
                    <span>${escapeHtml(j.location)}</span>
                    <span>${escapeHtml(j.salary_text)}</span>
                    <span>Checks: <strong>${passedCount}/${totalChecks} passed</strong></span>
                  </div>
                </div>
                <div style="display:flex;gap:8px;flex-wrap:wrap;">
                  <button class="btn btn-secondary btn-sm" data-audit="${j.id}">View Security Checks</button>
                  ${j.status !== 'scam_flagged' ? `
                    <button class="btn ${j.saved_state === 'saved' ? 'btn-soft' : 'btn-secondary'} btn-sm" data-save="${j.id}" data-state="${j.saved_state === 'saved' ? 'none' : 'saved'}">
                      ${j.saved_state === 'saved' ? 'Saved' : 'Save'}
                    </button>
                    <button class="btn ${j.saved_state === 'applied' ? 'btn-soft' : 'btn-primary'} btn-sm" data-save="${j.id}" data-state="${j.saved_state === 'applied' ? 'saved' : 'applied'}">
                      ${j.saved_state === 'applied' ? '✓ Applied' : 'Mark Applied'}
                    </button>
                  ` : `<span class="badge badge-danger">Blocked for Safety</span>`}
                </div>
              </div>
              <p style="font-size:0.88rem;color:var(--text-secondary);margin:8px 0 10px;">${escapeHtml(j.description)}</p>
              <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
                <div class="chips">${(j.requirements || []).map((req) => `<span class="chip">${escapeHtml(req)}</span>`).join('')}</div>
                <span style="font-size:0.78rem;color:var(--text-muted);">Contact: ${escapeHtml(j.contact_email)}</span>
              </div>
            </div>
          `;
        }).join('') : `
          <div class="empty-state">
            <h3>No jobs match your filters</h3>
            <p>Try widening your search, switching fields, or turning off "Matched to my guidance".</p>
          </div>
        `}
      </div>
    `;

    container.querySelector('#open-scanner-btn').addEventListener('click', openLiveScanner);
    container.querySelector('#job-field').addEventListener('change', async (e) => { state.field = e.target.value; await loadJobs(); draw(); });
    container.querySelector('#job-type').addEventListener('change', async (e) => { state.type = e.target.value; await loadJobs(); draw(); });
    container.querySelector('#job-flagged').addEventListener('change', async (e) => { state.includeFlagged = e.target.checked; await loadJobs(); draw(); });
    container.querySelector('#job-rec-only').addEventListener('change', async (e) => { state.recommendedOnly = e.target.checked; await loadJobs(); draw(); });

    let searchTimer = null;
    const searchEl = container.querySelector('#job-search');
    searchEl.addEventListener('input', (e) => {
      state.q = e.target.value;
      clearTimeout(searchTimer);
      searchTimer = setTimeout(async () => {
        await loadJobs();
        draw();
        const nextSearch = container.querySelector('#job-search');
        if (nextSearch) { nextSearch.focus(); nextSearch.setSelectionRange(state.q.length, state.q.length); }
      }, 260);
    });

    container.querySelectorAll('[data-audit]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const job = jobs.find((x) => x.id === Number(btn.dataset.audit));
        if (job) openAuditModal(job);
      });
    });

    container.querySelectorAll('[data-save]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        try {
          const res = await api.post(`/api/jobs/${btn.dataset.save}/save`, { state: btn.dataset.state });
          const target = jobs.find((x) => x.id === Number(btn.dataset.save));
          if (target) target.saved_state = res.saved_state;
          ctx.toast(
            res.saved_state === 'applied' ? 'Tracked as applied!' : res.saved_state === 'saved' ? 'Job saved to your list.' : 'Removed from saved.',
            'success'
          );
          draw();
        } catch (err) {
          ctx.toast(err.message, 'error');
        }
      });
    });
  }

  container.innerHTML = `<div class="loading-block"><div class="spinner"></div><p>Running scam checks on listings...</p></div>`;
  try {
    await loadJobs();
    draw();
  } catch (err) {
    container.innerHTML = `<div class="card">${escapeHtml(err.message)}</div>`;
  }
}
