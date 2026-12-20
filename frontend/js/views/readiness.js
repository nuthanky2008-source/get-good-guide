/**
 * B. Graduate Job Readiness Module
 * Target Role -> Resume Upload (PDF/DOCX/TXT or paste) -> ATS Scorer + Skill-Gap Analyzer
 */

import { api } from '../api.js';
import { escapeHtml, ICONS, scoreGaugeSvg } from '../charts.js';
import { t } from '../i18n.js';

export async function renderReadiness(container, ctx) {
  container.innerHTML = `<div class="loading-block"><div class="spinner"></div><p>Loading Job Readiness studio...</p></div>`;

  let careers = [];
  let latestResume = null;
  let history = [];
  let skillGap = null;
  let selectedRoleId = ctx.user?.profile?.target_role_id || null;
  let selectedFile = null;
  let linkedinFile = null;
  let linkedinUrl = ctx.user?.profile?.linkedin_url || '';
  let linkedinText = '';
  let uploadTab = 'file';

  try {
    const [cRes, rRes] = await Promise.all([
      api.get('/api/careers'),
      api.get('/api/readiness/latest'),
    ]);
    careers = cRes.careers || [];
    latestResume = rRes.latest_resume;
    history = rRes.resume_history || [];
    skillGap = rRes.latest_skill_gap;
    if (!selectedRoleId && skillGap) selectedRoleId = skillGap.target_role_id;
    if (!selectedRoleId && careers.length) selectedRoleId = careers[0].id;
  } catch (err) {
    container.innerHTML = `<div class="card">${escapeHtml(err.message)}</div>`;
    return;
  }

  function draw() {
    const fb = latestResume?.feedback || {};
    const breakdown = latestResume?.breakdown || fb.breakdown || [];
    const matchedSkills = skillGap?.matched_skills || [];
    const missingSkills = skillGap?.missing_skills || [];
    const niceMissing = skillGap?.nice_missing || [];
    const suggestions = skillGap?.suggestions || [];

    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1>${escapeHtml(t('navReadiness'))}</h1>
          <p>Compare your skills against any target role and score your resume with transparent ATS feedback.</p>
        </div>
        <button class="btn btn-soft btn-sm" data-nav="mentors">Ask a Mentor to Review</button>
      </div>

      <div class="disclaimer-banner">
        ${ICONS.info}
        <div><strong>${escapeHtml(t('disclaimerLabel'))}</strong> ${escapeHtml(t('disclaimerText'))}</div>
      </div>

      <!-- Input Panel -->
      <div class="card card-accent mb-3">
        <div class="form-row" style="align-items:end;margin-bottom:14px;">
          <div class="field-group" style="margin:0;">
            <label for="target-role-select">Target Role for Skill-Gap &amp; ATS Scoring</label>
            <select id="target-role-select" class="select">
              ${careers.map((c) => `<option value="${c.id}" ${Number(selectedRoleId) === c.id ? 'selected' : ''}>${escapeHtml(c.title)} — ${escapeHtml(c.field)}</option>`).join('')}
            </select>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button class="btn btn-secondary" id="recompute-gap-btn">Run Skill-Gap Check</button>
          </div>
        </div>

        <div class="tabs" style="margin-bottom:14px;">
          <button class="tab-btn ${uploadTab === 'file' ? 'active' : ''}" data-utab="file">Upload PDF / DOCX / TXT</button>
          <button class="tab-btn ${uploadTab === 'text' ? 'active' : ''}" data-utab="text">Paste Resume Text</button>
          <button class="tab-btn ${uploadTab === 'linkedin' ? 'active' : ''}" data-utab="linkedin">${ICONS.linkedin} ${escapeHtml(t('connectLinkedIn'))}</button>
        </div>

        ${uploadTab === 'file' ? `
          <div class="dropzone" id="resume-dropzone">
            <div style="color:var(--crimson);">${ICONS.upload}</div>
            <strong>${selectedFile ? escapeHtml(selectedFile.name) : escapeHtml(t('uploadResume'))}</strong>
            <span>${selectedFile ? `${Math.round(selectedFile.size / 1024)} KB selected · Click to change` : 'Drag & drop or click to choose a file (max 5 MB). Stored privately to your account.'}</span>
            <input type="file" id="resume-file-input" accept=".pdf,.docx,.txt,.md" hidden />
          </div>
        ` : uploadTab === 'text' ? `
          <div class="field-group">
            <label for="resume-paste">Paste your resume content</label>
            <textarea id="resume-paste" class="textarea" style="min-height:150px;" placeholder="Paste your summary, education, experience bullets, projects, and skills here..."></textarea>
          </div>
        ` : `
          <div style="background:#F0F6FC;border:1px solid #BFDBFE;border-radius:12px;padding:14px;margin-bottom:12px;font-size:0.84rem;color:#1E3A8A;">
            <strong>Privacy-First LinkedIn Check:</strong> Connect your LinkedIn profile URL along with either your official LinkedIn PDF export (<em>LinkedIn → Profile → More → Save to PDF</em>) or your Headline, About, Experience &amp; Skills. We never ask for your LinkedIn password or scrape private accounts.
          </div>
          <div class="field-group">
            <label for="li-url">LinkedIn Profile URL</label>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <input id="li-url" class="input" type="url" style="flex:1;min-width:220px;" value="${escapeHtml(linkedinUrl)}" placeholder="https://www.linkedin.com/in/your-name" />
              <button type="button" class="btn btn-soft btn-sm" id="li-sample-btn">Load Sample LinkedIn Data</button>
            </div>
          </div>
          <div class="form-row">
            <div class="field-group">
              <label for="li-pdf">Option A: LinkedIn "Save to PDF" Export</label>
              <input id="li-pdf" class="input" type="file" accept=".pdf,.txt" />
              <span class="field-hint">${linkedinFile ? `Selected: ${escapeHtml(linkedinFile.name)}` : 'Exported straight from your LinkedIn profile menu.'}</span>
            </div>
            <div class="field-group">
              <label for="li-text">Option B: Paste Headline, About &amp; Skills</label>
              <textarea id="li-text" class="textarea" style="min-height:92px;" placeholder="Headline: Final-Year CS Student | Python &amp; SQL&#10;About: Built web apps...&#10;Skills: Python, Git, Communication">${escapeHtml(linkedinText)}</textarea>
            </div>
          </div>
        `}

        <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;margin-top:14px;flex-wrap:wrap;">
          <span class="field-hint">Tip: You can also update your profile skills in <strong>Profile &amp; Privacy</strong>.</span>
          <button class="btn btn-primary" id="analyze-btn">${ICONS.sparkles} ${escapeHtml(t('analyzeResume'))}</button>
        </div>
      </div>

      ${(latestResume || skillGap) ? `
        <div class="grid-2 mb-3">
          <!-- ATS Resume Scorer Card -->
          <div class="card">
            <div class="card-header">
              <div>
                <h2 class="card-title">ATS Resume Score Card</h2>
                <p class="card-subtitle">${latestResume ? escapeHtml(latestResume.filename) : 'Upload a resume to generate a score'}</p>
              </div>
              ${latestResume ? `<span class="badge ${latestResume.ats_score >= 75 ? 'badge-success' : latestResume.ats_score >= 55 ? 'badge-warn' : 'badge-danger'}">${escapeHtml(fb.grade || 'Scored')}</span>` : ''}
            </div>
            ${latestResume ? `
              <div style="display:grid;grid-template-columns:140px 1fr;gap:18px;align-items:center;margin-bottom:16px;" class="ats-top-grid">
                <div>
                  ${scoreGaugeSvg(latestResume.ats_score, 'ATS / 100', 128)}
                  <div style="text-align:center;font-size:0.77rem;color:var(--text-muted);margin-top:6px;">${fb.word_count || 0} words parsed</div>
                </div>
                <div>
                  ${breakdown.map((b) => {
                    const pct = b.max ? Math.round((b.score / b.max) * 100) : 0;
                    return `
                      <div class="bar-row">
                        <div class="bar-row-top"><span>${escapeHtml(b.label)}</span><span>${b.score}/${b.max}</span></div>
                        <div class="progress-track"><div class="progress-fill ${pct >= 75 ? 'success' : pct >= 50 ? '' : 'warn'}" style="width:${pct}%;"></div></div>
                      </div>
                    `;
                  }).join('')}
                </div>
              </div>

              <div class="why-box">
                <div class="why-box-title">${ICONS.sparkles} Actionable ATS Improvements</div>
                <ul>
                  ${(fb.improvements || []).map((imp) => `<li>${escapeHtml(imp)}</li>`).join('')}
                </ul>
              </div>

              <div class="grid-2 mt-2" style="gap:12px;">
                <div style="padding:12px;background:var(--success-bg);border:1px solid var(--success-border);border-radius:10px;">
                  <strong style="font-size:0.8rem;color:var(--success);text-transform:uppercase;">Strengths</strong>
                  <ul style="margin:6px 0 0;padding-left:16px;font-size:0.83rem;">
                    ${(fb.strengths || []).map((s) => `<li>${escapeHtml(s)}</li>`).join('')}
                  </ul>
                </div>
                <div style="padding:12px;background:var(--danger-bg);border:1px solid var(--danger-border);border-radius:10px;">
                  <strong style="font-size:0.8rem;color:var(--danger);text-transform:uppercase;">Areas to Fix</strong>
                  <ul style="margin:6px 0 0;padding-left:16px;font-size:0.83rem;">
                    ${(fb.weaknesses || []).map((w) => `<li>${escapeHtml(w)}</li>`).join('')}
                  </ul>
                </div>
              </div>

              ${(fb.linkedin_checklist && fb.linkedin_checklist.length) ? `
                <div class="mt-2" style="padding:12px;background:#F0F6FC;border:1px solid #BFDBFE;border-radius:10px;">
                  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;flex-wrap:wrap;gap:6px;">
                    <strong style="font-size:0.84rem;color:#1E40AF;">${ICONS.linkedin} LinkedIn Profile Audit (${fb.linkedin_completeness || 0}%)</strong>
                    <a href="${escapeHtml(fb.linkedin_url || '#')}" target="_blank" rel="noopener noreferrer" style="font-size:0.78rem;font-weight:700;">Open Profile →</a>
                  </div>
                  ${fb.linkedin_checklist.map((item) => `
                    <div style="font-size:0.81rem;margin-bottom:4px;color:${item.done ? '#0F766E' : '#991B1B'};">
                      <strong>${item.done ? '✓' : '!'} ${escapeHtml(item.item)}:</strong> <span style="color:var(--text-secondary);">${escapeHtml(item.tip)}</span>
                    </div>
                  `).join('')}
                </div>
              ` : ''}

              ${(fb.missing_keywords && fb.missing_keywords.length) ? `
                <div class="mt-2">
                  <strong style="font-size:0.83rem;">Missing Role Keywords:</strong>
                  <div class="chips mt-1">${fb.missing_keywords.map((k) => `<span class="chip chip-miss">${escapeHtml(k)}</span>`).join('')}</div>
                </div>
              ` : ''}
            ` : `<div class="empty-state"><p>Upload a resume above to unlock your 5-pillar ATS score card.</p></div>`}
          </div>

          <!-- Skill-Gap Visual Breakdown Card -->
          <div class="card">
            <div class="card-header">
              <div>
                <h2 class="card-title">Skill-Gap Breakdown</h2>
                <p class="card-subtitle">${skillGap ? escapeHtml(skillGap.target_role_title) : 'Select a role to compare skills'}</p>
              </div>
              ${skillGap ? `<span class="badge badge-crimson">${skillGap.match_percent}% Ready</span>` : ''}
            </div>
            ${skillGap ? `
              <div style="margin-bottom:14px;">
                ${scoreGaugeSvg(skillGap.match_percent, 'Skill Match', 124)}
                <p style="font-size:0.86rem;color:var(--text-secondary);text-align:center;margin:10px 0 0;">${escapeHtml(skillGap.explanation || '')}</p>
              </div>

              <div class="mb-2">
                <strong style="font-size:0.84rem;color:var(--success);">Matching Skills (${matchedSkills.length})</strong>
                <div class="chips mt-1">
                  ${matchedSkills.length
                    ? matchedSkills.map((s) => `<span class="chip chip-match">✓ ${escapeHtml(s)}</span>`).join('')
                    : `<span class="field-hint">None matched yet—add skills in your profile or upload a resume.</span>`}
                </div>
              </div>

              <div class="mb-2">
                <strong style="font-size:0.84rem;color:var(--danger);">Missing Core Skills (${missingSkills.length})</strong>
                <div class="chips mt-1">
                  ${missingSkills.length
                    ? missingSkills.map((s) => `<span class="chip chip-miss">! ${escapeHtml(s)}</span>`).join('')
                    : `<span class="badge badge-success">All core required skills covered!</span>`}
                </div>
              </div>

              ${niceMissing.length ? `
                <div>
                  <strong style="font-size:0.84rem;color:var(--warn);">Bonus Differentiator Skills (${niceMissing.length})</strong>
                  <div class="chips mt-1">
                    ${niceMissing.map((s) => `<span class="chip">${escapeHtml(s)}</span>`).join('')}
                  </div>
                </div>
              ` : ''}
            ` : `<div class="empty-state"><p>Click "Run Skill-Gap Check" to see matched vs. missing skills.</p></div>`}
          </div>
        </div>

        ${suggestions.length ? `
          <div class="card mb-3">
            <div class="card-header">
              <div>
                <h2 class="card-title">Courses &amp; Portfolio Projects to Close Your Skill Gaps</h2>
                <p class="card-subtitle">Each suggestion explains why it matters for your target role.</p>
              </div>
              <button class="btn btn-soft btn-sm" data-nav="jobs">Find Matching Verified Jobs</button>
            </div>
            <div class="grid-2">
              ${suggestions.map((sg) => `
                <div style="border:1px solid var(--border);border-radius:14px;padding:16px;background:var(--bg);">
                  <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:6px;">
                    <h3 style="font-size:1rem;">${escapeHtml(sg.skill)}</h3>
                    <span class="badge ${sg.priority === 'High' ? 'badge-danger' : 'badge-warn'}">${escapeHtml(sg.priority)} Priority</span>
                  </div>
                  <p style="font-size:0.83rem;color:var(--text-secondary);margin:0 0 10px;">${escapeHtml(sg.reason)}</p>
                  ${(sg.courses || []).map((c) => `
                    <div style="background:var(--surface);border:1px solid var(--border);border-radius:9px;padding:9px 11px;margin-bottom:7px;font-size:0.83rem;">
                      <span class="badge badge-crimson" style="font-size:0.68rem;">Course</span>
                      <strong style="margin-left:5px;">${escapeHtml(c.title)}</strong>
                      <div style="color:var(--text-muted);font-size:0.78rem;margin-top:2px;">${escapeHtml(c.provider)} · ${escapeHtml(c.duration)} · ${c.is_free ? 'Free' : 'Certificate'}</div>
                    </div>
                  `).join('')}
                  ${(sg.projects || []).map((p) => `
                    <div style="background:var(--surface);border:1px solid var(--border);border-radius:9px;padding:9px 11px;font-size:0.83rem;">
                      <span class="badge badge-success" style="font-size:0.68rem;">Project</span>
                      <strong style="margin-left:5px;">${escapeHtml(p.title)}</strong>
                      <div style="color:var(--text-secondary);font-size:0.79rem;margin-top:3px;">${escapeHtml(p.summary)}</div>
                    </div>
                  `).join('')}
                </div>
              `).join('')}
            </div>
          </div>
        ` : ''}

        ${history.length ? `
          <div class="card">
            <h3 class="card-title mb-2">Private Resume Upload History</h3>
            <div class="stack" style="gap:8px;">
              ${history.map((h) => `
                <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 14px;border:1px solid var(--border);border-radius:10px;flex-wrap:wrap;">
                  <div>
                    <strong style="font-size:0.9rem;">${escapeHtml(h.filename)}</strong>
                    <div style="font-size:0.78rem;color:var(--text-muted);">Uploaded ${escapeHtml((h.created_at || '').slice(0, 10))}</div>
                  </div>
                  <div style="display:flex;align-items:center;gap:10px;">
                    <span class="badge badge-crimson">ATS ${h.ats_score}/100</span>
                    <button class="btn btn-danger-ghost btn-sm" data-del-resume="${h.id}">Delete</button>
                  </div>
                </div>
              `).join('')}
            </div>
          </div>
        ` : ''}
      ` : `
        <div class="empty-state">
          <div style="color:var(--crimson);">${ICONS.fileText}</div>
          <h3>Ready to evaluate your resume?</h3>
          <p>Select a target role and upload your PDF, DOCX, or TXT resume (or paste text) to receive a transparent ATS score card and visual skill-gap plan.</p>
        </div>
      `}
    `;

    // Wire events
    container.querySelectorAll('[data-nav]').forEach((btn) => {
      btn.addEventListener('click', () => ctx.navigate(btn.dataset.nav));
    });

    container.querySelector('#target-role-select').addEventListener('change', (e) => {
      selectedRoleId = Number(e.target.value);
    });

    container.querySelectorAll('[data-utab]').forEach((btn) => {
      btn.addEventListener('click', () => {
        uploadTab = btn.dataset.utab;
        draw();
      });
    });

    const dz = container.querySelector('#resume-dropzone');
    const fi = container.querySelector('#resume-file-input');
    if (dz && fi) {
      dz.addEventListener('click', () => fi.click());
      fi.addEventListener('change', () => {
        if (fi.files && fi.files[0]) {
          selectedFile = fi.files[0];
          draw();
        }
      });
      dz.addEventListener('dragover', (e) => { e.preventDefault(); dz.classList.add('dragover'); });
      dz.addEventListener('dragleave', () => dz.classList.remove('dragover'));
      dz.addEventListener('drop', (e) => {
        e.preventDefault();
        dz.classList.remove('dragover');
        if (e.dataTransfer.files && e.dataTransfer.files[0]) {
          selectedFile = e.dataTransfer.files[0];
          draw();
        }
      });
    }

    container.querySelector('#recompute-gap-btn').addEventListener('click', async () => {
      try {
        const res = await api.post('/api/readiness/skill-gap', { target_role_id: Number(selectedRoleId) });
        skillGap = res.skill_gap;
        const me = await api.get('/api/auth/me');
        ctx.setUser(me.user);
        ctx.toast(`Skill-gap report updated for ${skillGap.target_role_title}.`, 'success');
        draw();
      } catch (err) {
        ctx.toast(err.message, 'error');
      }
    });

    const liUrlEl = container.querySelector('#li-url');
    if (liUrlEl) liUrlEl.addEventListener('input', (e) => { linkedinUrl = e.target.value; });
    const liTextEl = container.querySelector('#li-text');
    if (liTextEl) liTextEl.addEventListener('input', (e) => { linkedinText = e.target.value; });
    const liPdfEl = container.querySelector('#li-pdf');
    if (liPdfEl) liPdfEl.addEventListener('change', () => {
      linkedinFile = liPdfEl.files && liPdfEl.files[0] ? liPdfEl.files[0] : null;
      if (linkedinFile) ctx.toast(`LinkedIn export attached: ${linkedinFile.name}`, 'info');
    });
    const liSampleBtn = container.querySelector('#li-sample-btn');
    if (liSampleBtn) liSampleBtn.addEventListener('click', () => {
      linkedinUrl = 'https://www.linkedin.com/in/demo-graduate-ggg';
      linkedinText = [
        'Headline: Computer Science Graduate | Python, JavaScript & Web Development',
        'About: Passionate recent graduate who built campus web projects serving 180+ students and improved page load speed by 35%. Seeking verified entry-level engineering or analytics roles.',
        'Education: B.S. Computer Science (2026)',
        'Experience & Projects:',
        '- Built a student scheduler web app using Python, JavaScript, HTML, CSS, and Git.',
        '- Collaborated with 4 teammates on an event check-in dashboard.',
        'Skills: Python, JavaScript, HTML & CSS, Git, Problem Solving, Communication',
      ].join('\n');
      draw();
    });

    container.querySelector('#analyze-btn').addEventListener('click', async () => {
      const btn = container.querySelector('#analyze-btn');
      btn.disabled = true;
      btn.textContent = 'Analyzing...';
      try {
        let res;
        if (uploadTab === 'file') {
          if (!selectedFile) {
            throw new Error('Please select a PDF, DOCX, or TXT file first—or switch to Paste Text / LinkedIn.');
          }
          const fd = new FormData();
          fd.append('resume', selectedFile);
          fd.append('target_role_id', String(selectedRoleId || ''));
          res = await api.upload('/api/readiness/resume', fd);
          selectedFile = null;
        } else if (uploadTab === 'linkedin') {
          const urlVal = (container.querySelector('#li-url')?.value || linkedinUrl).trim();
          const txtVal = (container.querySelector('#li-text')?.value || linkedinText).trim();
          if (linkedinFile) {
            const fd = new FormData();
            fd.append('linkedin_url', urlVal);
            fd.append('profile_text', txtVal);
            fd.append('target_role_id', String(selectedRoleId || ''));
            fd.append('linkedin_pdf', linkedinFile);
            res = await api.upload('/api/readiness/linkedin', fd);
            linkedinFile = null;
          } else {
            res = await api.post('/api/readiness/linkedin', {
              linkedin_url: urlVal,
              profile_text: txtVal,
              target_role_id: selectedRoleId,
            });
          }
          const me = await api.get('/api/auth/me');
          ctx.setUser(me.user);
        } else {
          const text = (container.querySelector('#resume-paste')?.value || '').trim();
          res = await api.post('/api/readiness/resume', {
            resume_text: text,
            filename: 'Pasted_Resume.txt',
            target_role_id: selectedRoleId,
          });
        }
        latestResume = res.resume;
        skillGap = res.skill_gap;
        if (res.resume?.warning) {
          ctx.toast(res.resume.warning, 'info');
        } else {
          ctx.toast(
            uploadTab === 'linkedin'
              ? `LinkedIn analyzed! Score: ${latestResume.ats_score}/100 & skill gaps mapped.`
              : `ATS Score: ${latestResume.ats_score}/100! Skill-gap analysis updated.`,
            'success'
          );
        }
        const refreshed = await api.get('/api/readiness/latest');
        history = refreshed.resume_history || history;
        draw();
      } catch (err) {
        ctx.toast(err.message, 'error');
        btn.disabled = false;
        btn.textContent = t('analyzeResume');
      }
    });

    container.querySelectorAll('[data-del-resume]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        if (!confirm('Delete this uploaded resume from your private history?')) return;
        try {
          await api.del(`/api/resumes/${btn.dataset.delResume}`);
          const refreshed = await api.get('/api/readiness/latest');
          latestResume = refreshed.latest_resume;
          history = refreshed.resume_history || [];
          ctx.toast('Resume deleted.', 'success');
          draw();
        } catch (err) {
          ctx.toast(err.message, 'error');
        }
      });
    });
  }

  draw();
}
