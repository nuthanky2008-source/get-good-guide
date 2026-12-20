/**
 * A. Student Guidance Module
 * Interactive 3-section Assessment Quiz -> Explainable Career & Course Engine -> Action Plan
 */

import { api } from '../api.js';
import { escapeHtml, horizontalBarsHtml, ICONS, scoreGaugeSvg } from '../charts.js';
import { t } from '../i18n.js';

const LIKERT_LABELS = [
  { v: 1, label: 'Strongly Disagree' },
  { v: 2, label: 'Disagree' },
  { v: 3, label: 'Neutral' },
  { v: 4, label: 'Agree' },
  { v: 5, label: 'Strongly Agree' },
];

const SECTIONS = [
  { key: 'interests', title: 'Part 1: Interests', desc: 'What kinds of activities and problems naturally spark your curiosity?' },
  { key: 'personality', title: 'Part 2: Personality & Style', desc: 'How do you prefer to learn, collaborate, and approach challenges?' },
  { key: 'ability', title: 'Part 3: Abilities & Talents', desc: 'Which strengths feel most comfortable or intuitive when you practice them?' },
];

export async function renderGuidance(container, ctx) {
  container.innerHTML = `<div class="loading-block"><div class="spinner"></div><p>Loading guidance module...</p></div>`;

  let questions = [];
  let traitLabels = {};
  let latest = null;
  let allCourses = [];
  let allCareers = [];
  let FIELDS = ['All'];
  try {
    const [qRes, aRes, cRes, carRes] = await Promise.all([
      api.get('/api/assessment/questions'),
      api.get('/api/assessments/latest'),
      api.get('/api/courses'),
      api.get('/api/careers'),
    ]);
    questions = qRes.questions || [];
    traitLabels = qRes.trait_labels || aRes.trait_labels || {};
    latest = aRes.assessment;
    allCourses = cRes.courses || [];
    allCareers = carRes.careers || [];
    FIELDS = ['All', ...new Set([...allCareers.map((c) => c.field), ...allCourses.map((c) => c.field)])].sort((a, b) =>
      a === 'All' ? -1 : b === 'All' ? 1 : a.localeCompare(b)
    );
  } catch (err) {
    container.innerHTML = `<div class="card">${escapeHtml(err.message)}</div>`;
    return;
  }

  let mode = latest ? 'results' : 'quiz';
  let quizStep = 0;
  let courseField = 'All';
  let courseQuery = '';
  let courseLevel = 'All';
  let answers = {};
  if (latest && latest.answers) {
    answers = { ...latest.answers };
  }
  questions.forEach((q) => {
    if (!answers[q.id]) answers[q.id] = 3;
  });
  let preferredField = ctx.user?.profile?.field_of_interest || 'All';
  let activeCareerIdx = 0;

  function draw() {
    if (mode === 'quiz') {
      drawQuiz();
    } else if (mode === 'courses') {
      drawCoursesExplorer();
    } else {
      drawResults();
    }
  }

  function tabsBarHtml() {
    return `
      <div class="tabs">
        ${latest ? `<button class="tab-btn ${mode === 'results' ? 'active' : ''}" data-gmode="results">AI Recommendations</button>` : ''}
        <button class="tab-btn ${mode === 'courses' ? 'active' : ''}" data-gmode="courses">${ICONS.book} All Courses &amp; Fields (${allCourses.length})</button>
        <button class="tab-btn ${mode === 'quiz' ? 'active' : ''}" data-gmode="quiz">${latest ? escapeHtml(t('retakeQuiz')) : escapeHtml(t('startQuiz'))}</button>
      </div>
    `;
  }

  function bindModeTabs() {
    container.querySelectorAll('[data-gmode]').forEach((btn) => {
      btn.addEventListener('click', () => {
        mode = btn.dataset.gmode;
        if (mode === 'quiz') quizStep = 0;
        draw();
      });
    });
  }

  function drawCoursesExplorer() {
    const qLow = courseQuery.toLowerCase().trim();
    const filteredCourses = allCourses.filter((c) => {
      if (courseField !== 'All' && c.field !== courseField) return false;
      if (courseLevel !== 'All' && c.level !== courseLevel) return false;
      if (qLow) {
        const hay = `${c.title} ${c.provider} ${c.field} ${c.rationale} ${(c.skills || []).join(' ')}`.toLowerCase();
        if (!hay.includes(qLow)) return false;
      }
      return true;
    });
    const filteredCareers = allCareers.filter((c) => {
      if (courseField !== 'All' && c.field !== courseField) return false;
      if (qLow) {
        const hay = `${c.title} ${c.field} ${c.summary} ${(c.degree_paths || []).join(' ')}`.toLowerCase();
        if (!hay.includes(qLow)) return false;
      }
      return true;
    });

    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1>All Courses, Degrees &amp; Fields</h1>
          <p>Explore <strong>${allCourses.length} curated courses</strong> and <strong>${allCareers.length} career paths</strong> across <strong>${FIELDS.length - 1} academic &amp; career fields</strong>.</p>
        </div>
      </div>

      ${tabsBarHtml()}

      <div class="filter-bar">
        <input class="input" id="cx-search" placeholder="Search course, degree, skill, provider..." value="${escapeHtml(courseQuery)}" />
        <select class="select" id="cx-field">
          ${FIELDS.map((f) => `<option value="${escapeHtml(f)}" ${courseField === f ? 'selected' : ''}>${escapeHtml(f === 'All' ? 'All Fields (' + (FIELDS.length - 1) + ')' : f)}</option>`).join('')}
        </select>
        <select class="select" id="cx-level">
          ${['All', 'Beginner', 'Intermediate'].map((lv) => `<option value="${lv}" ${courseLevel === lv ? 'selected' : ''}>${lv === 'All' ? 'All Levels' : lv}</option>`).join('')}
        </select>
      </div>

      <h2 class="card-title mb-2">Courses &amp; Certifications (${filteredCourses.length})</h2>
      <div class="grid-2 mb-3">
        ${filteredCourses.length ? filteredCourses.map((c) => `
          <div class="card card-hover">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px;flex-wrap:wrap;">
              <div>
                <span class="badge badge-crimson mb-1">${escapeHtml(c.field)}</span>
                <h3 class="card-title" style="margin-top:4px;">${escapeHtml(c.title)}</h3>
                <div style="font-size:0.8rem;color:var(--text-muted);">${escapeHtml(c.provider)} · ${escapeHtml(c.level)} · ${escapeHtml(c.duration)} · ${escapeHtml(c.format)}</div>
              </div>
              <span class="badge ${c.is_free ? 'badge-success' : 'badge-neutral'}">${c.is_free ? 'Free' : 'Certificate'}</span>
            </div>
            <p style="font-size:0.83rem;color:var(--text-secondary);margin:8px 0;"><strong>Why recommended:</strong> ${escapeHtml(c.rationale)}</p>
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
              <div class="chips">${(c.skills || []).map((s) => `<span class="chip">${escapeHtml(s)}</span>`).join('')}</div>
              <a href="${escapeHtml(c.url)}" target="_blank" rel="noopener noreferrer" style="font-size:0.82rem;font-weight:700;">Open Course →</a>
            </div>
          </div>
        `).join('') : `<div class="empty-state"><h3>No matching courses</h3><p>Try selecting "All Fields" or clearing your search.</p></div>`}
      </div>

      <h2 class="card-title mb-2">Degree Paths &amp; Career Tracks (${filteredCareers.length})</h2>
      <div class="grid-2">
        ${filteredCareers.map((car) => `
          <div class="card card-accent">
            <span class="badge badge-neutral mb-1">${escapeHtml(car.field)}</span>
            <h3 class="card-title mt-1">${escapeHtml(car.title)}</h3>
            <p style="font-size:0.84rem;color:var(--text-secondary);margin:6px 0;">${escapeHtml(car.summary)}</p>
            <div class="chips mb-2">${(car.degree_paths || []).map((d) => `<span class="chip chip-crimson">${escapeHtml(d)}</span>`).join('')}</div>
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
              <span style="font-size:0.8rem;color:var(--text-muted);">${escapeHtml(car.salary_band)}</span>
              <button class="btn btn-soft btn-sm" data-pick-role="${car.id}">Check Skill Gap →</button>
            </div>
          </div>
        `).join('')}
      </div>
    `;

    bindModeTabs();
    container.querySelector('#cx-field').addEventListener('change', (e) => { courseField = e.target.value; drawCoursesExplorer(); });
    container.querySelector('#cx-level').addEventListener('change', (e) => { courseLevel = e.target.value; drawCoursesExplorer(); });
    let timer = null;
    container.querySelector('#cx-search').addEventListener('input', (e) => {
      courseQuery = e.target.value;
      clearTimeout(timer);
      timer = setTimeout(() => {
        drawCoursesExplorer();
        const inp = container.querySelector('#cx-search');
        if (inp) { inp.focus(); inp.setSelectionRange(courseQuery.length, courseQuery.length); }
      }, 200);
    });
    container.querySelectorAll('[data-pick-role]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        try {
          await api.post('/api/readiness/skill-gap', { target_role_id: Number(btn.dataset.pickRole) });
          const me = await api.get('/api/auth/me');
          ctx.setUser(me.user);
          ctx.navigate('readiness');
        } catch (err) {
          ctx.toast(err.message, 'error');
        }
      });
    });
  }

  function drawQuiz() {
    const sec = SECTIONS[quizStep];
    const secQuestions = questions.filter((q) => q.section === sec.key);
    const pct = Math.round(((quizStep + 1) / SECTIONS.length) * 100);

    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1>${escapeHtml(t('navGuidance'))}</h1>
          <p>Complete this 3-part interactive assessment to receive ranked, explainable career and course recommendations.</p>
        </div>
      </div>

      ${tabsBarHtml()}

      <div class="disclaimer-banner">
        ${ICONS.info}
        <div><strong>${escapeHtml(t('disclaimerLabel'))}</strong> ${escapeHtml(t('disclaimerText'))}</div>
      </div>

      <div class="card card-accent">
        <div class="quiz-progress-header">
          <span>${escapeHtml(sec.title)} (${quizStep + 1} of ${SECTIONS.length})</span>
          <span>${pct}%</span>
        </div>
        <div class="progress-track mb-2"><div class="progress-fill" style="width:${pct}%;"></div></div>
        <p style="color:var(--text-secondary);margin:0 0 18px;font-size:0.92rem;">${escapeHtml(sec.desc)}</p>

        ${quizStep === 0 ? `
          <div class="field-group mb-2" style="max-width:340px;">
            <label for="pref-field">Preferred Field (optional light boost)</label>
            <select id="pref-field" class="select">
              ${FIELDS.map((f) => `<option value="${escapeHtml(f)}" ${preferredField === f ? 'selected' : ''}>${escapeHtml(f === 'All' ? 'Open to every field' : f)}</option>`).join('')}
            </select>
          </div>
        ` : ''}

        ${secQuestions.map((q, idx) => `
          <div class="quiz-question">
            <p>${idx + 1}. ${escapeHtml(q.prompt)}</p>
            <div class="likert-row">
              ${LIKERT_LABELS.map((opt) => `
                <button type="button" class="likert-btn ${Number(answers[q.id]) === opt.v ? 'selected' : ''}" data-qid="${q.id}" data-val="${opt.v}">
                  <div style="font-weight:800;font-size:0.9rem;">${opt.v}</div>
                  <div>${escapeHtml(opt.label)}</div>
                </button>
              `).join('')}
            </div>
          </div>
        `).join('')}

        <div style="display:flex;justify-content:space-between;align-items:center;margin-top:18px;gap:12px;flex-wrap:wrap;">
          <button type="button" class="btn btn-secondary" id="quiz-prev" ${quizStep === 0 ? 'disabled' : ''}>Previous Part</button>
          ${quizStep < SECTIONS.length - 1
            ? `<button type="button" class="btn btn-primary" id="quiz-next">Next: ${escapeHtml(SECTIONS[quizStep + 1].title)}</button>`
            : `<button type="button" class="btn btn-primary btn-lg" id="quiz-submit">${ICONS.sparkles} Generate Explainable Recommendations</button>`}
        </div>
      </div>
    `;

    bindModeTabs();

    const prefSel = container.querySelector('#pref-field');
    if (prefSel) prefSel.addEventListener('change', (e) => { preferredField = e.target.value; });

    container.querySelectorAll('.likert-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        answers[btn.dataset.qid] = Number(btn.dataset.val);
        btn.parentElement.querySelectorAll('.likert-btn').forEach((b) => b.classList.remove('selected'));
        btn.classList.add('selected');
      });
    });

    const prevBtn = container.querySelector('#quiz-prev');
    if (prevBtn) prevBtn.addEventListener('click', () => { if (quizStep > 0) { quizStep--; draw(); window.scrollTo(0, 0); } });

    const nextBtn = container.querySelector('#quiz-next');
    if (nextBtn) nextBtn.addEventListener('click', () => { quizStep++; draw(); window.scrollTo(0, 0); });

    const submitBtn = container.querySelector('#quiz-submit');
    if (submitBtn) {
      submitBtn.addEventListener('click', async () => {
        submitBtn.disabled = true;
        submitBtn.textContent = 'Analyzing your profile...';
        try {
          const res = await api.post('/api/assessments', {
            answers,
            preferred_field: preferredField === 'All' ? '' : preferredField,
          });
          latest = res.assessment;
          traitLabels = res.trait_labels || traitLabels;
          activeCareerIdx = 0;
          mode = 'results';
          ctx.toast('Explainable career & course recommendations updated!', 'success');
          draw();
          window.scrollTo(0, 0);
        } catch (err) {
          ctx.toast(err.message, 'error');
          submitBtn.disabled = false;
          submitBtn.textContent = 'Generate Explainable Recommendations';
        }
      });
    }
  }

  function drawResults() {
    const recs = latest?.recommendations || [];
    const selected = recs[activeCareerIdx] || recs[0];
    const progress = latest?.action_plan_progress || {};

    if (!selected) {
      mode = 'quiz';
      drawQuiz();
      return;
    }

    const planItems = selected.action_plan || [];
    const doneCount = planItems.filter((item) => progress[item.id]).length;
    const planPct = planItems.length ? Math.round((doneCount / planItems.length) * 100) : 0;

    // Group action plan by category
    const planGroups = {};
    planItems.forEach((item) => {
      if (!planGroups[item.category]) planGroups[item.category] = [];
      planGroups[item.category].push(item);
    });

    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1>${escapeHtml(t('navGuidance'))}</h1>
          <p>Personalized ranked careers, subjects, courses, and action plan with full "why" explanations.</p>
        </div>
      </div>

      ${tabsBarHtml()}

      <div class="disclaimer-banner">
        ${ICONS.info}
        <div><strong>${escapeHtml(t('disclaimerLabel'))}</strong> ${escapeHtml(t('disclaimerText'))}</div>
      </div>

      <div class="grid-3 mb-3">
        <div class="card">
          <h3 class="card-title mb-2">Your Interests Profile</h3>
          ${horizontalBarsHtml(latest.interest_scores, traitLabels)}
        </div>
        <div class="card">
          <h3 class="card-title mb-2">Your Abilities &amp; Talents</h3>
          ${horizontalBarsHtml(latest.ability_scores, traitLabels)}
        </div>
        <div class="card">
          <h3 class="card-title mb-2">Your Personality Style</h3>
          ${horizontalBarsHtml(latest.personality_scores, traitLabels)}
        </div>
      </div>

      <div class="grid-2" style="grid-template-columns:minmax(270px, 0.9fr) minmax(0, 1.4fr);align-items:start;">
        <div class="stack">
          <h2 class="card-title">Ranked Career Recommendations</h2>
          ${recs.map((r, idx) => `
            <div class="card card-hover ${idx === activeCareerIdx ? 'card-accent card-soft' : ''}" style="padding:16px;cursor:pointer;" data-rec-idx="${idx}">
              <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:10px;">
                <div>
                  <span class="badge ${idx === 0 ? 'badge-crimson' : 'badge-neutral'} mb-1">Rank #${r.rank || idx + 1} · ${escapeHtml(r.field)}</span>
                  <h3 style="font-size:1rem;margin-top:4px;">${escapeHtml(r.title)}</h3>
                </div>
                <div style="text-align:right;flex-shrink:0;">
                  <div style="font-size:1.35rem;font-weight:800;color:var(--crimson);line-height:1;">${r.match_score}%</div>
                  <div style="font-size:0.7rem;color:var(--text-muted);font-weight:700;">MATCH</div>
                </div>
              </div>
              <p style="font-size:0.82rem;color:var(--text-secondary);margin:8px 0 0;">${escapeHtml(r.why_recommended?.[0] || '')}</p>
            </div>
          `).join('')}
        </div>

        <div class="stack">
          <div class="card card-accent">
            <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:16px;flex-wrap:wrap;">
              <div style="flex:1;min-width:220px;">
                <div class="chips mb-1">
                  <span class="badge badge-crimson">Rank #${selected.rank || activeCareerIdx + 1}</span>
                  <span class="badge badge-neutral">${escapeHtml(selected.field)}</span>
                  <span class="badge badge-success">${escapeHtml(selected.growth_outlook)}</span>
                </div>
                <h2 class="serif" style="font-size:1.55rem;margin-top:6px;">${escapeHtml(selected.title)}</h2>
                <p style="color:var(--text-secondary);margin:6px 0 10px;">${escapeHtml(selected.summary)}</p>
                <div style="font-size:0.85rem;color:var(--text-muted);"><strong>Typical Compensation Range:</strong> ${escapeHtml(selected.salary_band)}</div>
              </div>
              ${scoreGaugeSvg(selected.match_score, 'Fit Score', 112)}
            </div>

            <div class="why-box mt-2">
              <div class="why-box-title">${ICONS.sparkles} ${escapeHtml(t('whyRecommended'))}</div>
              <ul>
                ${(selected.why_recommended || []).map((reason) => `<li>${escapeHtml(reason)}</li>`).join('')}
              </ul>
              <p style="margin:8px 0 0;font-size:0.81rem;color:var(--text-secondary);font-style:italic;">${escapeHtml(selected.watch_out || '')}</p>
            </div>

            <div class="grid-3 mt-2" style="gap:10px;">
              <div class="card-muted" style="padding:10px;border-radius:10px;border:1px solid var(--border);text-align:center;">
                <div style="font-size:0.75rem;color:var(--text-muted);font-weight:700;">INTERESTS</div>
                <div style="font-size:1.25rem;font-weight:800;color:var(--crimson);">${selected.dimension_scores?.interests || 0}%</div>
              </div>
              <div class="card-muted" style="padding:10px;border-radius:10px;border:1px solid var(--border);text-align:center;">
                <div style="font-size:0.75rem;color:var(--text-muted);font-weight:700;">ABILITY</div>
                <div style="font-size:1.25rem;font-weight:800;color:var(--crimson);">${selected.dimension_scores?.ability || 0}%</div>
              </div>
              <div class="card-muted" style="padding:10px;border-radius:10px;border:1px solid var(--border);text-align:center;">
                <div style="font-size:0.75rem;color:var(--text-muted);font-weight:700;">PERSONALITY</div>
                <div style="font-size:1.25rem;font-weight:800;color:var(--crimson);">${selected.dimension_scores?.personality || 0}%</div>
              </div>
            </div>

            <div class="mt-2">
              <strong style="font-size:0.85rem;">Recommended Degree Paths:</strong>
              <div class="chips mt-1">${(selected.degree_paths || []).map((d) => `<span class="chip chip-crimson">${escapeHtml(d)}</span>`).join('')}</div>
            </div>
            <div class="mt-2">
              <strong style="font-size:0.85rem;">Key Subjects to Focus On:</strong>
              <div class="chips mt-1">${(selected.subjects || []).map((s) => `<span class="chip">${escapeHtml(s)}</span>`).join('')}</div>
            </div>

            <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:16px;">
              <button class="btn btn-primary btn-sm" id="set-target-btn">Set as Target Role for Job Readiness</button>
              <button class="btn btn-soft btn-sm" data-nav="jobs">See Verified Matching Jobs</button>
              <button class="btn btn-secondary btn-sm" data-nav="mentors">Discuss with a Mentor</button>
            </div>
          </div>

          <div class="card">
            <h3 class="card-title mb-2">Recommended Courses &amp; Reasoning</h3>
            <div class="stack" style="gap:10px;">
              ${(selected.recommended_courses || []).map((c) => `
                <div style="padding:13px;border:1px solid var(--border);border-radius:12px;background:var(--bg);">
                  <div style="display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;">
                    <div>
                      <strong style="font-size:0.94rem;">${escapeHtml(c.title)}</strong>
                      <div style="font-size:0.8rem;color:var(--text-muted);">${escapeHtml(c.provider)} · ${escapeHtml(c.level)} · ${escapeHtml(c.duration)}</div>
                    </div>
                    <span class="badge ${c.is_free ? 'badge-success' : 'badge-neutral'}">${c.is_free ? 'Free' : 'Certificate'}</span>
                  </div>
                  <p style="font-size:0.83rem;color:var(--text-secondary);margin:7px 0;"><strong>Why recommended:</strong> ${escapeHtml(c.why_recommended)}</p>
                  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
                    <div class="chips">${(c.skills || []).map((s) => `<span class="chip">${escapeHtml(s)}</span>`).join('')}</div>
                    <a href="${escapeHtml(c.url)}" target="_blank" rel="noopener noreferrer" style="font-size:0.82rem;font-weight:700;">Explore Course →</a>
                  </div>
                </div>
              `).join('')}
            </div>
          </div>

          <div class="card">
            <div class="card-header">
              <div>
                <h3 class="card-title">Personalized Action Plan</h3>
                <p class="card-subtitle">Track admissions, certifications, and immediate next steps.</p>
              </div>
              <span class="badge badge-crimson">${doneCount} / ${planItems.length} Done</span>
            </div>
            <div class="progress-track mb-2"><div class="progress-fill success" style="width:${planPct}%;"></div></div>
            ${Object.entries(planGroups).map(([cat, items]) => `
              <div class="mb-2">
                <div style="font-size:0.78rem;font-weight:800;text-transform:uppercase;color:var(--crimson);letter-spacing:0.04em;margin-bottom:6px;">${escapeHtml(cat)}</div>
                ${items.map((item) => {
                  const isDone = Boolean(progress[item.id]);
                  return `
                    <label class="checklist-item ${isDone ? 'done' : ''}">
                      <input type="checkbox" data-step-id="${escapeHtml(item.id)}" ${isDone ? 'checked' : ''} />
                      <span>${escapeHtml(item.text)}</span>
                    </label>
                  `;
                }).join('')}
              </div>
            `).join('')}
          </div>
        </div>
      </div>
    `;

    bindModeTabs();

    container.querySelectorAll('[data-rec-idx]').forEach((card) => {
      card.addEventListener('click', () => {
        activeCareerIdx = Number(card.dataset.recIdx);
        drawResults();
      });
    });

    container.querySelectorAll('[data-nav]').forEach((btn) => {
      btn.addEventListener('click', () => ctx.navigate(btn.dataset.nav));
    });

    container.querySelector('#set-target-btn').addEventListener('click', async () => {
      try {
        await api.post('/api/readiness/skill-gap', { target_role_id: selected.career_id });
        const me = await api.get('/api/auth/me');
        ctx.setUser(me.user);
        ctx.toast(`Target role set to ${selected.title}. Opening Readiness...`, 'success');
        ctx.navigate('readiness');
      } catch (err) {
        ctx.toast(err.message, 'error');
      }
    });

    container.querySelectorAll('[data-step-id]').forEach((cb) => {
      cb.addEventListener('change', async () => {
        const sid = cb.dataset.stepId;
        const done = cb.checked;
        try {
          const res = await api.patch(`/api/assessments/${latest.id}/progress`, { step_id: sid, done });
          latest.action_plan_progress = res.action_plan_progress;
          drawResults();
        } catch (err) {
          ctx.toast(err.message, 'error');
          cb.checked = !done;
        }
      });
    });
  }

  draw();
}
