/**
 * Profile management, skills, language, and privacy controls.
 */

import { api } from '../api.js';
import { escapeHtml, ICONS } from '../charts.js';
import { LANGUAGES, t } from '../i18n.js';

export async function renderProfile(container, ctx) {
  const user = ctx.user;
  const p = user.profile || {};
  let careers = [];
  let FIELDS = [];
  try {
    const [cRes, ovRes] = await Promise.all([
      api.get('/api/careers'),
      api.get('/api/public/overview'),
    ]);
    careers = cRes.careers || [];
    FIELDS = ovRes.stats?.fields || [...new Set(careers.map((c) => c.field))].sort();
  } catch {
    // ignore
  }

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1>${escapeHtml(t('navProfile'))}</h1>
        <p>Manage your education profile, skills, language preference, and private mentor-sharing permissions.</p>
      </div>
      <span class="badge badge-crimson" style="text-transform:capitalize;">${escapeHtml(user.role)} Account</span>
    </div>

    <div class="grid-2">
      <div class="card card-accent">
        <div class="card-header">
          <div>
            <h2 class="card-title">Personal &amp; Academic Details</h2>
            <p class="card-subtitle">Used to personalize career, course, and job recommendations.</p>
          </div>
        </div>
        <form id="profile-form">
          <div class="field-group">
            <label for="p-name">${escapeHtml(t('fullName'))}</label>
            <input id="p-name" class="input" type="text" required value="${escapeHtml(user.full_name)}" />
          </div>
          <div class="form-row">
            <div class="field-group">
              <label for="p-edu">${escapeHtml(t('educationLevel'))}</label>
              <input id="p-edu" class="input" type="text" value="${escapeHtml(p.education_level)}" placeholder="e.g., B.S. Computer Science" />
            </div>
            <div class="field-group">
              <label for="p-grad">Graduation Year</label>
              <input id="p-grad" class="input" type="text" value="${escapeHtml(p.graduation_year)}" placeholder="e.g., 2026" />
            </div>
          </div>
          <div class="form-row">
            <div class="field-group">
              <label for="p-field">${escapeHtml(t('fieldOfInterest'))}</label>
              <select id="p-field" class="select">
                ${FIELDS.map((f) => `<option value="${escapeHtml(f)}" ${p.field_of_interest === f ? 'selected' : ''}>${escapeHtml(f)}</option>`).join('')}
              </select>
            </div>
            <div class="field-group">
              <label for="p-role">Target Role</label>
              <select id="p-role" class="select">
                <option value="">— Select target role —</option>
                ${careers.map((c) => `<option value="${c.id}" ${Number(p.target_role_id) === c.id ? 'selected' : ''}>${escapeHtml(c.title)} (${escapeHtml(c.field)})</option>`).join('')}
              </select>
            </div>
          </div>
          <div class="form-row">
            <div class="field-group">
              <label for="p-inst">School / University</label>
              <input id="p-inst" class="input" type="text" value="${escapeHtml(p.institution)}" />
            </div>
            <div class="field-group">
              <label for="p-loc">Location</label>
              <input id="p-loc" class="input" type="text" value="${escapeHtml(p.location)}" placeholder="City / Country" />
            </div>
          </div>
          <div class="field-group">
            <label for="p-skills">Current Skills (comma-separated)</label>
            <input id="p-skills" class="input" type="text" value="${escapeHtml((p.current_skills || []).join(', '))}" placeholder="Python, SQL, Communication, Figma..." />
            <span class="field-hint">Combined automatically with skills parsed from your uploaded resume.</span>
          </div>
          <div class="field-group">
            <label for="p-bio">Short Bio / Career Goal</label>
            <textarea id="p-bio" class="textarea" style="min-height:80px;">${escapeHtml(p.bio)}</textarea>
          </div>
          <div class="field-group">
            <label for="p-linkedin">LinkedIn Profile URL (optional)</label>
            <input id="p-linkedin" class="input" type="url" value="${escapeHtml(p.linkedin_url || '')}" placeholder="https://www.linkedin.com/in/your-name" />
          </div>
          <div class="field-group">
            <label for="p-lang">Preferred Language</label>
            <select id="p-lang" class="select">
              ${LANGUAGES.map((l) => `<option value="${l.code}" ${user.preferred_language === l.code ? 'selected' : ''}>${escapeHtml(l.label)}</option>`).join('')}
            </select>
          </div>
          <label class="toggle-label mb-2" style="padding:12px;background:var(--bg);border:1px solid var(--border);border-radius:10px;width:100%;">
            <input type="checkbox" id="p-privacy" ${p.privacy_share_with_mentor ? 'checked' : ''} />
            <span>Allow attaching my AI assessment, skill gap, &amp; ATS snapshot when I book a human mentor</span>
          </label>
          <button type="submit" class="btn btn-primary" id="p-save">${escapeHtml(t('saveProfile'))}</button>
        </form>
      </div>

      <div class="stack">
        <div class="card">
          <div class="card-header">
            <div style="display:flex;align-items:center;gap:10px;">
              <div class="module-icon">${ICONS.shield}</div>
              <div>
                <h2 class="card-title">Data Privacy &amp; Security</h2>
                <p class="card-subtitle">How Get Good Guide protects your account.</p>
              </div>
            </div>
          </div>
          <div class="check-list">
            <div class="check-row pass">
              <span class="check-icon">✓</span>
              <div><strong>Salted PBKDF2-HMAC-SHA256</strong><br/>Passwords are never stored in plain text (180,000 iterations).</div>
            </div>
            <div class="check-row pass">
              <span class="check-icon">✓</span>
              <div><strong>Private User Isolation</strong><br/>Your resumes, assessments, and skill gaps are scoped strictly to your account ID.</div>
            </div>
            <div class="check-row pass">
              <span class="check-icon">✓</span>
              <div><strong>Consent-First Mentor Sharing</strong><br/>Mentors only see an AI snapshot when you explicitly opt in on a booking.</div>
            </div>
            <div class="check-row pass">
              <span class="check-icon">✓</span>
              <div><strong>Delete Uploads Anytime</strong><br/>Remove uploaded resume records directly from the Job Readiness module.</div>
            </div>
          </div>
        </div>

        <div class="card card-soft">
          <h3 class="card-title mb-1">Account Summary</h3>
          <p style="font-size:0.88rem;margin:0 0 6px;"><strong>Email:</strong> ${escapeHtml(user.email)}</p>
          <p style="font-size:0.88rem;margin:0 0 6px;"><strong>Role:</strong> ${escapeHtml(user.role)}</p>
          <p style="font-size:0.88rem;margin:0;"><strong>Current Skills Tracked:</strong> ${(p.current_skills || []).length}</p>
        </div>
      </div>
    </div>
  `;

  container.querySelector('#profile-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = container.querySelector('#p-save');
    btn.disabled = true;
    try {
      const langVal = container.querySelector('#p-lang').value;
      const res = await api.put('/api/profile', {
        full_name: container.querySelector('#p-name').value.trim(),
        education_level: container.querySelector('#p-edu').value.trim(),
        graduation_year: container.querySelector('#p-grad').value.trim(),
        field_of_interest: container.querySelector('#p-field').value,
        target_role_id: container.querySelector('#p-role').value || null,
        institution: container.querySelector('#p-inst').value.trim(),
        location: container.querySelector('#p-loc').value.trim(),
        current_skills: container.querySelector('#p-skills').value,
        bio: container.querySelector('#p-bio').value.trim(),
        linkedin_url: container.querySelector('#p-linkedin').value.trim(),
        preferred_language: langVal,
        privacy_share_with_mentor: container.querySelector('#p-privacy').checked,
      });
      ctx.setUser(res.user);
      ctx.changeLanguage(langVal, false);
      ctx.toast('Profile and privacy preferences saved.', 'success');
    } catch (err) {
      ctx.toast(err.message, 'error');
    } finally {
      btn.disabled = false;
    }
  });
}
