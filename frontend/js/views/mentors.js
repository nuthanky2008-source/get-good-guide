/**
 * D. Optional Human Mentor Support, Slot Acceptance & Built-in 1:1 Video Call
 */

import { api } from '../api.js';
import { escapeHtml, ICONS } from '../charts.js';
import { t } from '../i18n.js';
import { mountVideoCallRoom } from './video_call.js';

function statusBadgeHtml(status) {
  if (status === 'accepted') return `<span class="badge badge-success">✓ Accepted · Ready for 1:1 Call</span>`;
  if (status === 'declined') return `<span class="badge badge-danger">✕ Declined</span>`;
  if (status === 'reviewed' || status === 'completed') return `<span class="badge badge-success" style="text-transform:capitalize;">✓ ${escapeHtml(status)}</span>`;
  return `<span class="badge badge-warn">⏳ Pending Mentor Approval</span>`;
}

export async function renderMentors(container, ctx, initialTab = 'browse') {
  const isMentor = ctx.user?.role === 'mentor';
  let activeTab = initialTab === 'portal' && isMentor ? 'portal' : 'browse';
  let activeCallBookingId = null;
  let fieldFilter = 'All';
  let langFilter = 'All';
  let mentors = [];
  let myBookings = [];
  let reviewQueue = [];
  let FIELDS = ['All'];
  let MENTOR_LANGS = ['All'];

  async function loadAll() {
    const params = new URLSearchParams();
    if (fieldFilter !== 'All') params.set('field', fieldFilter);
    if (langFilter !== 'All') params.set('language', langFilter);
    const promises = [
      api.get(`/api/mentors?${params.toString()}`),
      api.get('/api/bookings/mine'),
      api.get('/api/public/overview'),
    ];
    if (isMentor) promises.push(api.get('/api/mentor/reviews'));
    const results = await Promise.all(promises);
    mentors = results[0].mentors || [];
    myBookings = results[1].bookings || [];
    const ovFields = results[2].stats?.fields || [];
    FIELDS = ['All', ...new Set([...ovFields, ...mentors.map((m) => m.field)])].sort((a, b) =>
      a === 'All' ? -1 : b === 'All' ? 1 : a.localeCompare(b)
    );
    MENTOR_LANGS = ['All', ...new Set(mentors.flatMap((m) => m.languages || []))].sort((a, b) =>
      a === 'All' ? -1 : b === 'All' ? 1 : a.localeCompare(b)
    );
    if (isMentor && results[3]) reviewQueue = results[3].reviews || [];
  }

  function openBookingModal(mentor) {
    const privacyDefault = ctx.user?.profile?.privacy_share_with_mentor !== false;
    ctx.openModal({
      title: `Request 1:1 Mentor Slot`,
      subtitle: `${mentor.full_name} · ${mentor.title} at ${mentor.company}`,
      bodyHtml: `
        <div style="background:var(--warn-bg);border:1px solid var(--warn-border);border-radius:10px;padding:10px 12px;font-size:0.82rem;color:#78350F;margin-bottom:12px;">
          Your mentor will review and <strong>accept this slot</strong> before the built-in 1:1 video call unlocks.
        </div>
        <form id="book-mentor-form">
          <div class="field-group">
            <label>Choose an available slot</label>
            <select class="select" id="bk-slot" required>
              ${(mentor.next_slots || []).map((s) => `<option value="${escapeHtml(s)}">${escapeHtml(s)}</option>`).join('')}
            </select>
          </div>
          <div class="field-group">
            <label>Session Topic</label>
            <input class="input" id="bk-topic" required placeholder="e.g., Review my career match & resume score" />
          </div>
          <div class="field-group">
            <label>Notes for ${escapeHtml(mentor.full_name.split(' ')[0])}</label>
            <textarea class="textarea" id="bk-notes" style="min-height:90px;" placeholder="Share your key question, upcoming deadline, or decision..."></textarea>
          </div>
          <label class="toggle-label mb-2" style="padding:11px;background:var(--crimson-soft);border:1px solid var(--crimson-border);border-radius:10px;width:100%;">
            <input type="checkbox" id="bk-share" ${privacyDefault ? 'checked' : ''} />
            <span>Attach my latest AI snapshot (assessment, skill gap &amp; ATS score) for human review</span>
          </label>
          <button type="submit" class="btn btn-primary btn-block">${escapeHtml(t('bookMentor'))}</button>
        </form>
      `,
      onBind: (modalEl) => {
        modalEl.querySelector('#book-mentor-form').addEventListener('submit', async (e) => {
          e.preventDefault();
          try {
            await api.post('/api/bookings', {
              mentor_id: mentor.id,
              slot_time: modalEl.querySelector('#bk-slot').value,
              topic: modalEl.querySelector('#bk-topic').value.trim(),
              student_notes: modalEl.querySelector('#bk-notes').value.trim(),
              include_ai_snapshot: modalEl.querySelector('#bk-share').checked,
            });
            ctx.closeModal();
            ctx.toast(`Slot requested! Once ${mentor.full_name} accepts, your 1:1 Video Call will start.`, 'success');
            await loadAll();
            activeTab = 'bookings';
            draw();
          } catch (err) {
            ctx.toast(err.message, 'error');
          }
        });
      },
    });
  }

  function openReviewModal(rev) {
    const snap = rev.ai_snapshot || {};
    ctx.openModal({
      title: `Review: ${rev.mentee_name}`,
      subtitle: `${rev.topic} · Slot: ${rev.slot_time}`,
      bodyHtml: `
        ${rev.include_ai_snapshot && Object.keys(snap).length ? `
          <div class="why-box" style="margin-top:0;">
            <div class="why-box-title">${ICONS.sparkles} Shared AI-Generated Snapshot</div>
            <p style="margin:0 0 8px;font-size:0.86rem;">${escapeHtml(snap.summary || '')}</p>
            <div class="chips">
              ${snap.top_career ? `<span class="chip chip-crimson">Top Match: ${escapeHtml(snap.top_career)} (${snap.match_score || '—'}%)</span>` : ''}
              ${snap.ats_score !== undefined ? `<span class="chip">ATS Score: ${snap.ats_score}/100</span>` : ''}
              ${snap.skill_match_percent !== undefined ? `<span class="chip">Skill Match: ${snap.skill_match_percent}%</span>` : ''}
              ${(snap.missing_skills || []).map((ms) => `<span class="chip chip-miss">Gap: ${escapeHtml(ms)}</span>`).join('')}
            </div>
          </div>
        ` : `<div class="check-row warn mb-2">Mentee opted not to share their AI snapshot for this session.</div>`}

        <div style="background:var(--bg);padding:12px;border-radius:10px;border:1px solid var(--border);margin-bottom:14px;font-size:0.86rem;">
          <strong>Mentee's Note:</strong><br/>${escapeHtml(rev.student_notes || 'No additional notes provided.')}
        </div>

        <form id="mentor-review-form">
          <div class="field-group">
            <label>Personalized Human Guidance</label>
            <textarea class="textarea" id="mr-feedback" required style="min-height:110px;" placeholder="Add honest context, encouragement, trade-offs, and practical recommendations...">${escapeHtml(rev.mentor_feedback || '')}</textarea>
          </div>
          <div class="field-group">
            <label>Action Items (one per line)</label>
            <textarea class="textarea" id="mr-items" style="min-height:80px;" placeholder="Complete SQL tutorial week 1&#10;Build 1 small portfolio project&#10;Send updated resume draft">${escapeHtml((rev.mentor_action_items || []).join('\n'))}</textarea>
          </div>
          <div class="field-group">
            <label>Review Status</label>
            <select class="select" id="mr-status">
              <option value="reviewed" ${rev.status === 'reviewed' ? 'selected' : ''}>Reviewed (Feedback Shared)</option>
              <option value="completed" ${rev.status === 'completed' ? 'selected' : ''}>Completed</option>
            </select>
          </div>
          <button type="submit" class="btn btn-primary btn-block">Submit Human Guidance</button>
        </form>
      `,
      onBind: (modalEl) => {
        modalEl.querySelector('#mentor-review-form').addEventListener('submit', async (e) => {
          e.preventDefault();
          try {
            await api.post(`/api/mentor/reviews/${rev.id}`, {
              mentor_feedback: modalEl.querySelector('#mr-feedback').value.trim(),
              mentor_action_items: modalEl.querySelector('#mr-items').value,
              status: modalEl.querySelector('#mr-status').value,
            });
            ctx.closeModal();
            ctx.toast(`Feedback sent to ${rev.mentee_name}!`, 'success');
            await loadAll();
            draw();
          } catch (err) {
            ctx.toast(err.message, 'error');
          }
        });
      },
    });
  }

  async function draw() {
    if (activeCallBookingId) {
      await mountVideoCallRoom(container, ctx, activeCallBookingId, async () => {
        activeCallBookingId = null;
        await loadAll();
        draw();
      });
      return;
    }

    const pendingCount = reviewQueue.filter((r) => r.status === 'pending').length;

    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1>${escapeHtml(activeTab === 'portal' ? t('navMentorPortal') : t('navMentors'))}</h1>
          <p>Request a slot with a field mentor. Once the mentor accepts, start your 1:1 mentorship directly in our built-in video call room.</p>
        </div>
      </div>

      <div class="tabs">
        <button class="tab-btn ${activeTab === 'browse' ? 'active' : ''}" data-tab="browse">Browse Field Mentors (${mentors.length})</button>
        <button class="tab-btn ${activeTab === 'bookings' ? 'active' : ''}" data-tab="bookings">My Sessions &amp; 1:1 Calls (${myBookings.length})</button>
        ${isMentor ? `<button class="tab-btn ${activeTab === 'portal' ? 'active' : ''}" data-tab="portal">Mentor Queue ${pendingCount ? `(${pendingCount} pending)` : ''}</button>` : ''}
      </div>

      ${activeTab === 'browse' ? `
        <div class="filter-bar">
          <select class="select" id="m-field">
            ${FIELDS.map((f) => `<option value="${escapeHtml(f)}" ${fieldFilter === f ? 'selected' : ''}>${escapeHtml(f === 'All' ? 'All Fields' : f)}</option>`).join('')}
          </select>
          <select class="select" id="m-lang">
            ${MENTOR_LANGS.map((l) => `<option value="${escapeHtml(l)}" ${langFilter === l ? 'selected' : ''}>${escapeHtml(l === 'All' ? 'All Languages' : l)}</option>`).join('')}
          </select>
          <span class="field-hint" style="margin-left:auto;">Mentorship is 100% optional—book a slot anytime.</span>
        </div>

        <div class="grid-2">
          ${mentors.map((m) => `
            <div class="card card-hover card-accent">
              <div style="display:flex;align-items:flex-start;gap:14px;">
                <div class="avatar avatar-lg" style="background:${escapeHtml(m.accent_color || '#8B0000')};">${escapeHtml(m.avatar_initials)}</div>
                <div style="flex:1;min-width:0;">
                  <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:8px;flex-wrap:wrap;">
                    <div>
                      <h3 class="card-title">${escapeHtml(m.full_name)}</h3>
                      <div style="font-size:0.84rem;color:var(--text-secondary);">${escapeHtml(m.title)} · <strong>${escapeHtml(m.company)}</strong></div>
                    </div>
                    <span class="badge badge-warn">★ ${m.rating} (${m.review_count})</span>
                  </div>
                  <div class="chips mt-1">
                    <span class="badge badge-crimson">${escapeHtml(m.field)}</span>
                    <span class="badge badge-neutral">${m.years_experience} yrs exp</span>
                    <span class="badge badge-success">${escapeHtml(m.hourly_label)}</span>
                  </div>
                </div>
              </div>
              <p style="font-size:0.87rem;color:var(--text-secondary);margin:12px 0;">${escapeHtml(m.bio)}</p>
              <div class="chips mb-2">
                ${(m.specialties || []).map((s) => `<span class="chip">${escapeHtml(s)}</span>`).join('')}
                ${(m.languages || []).map((l) => `<span class="chip chip-crimson">${escapeHtml(l)}</span>`).join('')}
              </div>
              <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;padding-top:12px;border-top:1px solid var(--border);flex-wrap:wrap;">
                <span style="font-size:0.8rem;color:var(--text-muted);">Next: <strong>${escapeHtml((m.next_slots || [])[0] || 'Flexible')}</strong></span>
                <button class="btn btn-primary btn-sm" data-book="${m.id}">${escapeHtml(t('bookMentor'))}</button>
              </div>
            </div>
          `).join('')}
        </div>
      ` : ''}

      ${activeTab === 'bookings' ? `
        <div class="stack">
          ${myBookings.length ? myBookings.map((b) => {
            const canCall = ['accepted', 'reviewed', 'completed'].includes(b.status);
            return `
              <div class="card card-accent">
                <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:12px;flex-wrap:wrap;">
                  <div style="display:flex;gap:12px;align-items:center;">
                    <div class="avatar" style="background:${escapeHtml(b.accent_color || '#8B0000')};">${escapeHtml(b.avatar_initials)}</div>
                    <div>
                      <h3 class="card-title">${escapeHtml(b.topic)}</h3>
                      <div style="font-size:0.83rem;color:var(--text-muted);">${escapeHtml(b.mentor_name)} (${escapeHtml(b.mentor_company)}) · ${escapeHtml(b.slot_time)}</div>
                    </div>
                  </div>
                  <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                    ${statusBadgeHtml(b.status)}
                    ${canCall ? `<button class="btn btn-primary btn-sm" data-join-call="${b.id}">${ICONS.video} ${escapeHtml(t('joinVideoCall'))}</button>` : ''}
                  </div>
                </div>
                ${b.mentor_decision_note ? `<p style="font-size:0.85rem;color:var(--success);margin:8px 0 4px;"><strong>Mentor Note:</strong> ${escapeHtml(b.mentor_decision_note)}</p>` : ''}
                ${b.student_notes ? `<p style="font-size:0.86rem;color:var(--text-secondary);margin:8px 0 6px;"><strong>Your note:</strong> ${escapeHtml(b.student_notes)}</p>` : ''}
                ${b.status === 'pending' ? `
                  <div class="check-row warn mt-2">
                    <span class="check-icon">⏳</span>
                    <div>Waiting for <strong>${escapeHtml(b.mentor_name)}</strong> to accept this slot. Once accepted, the built-in 1:1 Video Call button will unlock here.</div>
                  </div>
                ` : ''}
                ${b.mentor_feedback ? `
                  <div class="why-box mt-2">
                    <div class="why-box-title">${ICONS.users} Human Mentor Feedback from ${escapeHtml(b.mentor_name)}</div>
                    <p style="margin:0 0 8px;font-size:0.89rem;">${escapeHtml(b.mentor_feedback)}</p>
                    ${(b.mentor_action_items && b.mentor_action_items.length) ? `
                      <strong style="font-size:0.8rem;color:var(--crimson);">Recommended Next Steps:</strong>
                      <ul style="margin:4px 0 0;">
                        ${b.mentor_action_items.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}
                      </ul>
                    ` : ''}
                  </div>
                ` : ''}
              </div>
            `;
          }).join('') : `
            <div class="empty-state">
              <h3>No mentor sessions booked yet</h3>
              <p>Request a slot with any field mentor. Once they accept, you can start your 1:1 video call right here.</p>
              <button class="btn btn-primary btn-sm" data-tab="browse">Browse Mentors</button>
            </div>
          `}
        </div>
      ` : ''}

      ${activeTab === 'portal' && isMentor ? `
        <div class="stack">
          ${reviewQueue.length ? reviewQueue.map((rev) => {
            const isPending = rev.status === 'pending';
            const canCall = ['accepted', 'reviewed', 'completed'].includes(rev.status);
            return `
              <div class="card card-accent">
                <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:12px;flex-wrap:wrap;">
                  <div>
                    <div class="chips mb-1">
                      ${statusBadgeHtml(rev.status)}
                      <span class="badge badge-neutral" style="text-transform:capitalize;">${escapeHtml(rev.mentee_role)}</span>
                      ${rev.include_ai_snapshot ? `<span class="badge badge-crimson">AI Snapshot Attached</span>` : ''}
                    </div>
                    <h3 class="card-title mt-1">${escapeHtml(rev.mentee_name)} — ${escapeHtml(rev.topic)}</h3>
                    <div style="font-size:0.83rem;color:var(--text-muted);">${escapeHtml(rev.mentee_edu)} · Slot: ${escapeHtml(rev.slot_time)}</div>
                  </div>
                  <div style="display:flex;gap:8px;flex-wrap:wrap;">
                    ${isPending ? `
                      <button class="btn btn-primary btn-sm" data-decide="${rev.id}" data-act="accept">✓ Accept Slot</button>
                      <button class="btn btn-danger-ghost btn-sm" data-decide="${rev.id}" data-act="decline">Decline</button>
                    ` : ''}
                    ${canCall ? `<button class="btn btn-primary btn-sm" data-join-call="${rev.id}">${ICONS.video} Start 1:1 Video Call</button>` : ''}
                    <button class="btn btn-secondary btn-sm" data-review="${rev.id}">
                      ${rev.mentor_feedback ? 'Edit Written Feedback' : 'Add Written Feedback'}
                    </button>
                  </div>
                </div>
                <p style="font-size:0.87rem;color:var(--text-secondary);margin:10px 0 6px;"><strong>Student/Grad Note:</strong> ${escapeHtml(rev.student_notes)}</p>
                ${rev.include_ai_snapshot && rev.ai_snapshot?.summary ? `
                  <div style="background:var(--bg);padding:10px 12px;border-radius:10px;border:1px solid var(--border);font-size:0.84rem;">
                    <strong>AI Summary:</strong> ${escapeHtml(rev.ai_snapshot.summary)}
                  </div>
                ` : ''}
              </div>
            `;
          }).join('') : `<div class="empty-state"><h3>No mentee requests yet</h3><p>When students or graduates request a slot with you, you can accept them here to start 1:1 video calls.</p></div>`}
        </div>
      ` : ''}
    `;

    container.querySelectorAll('[data-tab]').forEach((btn) => {
      btn.addEventListener('click', () => { activeTab = btn.dataset.tab; draw(); });
    });

    const fSel = container.querySelector('#m-field');
    if (fSel) fSel.addEventListener('change', async (e) => { fieldFilter = e.target.value; await loadAll(); draw(); });
    const lSel = container.querySelector('#m-lang');
    if (lSel) lSel.addEventListener('change', async (e) => { langFilter = e.target.value; await loadAll(); draw(); });

    container.querySelectorAll('[data-book]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const mentor = mentors.find((x) => x.id === Number(btn.dataset.book));
        if (mentor) openBookingModal(mentor);
      });
    });

    container.querySelectorAll('[data-decide]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const bid = Number(btn.dataset.decide);
        const act = btn.dataset.act;
        try {
          await api.post(`/api/mentor/reviews/${bid}/decision`, {
            decision: act,
            decision_note: act === 'accept' ? 'Slot accepted! Ready for your 1:1 video session.' : 'Please pick another available slot.',
          });
          ctx.toast(act === 'accept' ? 'Slot accepted! 1:1 Video Call is now unlocked.' : 'Slot declined.', 'success');
          await loadAll();
          draw();
        } catch (err) {
          ctx.toast(err.message, 'error');
        }
      });
    });

    container.querySelectorAll('[data-join-call]').forEach((btn) => {
      btn.addEventListener('click', () => {
        activeCallBookingId = Number(btn.dataset.joinCall);
        draw();
      });
    });

    container.querySelectorAll('[data-review]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const rev = reviewQueue.find((x) => x.id === Number(btn.dataset.review));
        if (rev) openReviewModal(rev);
      });
    });
  }

  container.innerHTML = `<div class="loading-block"><div class="spinner"></div><p>Loading human mentors...</p></div>`;
  try {
    await loadAll();
    draw();
  } catch (err) {
    container.innerHTML = `<div class="card">${escapeHtml(err.message)}</div>`;
  }
}
