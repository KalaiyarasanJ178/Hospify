// hospify.js — Shared utilities

// ── Toast system ───────────────────────────────
const ToastSystem = (() => {
  let container = null;

  function getContainer() {
    if (!container) {
      container = document.createElement('div');
      container.id = 'toast-container';
      document.body.appendChild(container);
    }
    return container;
  }

  function show(message, type = 'info', duration = 3500) {
    const icons = { success: '✓', error: '✕', info: 'ℹ', warn: '⚠' };
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `<span>${icons[type]}</span><span>${message}</span>`;
    getContainer().appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateX(20px)';
      toast.style.transition = 'all 0.3s';
      setTimeout(() => toast.remove(), 300);
    }, duration);
  }

  return { success: m => show(m,'success'), error: m => show(m,'error'), info: m => show(m,'info'), warn: m => show(m,'warn') };
})();

// ── API helpers ────────────────────────────────
async function apiFetch(url, options = {}) {
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
    body: options.body ? JSON.stringify(options.body) : undefined
  });
  return res.json();
}

// ── Logout ─────────────────────────────────────
async function logout() {
  await apiFetch('/api/logout', { method: 'POST' });
  window.location.href = '/login';
}

// ── Badge helpers ──────────────────────────────
function tokenBadge(status) {
  const map = {
    WAITING:     ['badge-waiting',    '◷ Waiting'],
    CALLED:      ['badge-called',     '📢 Called'],
    IN_PROGRESS: ['badge-inprogress', '⚡ Active'],
    COMPLETED:   ['badge-completed',  '✓ Done'],
  };
  const [cls, label] = map[status] || ['badge-medium', status];
  return `<span class="badge ${cls}">${label}</span>`;
}

function severityBadge(sev) {
  const map = {
    critical: ['badge-critical', '🔴 Critical'],
    high:     ['badge-high',     '🟠 High'],
    medium:   ['badge-medium',   '🔵 Medium'],
    low:      ['badge-low',      '🟢 Low'],
  };
  const [cls, label] = map[sev] || ['badge-medium', sev];
  return `<span class="badge ${cls}">${label}</span>`;
}

function fatigueMeter(score) {
  const color = score >= 80 ? 'var(--red)' : score >= 60 ? 'var(--amber)' : 'var(--teal)';
  const label = score >= 80 ? '⚠ High Fatigue' : score >= 60 ? '↑ Moderate' : '✓ Good';
  return `
    <div>
      <div style="display:flex;justify-content:space-between;font-size:0.72rem;color:var(--text3);margin-bottom:0.3rem;">
        <span>Fatigue Level</span><span style="color:${color}">${label}</span>
      </div>
      <div class="meter-bar"><div class="meter-fill" style="width:${score}%;background:${color}"></div></div>
    </div>`;
}

function riskLabel(level) {
  const map = { low:'var(--green)', medium:'var(--amber)', high:'var(--red)' };
  return `<span style="font-size:0.72rem;font-weight:600;color:${map[level]||'var(--text3)'}">Overload Risk: ${level?.toUpperCase()}</span>`;
}

// ── Lightweight SVG charts (no dependencies) ────
function drawLineChart(canvasId, data, keys, colors, labels) {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const W = canvas.width, H = canvas.height;
  const pad = { top: 20, right: 20, bottom: 36, left: 44 };
  const iW = W - pad.left - pad.right, iH = H - pad.top - pad.bottom;

  ctx.clearRect(0, 0, W, H);

  const allVals = keys.flatMap(k => data.map(d => d[k]));
  const minV = 0, maxV = Math.max(...allVals) * 1.1;

  // Grid lines
  ctx.strokeStyle = 'rgba(30,45,64,0.8)';
  ctx.lineWidth = 1;
  for (let i = 0; i <= 4; i++) {
    const y = pad.top + (iH / 4) * i;
    ctx.beginPath(); ctx.moveTo(pad.left, y); ctx.lineTo(pad.left + iW, y); ctx.stroke();
    const val = Math.round(maxV - (maxV / 4) * i);
    ctx.fillStyle = '#64748b'; ctx.font = '10px JetBrains Mono, monospace';
    ctx.textAlign = 'right'; ctx.fillText(val, pad.left - 6, y + 4);
  }

  // X labels
  data.forEach((d, i) => {
    const x = pad.left + (iW / (data.length - 1)) * i;
    ctx.fillStyle = '#64748b'; ctx.font = '10px Space Grotesk, sans-serif';
    ctx.textAlign = 'center'; ctx.fillText(d.time || d.day, x, H - 8);
  });

  // Lines
  keys.forEach((k, ki) => {
    const pts = data.map((d, i) => ({
      x: pad.left + (iW / (data.length - 1)) * i,
      y: pad.top + iH - ((d[k] - minV) / (maxV - minV)) * iH
    }));

    // Fill
    ctx.beginPath();
    ctx.moveTo(pts[0].x, pts[0].y);
    pts.forEach(p => ctx.lineTo(p.x, p.y));
    ctx.lineTo(pts[pts.length-1].x, pad.top + iH);
    ctx.lineTo(pts[0].x, pad.top + iH);
    ctx.closePath();
    ctx.fillStyle = colors[ki].replace(')', ',0.08)').replace('rgb','rgba');
    ctx.fill();

    // Line
    ctx.beginPath();
    ctx.strokeStyle = colors[ki]; ctx.lineWidth = 2; ctx.lineJoin = 'round';
    if (ki > 0) { ctx.setLineDash([5,4]); } else { ctx.setLineDash([]); }
    ctx.moveTo(pts[0].x, pts[0].y);
    pts.forEach(p => ctx.lineTo(p.x, p.y));
    ctx.stroke(); ctx.setLineDash([]);

    // Dots
    pts.forEach(p => {
      ctx.beginPath(); ctx.arc(p.x, p.y, 3, 0, Math.PI * 2);
      ctx.fillStyle = colors[ki]; ctx.fill();
    });
  });

  // Legend
  if (labels) {
    let lx = pad.left;
    labels.forEach((l, i) => {
      ctx.fillStyle = colors[i]; ctx.fillRect(lx, 5, 12, 3);
      ctx.fillStyle = '#94a3b8'; ctx.font = '10px Space Grotesk, sans-serif';
      ctx.textAlign = 'left'; ctx.fillText(l, lx + 16, 11);
      lx += ctx.measureText(l).width + 30;
    });
  }
}

// ── ML Predict helper ─────────────────────────
async function predictWait(tokensAhead, doctorActive, avgTime, severity) {
  try {
    const res = await apiFetch('/api/predict', {
      method: 'POST',
      body: { tokens_ahead: tokensAhead, doctor_active_patients: doctorActive, doctor_avg_consult_time: avgTime, severity_level: severity }
    });
    return res.predicted_wait_time;
  } catch { return null; }
}
