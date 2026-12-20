/**
 * Built-in 1:1 Video Call Room for accepted mentorship sessions.
 * Features: Camera, Mic mute/unmute, Screen Share, Raise Hand,
 * Live Timer, WebRTC peer signaling, In-call Chat, Shared Notes & AI Snapshot.
 */

import { api } from '../api.js';
import { escapeHtml, ICONS } from '../charts.js';

export async function mountVideoCallRoom(container, ctx, bookingId, onExit) {
  container.innerHTML = `<div class="loading-block"><div class="spinner"></div><p>Connecting to 1:1 Video Call Room...</p></div>`;

  let callData = null;
  try {
    const res = await api.get(`/api/calls/${bookingId}`);
    callData = res.call;
  } catch (err) {
    container.innerHTML = `
      <div class="card">
        <h3 class="card-title">Cannot Start Video Call</h3>
        <p style="color:var(--danger);margin:8px 0 14px;">${escapeHtml(err.message)}</p>
        <button class="btn btn-secondary btn-sm" id="vc-back-err">Back to Mentors</button>
      </div>
    `;
    container.querySelector('#vc-back-err').addEventListener('click', onExit);
    return;
  }

  let localStream = null;
  let screenStream = null;
  let pc = null;
  let micEnabled = true;
  let camEnabled = true;
  let screenSharing = false;
  let handRaised = false;
  let sideTab = 'chat';
  let lastSignalId = 0;
  let pollTimer = null;
  let clockTimer = null;
  let secondsElapsed = 0;
  let destroyed = false;

  const isMentor = callData.viewer_role === 'mentor';
  const peerName = isMentor ? callData.mentee_name : callData.mentor_name;

  function formatDuration(sec) {
    const m = String(Math.floor(sec / 60)).padStart(2, '0');
    const s = String(sec % 60).padStart(2, '0');
    return `${m}:${s}`;
  }

  async function initMedia() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      return;
    }
    try {
      localStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
    } catch {
      try {
        localStream = await navigator.mediaDevices.getUserMedia({ audio: true });
        camEnabled = false;
      } catch {
        camEnabled = false;
        micEnabled = false;
      }
    }
  }

  async function setupPeerConnection() {
    if (!window.RTCPeerConnection) return;
    pc = new RTCPeerConnection({
      iceServers: [{ urls: 'stun:stun.l.google.com:19302' }],
    });
    if (localStream) {
      localStream.getTracks().forEach((track) => pc.addTrack(track, localStream));
    }
    pc.ontrack = (ev) => {
      const remVideo = container.querySelector('#vc-remote-video');
      if (remVideo && ev.streams[0]) {
        remVideo.srcObject = ev.streams[0];
        remVideo.style.display = 'block';
        const ph = container.querySelector('#vc-remote-placeholder');
        if (ph) ph.style.display = 'none';
      }
    };
    pc.onicecandidate = async (ev) => {
      if (ev.candidate) {
        try {
          await api.post(`/api/calls/${bookingId}/signal`, {
            signal_type: 'ice',
            payload: ev.candidate.toJSON(),
          });
        } catch {
          // ignore
        }
      }
    };

    if (isMentor && localStream) {
      try {
        const offer = await pc.createOffer();
        await pc.setLocalDescription(offer);
        await api.post(`/api/calls/${bookingId}/signal`, {
          signal_type: 'offer',
          payload: { sdp: offer.sdp, type: offer.type },
        });
      } catch {
        // ignore
      }
    }
  }

  async function handleSignals(signals) {
    if (!pc || !signals?.length) return;
    for (const sig of signals) {
      lastSignalId = Math.max(lastSignalId, sig.id);
      try {
        if (sig.signal_type === 'offer') {
          await pc.setRemoteDescription(new RTCSessionDescription(sig.payload));
          const ans = await pc.createAnswer();
          await pc.setLocalDescription(ans);
          await api.post(`/api/calls/${bookingId}/signal`, {
            signal_type: 'answer',
            payload: { sdp: ans.sdp, type: ans.type },
          });
        } else if (sig.signal_type === 'answer') {
          await pc.setRemoteDescription(new RTCSessionDescription(sig.payload));
        } else if (sig.signal_type === 'ice') {
          await pc.addIceCandidate(new RTCIceCandidate(sig.payload));
        } else if (sig.signal_type === 'hand') {
          ctx.toast(`${peerName} ${sig.payload.raised ? 'raised their hand ✋' : 'lowered their hand'}`, 'info');
        }
      } catch {
        // ignore transient signaling races
      }
    }
  }

  function renderMessages() {
    const list = container.querySelector('#vc-chat-list');
    if (!list) return;
    const msgs = callData.messages || [];
    if (!msgs.length) {
      list.innerHTML = `<div style="text-align:center;color:var(--text-muted);font-size:0.83rem;margin-top:24px;">No messages yet. Say hello or share a link!</div>`;
      return;
    }
    list.innerHTML = msgs.map((m) => {
      const mine = m.sender_id === ctx.user.id;
      return `
        <div class="chat-bubble ${mine ? 'mine' : ''}">
          <div class="chat-bubble-meta">${escapeHtml(m.sender_name)} · ${escapeHtml(m.sender_role)}</div>
          <div>${escapeHtml(m.message)}</div>
        </div>
      `;
    }).join('');
    list.scrollTop = list.scrollHeight;
  }

  function updateLocalVideoEl() {
    const lv = container.querySelector('#vc-local-video');
    const lph = container.querySelector('#vc-local-placeholder');
    if (!lv) return;
    const activeStream = screenSharing && screenStream ? screenStream : localStream;
    if (activeStream && (camEnabled || screenSharing) && activeStream.getVideoTracks().length > 0) {
      lv.srcObject = activeStream;
      lv.style.display = 'block';
      if (lph) lph.style.display = 'none';
    } else {
      lv.style.display = 'none';
      if (lph) lph.style.display = 'block';
    }
  }

  function drawRoom() {
    const snap = callData.ai_snapshot || {};
    const peerJoined = isMentor ? callData.mentee_joined : callData.mentor_joined;

    container.innerHTML = `
      <div class="vcall-shell">
        <div class="vcall-main">
          <div class="vcall-topbar">
            <div>
              <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                <span class="badge badge-crimson">${ICONS.lock} Private 1:1 Room</span>
                <strong style="font-size:1.02rem;">${escapeHtml(callData.topic)}</strong>
              </div>
              <div style="font-size:0.8rem;color:#C7BEBB;margin-top:2px;">
                ${escapeHtml(callData.mentor_name)} &amp; ${escapeHtml(callData.mentee_name)} · ${escapeHtml(callData.slot_time)}
              </div>
            </div>
            <div style="display:flex;align-items:center;gap:10px;">
              <div class="vcall-timer">
                <span class="vcall-dot ${peerJoined ? '' : 'waiting'}" id="vc-peer-dot"></span>
                <span id="vc-peer-status">${peerJoined ? `${escapeHtml(peerName)} connected` : `Waiting for ${escapeHtml(peerName)}`}</span>
              </div>
              <div class="vcall-timer" id="vc-clock">${formatDuration(secondsElapsed)}</div>
            </div>
          </div>

          <div class="vcall-stage">
            <video id="vc-remote-video" class="vcall-remote-video" autoplay playsinline style="display:none;"></video>
            <div class="vcall-placeholder" id="vc-remote-placeholder">
              <div class="avatar avatar-lg" style="margin:0 auto 12px;width:74px;height:74px;font-size:1.5rem;background:${escapeHtml(callData.mentor_color || '#8B0000')};">
                ${escapeHtml(peerName.split(' ').map((x) => x[0]).join('').slice(0, 2).toUpperCase())}
              </div>
              <h3 style="color:#fff;margin-bottom:4px;">${escapeHtml(peerName)}</h3>
              <p style="color:#B7AEAB;font-size:0.85rem;margin:0;">
                ${peerJoined ? 'Connected to room (audio/video active)' : 'Waiting for participant to join this 1:1 call room...'}
              </p>
            </div>

            <div class="vcall-local-pip">
              <video id="vc-local-video" autoplay muted playsinline style="display:none;"></video>
              <div id="vc-local-placeholder" style="font-size:0.75rem;color:#C7BEBB;text-align:center;padding:8px;">Camera Off</div>
              <span class="vcall-pip-label">You${handRaised ? ' ✋' : ''}</span>
            </div>
          </div>

          <div class="vcall-controls">
            <button type="button" class="vcall-btn ${micEnabled ? '' : 'off'}" id="vc-mic-btn">
              ${micEnabled ? ICONS.mic : ICONS.micOff} <span>${micEnabled ? 'Mute' : 'Unmuted Off'}</span>
            </button>
            <button type="button" class="vcall-btn ${camEnabled ? '' : 'off'}" id="vc-cam-btn">
              ${camEnabled ? ICONS.video : ICONS.videoOff} <span>${camEnabled ? 'Camera On' : 'Camera Off'}</span>
            </button>
            <button type="button" class="vcall-btn ${screenSharing ? 'active' : ''}" id="vc-screen-btn">
              ${ICONS.monitor} <span>${screenSharing ? 'Stop Share' : 'Share Screen'}</span>
            </button>
            <button type="button" class="vcall-btn ${handRaised ? 'active' : ''}" id="vc-hand-btn">
              ${ICONS.hand} <span>${handRaised ? 'Lower Hand' : 'Raise Hand'}</span>
            </button>
            <button type="button" class="vcall-btn end" id="vc-end-btn">
              ${ICONS.phoneOff} <span>End Call</span>
            </button>
          </div>
        </div>

        <aside class="vcall-side">
          <div class="vcall-side-tabs">
            <button type="button" class="vcall-side-tab ${sideTab === 'chat' ? 'active' : ''}" data-stab="chat">Chat</button>
            <button type="button" class="vcall-side-tab ${sideTab === 'notes' ? 'active' : ''}" data-stab="notes">Notes</button>
            <button type="button" class="vcall-side-tab ${sideTab === 'ai' ? 'active' : ''}" data-stab="ai">AI Brief</button>
          </div>

          ${sideTab === 'chat' ? `
            <div class="vcall-side-body" id="vc-chat-list"></div>
            <form class="vcall-chat-form" id="vc-chat-form">
              <input class="input" id="vc-chat-input" placeholder="Type a message..." style="padding:8px 10px;" required />
              <button type="submit" class="btn btn-primary btn-sm">Send</button>
            </form>
          ` : sideTab === 'notes' ? `
            <div class="vcall-side-body">
              <label style="font-size:0.8rem;font-weight:700;">Shared 1:1 Session Notes</label>
              <textarea id="vc-notes-area" class="textarea" style="flex:1;min-height:220px;" placeholder="Write agreed action items, course links, and resume tweaks...">${escapeHtml(callData.shared_notes || '')}</textarea>
              <button type="button" class="btn btn-primary btn-sm" id="vc-save-notes">Save Shared Notes</button>
            </div>
          ` : `
            <div class="vcall-side-body">
              ${callData.include_ai_snapshot && Object.keys(snap).length ? `
                <div class="why-box" style="margin:0;">
                  <div class="why-box-title">${ICONS.sparkles} Shared AI Snapshot</div>
                  <p style="margin:0 0 8px;font-size:0.83rem;">${escapeHtml(snap.summary || '')}</p>
                  <div class="chips">
                    ${snap.top_career ? `<span class="chip chip-crimson">${escapeHtml(snap.top_career)} (${snap.match_score || '—'}%)</span>` : ''}
                    ${snap.ats_score !== undefined ? `<span class="chip">ATS: ${snap.ats_score}/100</span>` : ''}
                    ${snap.skill_match_percent !== undefined ? `<span class="chip">Skill Match: ${snap.skill_match_percent}%</span>` : ''}
                    ${(snap.missing_skills || []).map((ms) => `<span class="chip chip-miss">Gap: ${escapeHtml(ms)}</span>`).join('')}
                  </div>
                </div>
              ` : `<p style="font-size:0.84rem;color:var(--text-muted);">No AI snapshot attached to this session.</p>`}
            </div>
          `}
        </aside>
      </div>
    `;

    updateLocalVideoEl();
    if (sideTab === 'chat') renderMessages();

    container.querySelectorAll('[data-stab]').forEach((b) => {
      b.addEventListener('click', () => { sideTab = b.dataset.stab; drawRoom(); });
    });

    container.querySelector('#vc-mic-btn').addEventListener('click', () => {
      micEnabled = !micEnabled;
      if (localStream) localStream.getAudioTracks().forEach((t) => { t.enabled = micEnabled; });
      drawRoom();
    });

    container.querySelector('#vc-cam-btn').addEventListener('click', () => {
      camEnabled = !camEnabled;
      if (localStream) localStream.getVideoTracks().forEach((t) => { t.enabled = camEnabled; });
      drawRoom();
    });

    container.querySelector('#vc-screen-btn').addEventListener('click', async () => {
      if (screenSharing) {
        if (screenStream) screenStream.getTracks().forEach((t) => t.stop());
        screenStream = null;
        screenSharing = false;
        drawRoom();
        return;
      }
      if (!navigator.mediaDevices?.getDisplayMedia) {
        ctx.toast('Screen sharing is not supported in this browser.', 'error');
        return;
      }
      try {
        screenStream = await navigator.mediaDevices.getDisplayMedia({ video: true });
        screenSharing = true;
        const track = screenStream.getVideoTracks()[0];
        if (pc && track) {
          const sender = pc.getSenders().find((s) => s.track && s.track.kind === 'video');
          if (sender) sender.replaceTrack(track);
        }
        track.onended = () => {
          screenSharing = false;
          screenStream = null;
          if (!destroyed) drawRoom();
        };
        drawRoom();
      } catch {
        ctx.toast('Screen share cancelled.', 'info');
      }
    });

    container.querySelector('#vc-hand-btn').addEventListener('click', async () => {
      handRaised = !handRaised;
      drawRoom();
      try {
        await api.post(`/api/calls/${bookingId}/signal`, {
          signal_type: 'hand',
          payload: { raised: handRaised },
        });
      } catch {
        // ignore
      }
    });

    container.querySelector('#vc-end-btn').addEventListener('click', cleanupAndExit);

    const chatForm = container.querySelector('#vc-chat-form');
    if (chatForm) {
      chatForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const inp = container.querySelector('#vc-chat-input');
        const msg = inp.value.trim();
        if (!msg) return;
        inp.value = '';
        try {
          const res = await api.post(`/api/calls/${bookingId}/chat`, { message: msg });
          callData.messages.push(res.message);
          renderMessages();
        } catch (err) {
          ctx.toast(err.message, 'error');
        }
      });
    }

    const saveNotesBtn = container.querySelector('#vc-save-notes');
    if (saveNotesBtn) {
      saveNotesBtn.addEventListener('click', async () => {
        const val = container.querySelector('#vc-notes-area').value;
        try {
          await api.put(`/api/calls/${bookingId}/notes`, { shared_notes: val });
          callData.shared_notes = val;
          ctx.toast('Shared session notes saved.', 'success');
        } catch (err) {
          ctx.toast(err.message, 'error');
        }
      });
    }
  }

  async function cleanupAndExit() {
    destroyed = true;
    clearInterval(pollTimer);
    clearInterval(clockTimer);
    if (localStream) localStream.getTracks().forEach((t) => t.stop());
    if (screenStream) screenStream.getTracks().forEach((t) => t.stop());
    if (pc) pc.close();
    try {
      await api.post(`/api/calls/${bookingId}/presence`, { joined: false });
    } catch {
      // ignore
    }
    onExit();
  }

  await api.post(`/api/calls/${bookingId}/presence`, { joined: true }).catch(() => {});
  await initMedia();
  drawRoom();
  await setupPeerConnection();

  clockTimer = setInterval(() => {
    if (destroyed) return;
    secondsElapsed++;
    const el = container.querySelector('#vc-clock');
    if (el) el.textContent = formatDuration(secondsElapsed);
  }, 1000);

  pollTimer = setInterval(async () => {
    if (destroyed) return;
    try {
      const res = await api.get(`/api/calls/${bookingId}?after_signal=${lastSignalId}`);
      const c = res.call;
      callData.mentor_joined = c.mentor_joined;
      callData.mentee_joined = c.mentee_joined;
      if ((c.messages || []).length !== (callData.messages || []).length) {
        callData.messages = c.messages;
        if (sideTab === 'chat') renderMessages();
      }
      const peerJoined = isMentor ? c.mentor_joined : c.mentee_joined;
      const dot = container.querySelector('#vc-peer-dot');
      const pst = container.querySelector('#vc-peer-status');
      if (dot) dot.className = `vcall-dot ${peerJoined ? '' : 'waiting'}`;
      if (pst) pst.textContent = peerJoined ? `${peerName} connected` : `Waiting for ${peerName}`;
      await handleSignals(c.signals || []);
    } catch {
      // ignore transient poll errors
    }
  }, 2200);
}
