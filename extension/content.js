// Sign Shield content script (isolated world). Relays held requests from inpage.js to the
// background worker and draws the popup in a closed Shadow DOM so the site can't style or click it.
const TIMEOUT_MS = 8000; // CONTRACT section 8

const TYPE_LABELS = {
  erc20_approve: 'Token approval',
  erc20_increase_allowance: 'Allowance increase',
  set_approval_for_all: 'NFT collection approval',
  erc2612_permit: 'Permit signature',
  permit2_allowance: 'Permit2 signature',
  permit2_transfer: 'Permit2 transfer signature',
};
const TX_TYPES = new Set(['erc20_approve', 'erc20_increase_allowance', 'set_approval_for_all']);
const BADGES = {
  red: 'HIGH RISK',
  amber: 'CAUTION',
  green: 'LOOKS OK',
  error: "COULDN'T CHECK",
  checking: 'CHECKING',
};

let queue = Promise.resolve(); // one popup at a time

window.addEventListener('message', (e) => {
  if (e.source !== window || !e.data || e.data.signShield !== 'scan') return;
  const body = e.data.body;
  if (!body || typeof body.request_id !== 'string') return;
  queue = queue
    .then(() => decide(body))
    .catch(() => true) // never leave the page hanging
    .then((allow) => window.postMessage({ signShield: 'decision', id: body.request_id, allow }, '*'));
});

async function decide(body) {
  if (!(await isEnabled())) return true;
  const popup = openPopup(body);
  let res;
  try {
    res = await Promise.race([
      chrome.runtime.sendMessage({ type: 'scan', body }),
      new Promise((resolve) => setTimeout(() => resolve({ ok: false, error: 'Scanner timed out' }), TIMEOUT_MS)),
    ]);
  } catch (err) {
    res = { ok: false, error: String((err && err.message) || err) }; // e.g. extension reloaded, refresh the page
  }
  if (!res) res = { ok: false, error: 'No reply from Sign Shield' };
  if (res.ok && res.data.in_scope === false) {
    popup.close();
    return true;
  }
  return popup.show(res);
}

async function isEnabled() {
  try {
    const { enabled } = await chrome.storage.local.get({ enabled: true });
    return enabled !== false;
  } catch {
    return true; // extension context gone, scan will fail and show the amber popup
  }
}

const shortAddr = (a) => (typeof a === 'string' && a.length > 12 ? `${a.slice(0, 6)}...${a.slice(-4)}` : a || '');

function openPopup(body) {
  const host = document.createElement('sign-shield-popup');
  host.setAttribute(
    'style',
    'all: initial !important; display: block !important; position: fixed !important; inset: 0 !important; z-index: 2147483647 !important;'
  );
  const root = host.attachShadow({ mode: 'closed' });
  root.innerHTML = `
<style>
  :host { all: initial; }
  * { box-sizing: border-box; }
  .backdrop { position: fixed; inset: 0; background: rgba(15, 18, 25, 0.55); display: flex;
    align-items: center; justify-content: center; padding: 16px;
    font: 14px/1.45 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }
  .card { width: min(440px, 100%); max-height: calc(100vh - 32px); overflow: auto; background: #ffffff;
    color: #1b1f24; border-radius: 12px; border-top: 6px solid var(--c); box-shadow: 0 20px 60px rgba(0,0,0,.45), 0 0 0 1px rgba(0,0,0,.08);
    padding: 18px 20px 16px; }
  .head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
  .brand { font-weight: 800; letter-spacing: .08em; font-size: 12px; color: #1b1f24; }
  .badge { font-weight: 800; font-size: 12px; letter-spacing: .06em; color: #fff; background: var(--c);
    padding: 4px 10px; border-radius: 999px; }
  .summary { margin: 0 0 14px; font-size: 15px; color: #1b1f24; background: var(--bg); border-left: 4px solid var(--c);
    padding: 10px 12px; border-radius: 6px; }
  dl { display: grid; grid-template-columns: 92px 1fr; gap: 6px 10px; margin: 0 0 12px; }
  dt { color: #57606a; }
  dd { margin: 0; word-break: break-word; }
  .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 13px; }
  ul { margin: 0 0 12px; padding: 0; list-style: none; }
  li { display: flex; justify-content: space-between; gap: 10px; padding: 5px 0; border-top: 1px solid #eaeef2; }
  li span:last-child { font-weight: 700; color: #57606a; white-space: nowrap; }
  .note { margin: 0 0 12px; font-size: 13px; color: #8a5a00; }
  .meta { font-size: 11px; color: #6e7781; margin: 0 0 12px; }
  .buttons { display: flex; gap: 10px; }
  button { flex: 1; font: inherit; font-weight: 700; padding: 10px 12px; border-radius: 8px; cursor: pointer; }
  .block { background: #1b1f24; color: #fff; border: 2px solid #1b1f24; }
  .continue { background: #fff; color: #1b1f24; border: 2px solid #8c959f; }
  button:focus-visible { outline: 3px solid #0969da; outline-offset: 2px; }
  .spinner { display: inline-block; width: 14px; height: 14px; border: 2px solid #d0d7de; border-top-color: var(--c);
    border-radius: 50%; animation: spin .8s linear infinite; vertical-align: -2px; margin-right: 8px; }
  @keyframes spin { to { transform: rotate(360deg); } }
  [hidden] { display: none !important; }
</style>
<div class="backdrop">
  <div class="card" role="alertdialog" aria-modal="true" aria-labelledby="ss-badge" aria-describedby="ss-summary">
    <div class="head"><span class="brand">SIGN SHIELD</span><span class="badge" id="ss-badge"></span></div>
    <p class="summary" id="ss-summary"></p>
    <dl id="ss-rows"></dl>
    <ul id="ss-signals" hidden></ul>
    <p class="note" id="ss-note" hidden></p>
    <p class="meta" id="ss-meta" hidden></p>
    <div class="buttons" id="ss-buttons" hidden>
      <button class="block" id="ss-block" type="button">Block</button>
      <button class="continue" id="ss-continue" type="button">Continue</button>
    </div>
  </div>
</div>`;
  const $ = (id) => root.getElementById(id);
  const card = root.querySelector('.card');

  function setState(state) {
    const colors = {
      red: ['#c62828', '#fdecea'],
      amber: ['#b45f06', '#fff4e5'],
      error: ['#b45f06', '#fff4e5'],
      green: ['#2e7d32', '#e8f5e9'],
      checking: ['#57606a', '#f3f4f6'],
    }[state];
    card.style.setProperty('--c', colors[0]);
    card.style.setProperty('--bg', colors[1]);
    $('ss-badge').textContent = BADGES[state];
  }

  function addRow(label, value, mono) {
    if (value === null || value === undefined || value === '') return;
    const dt = document.createElement('dt');
    const dd = document.createElement('dd');
    dt.textContent = label;
    dd.textContent = String(value);
    if (mono) dd.className = 'mono';
    $('ss-rows').append(dt, dd);
  }

  // Checking state
  setState('checking');
  const spin = document.createElement('span');
  spin.className = 'spinner';
  $('ss-summary').append(spin, 'Checking this request before it reaches your wallet...');
  addRow('Site', body.origin);
  addRow('Method', body.method, true);
  (document.documentElement || document).appendChild(host);

  let onKey = null;
  function close() {
    if (onKey) document.removeEventListener('keydown', onKey, true);
    host.remove();
  }

  function show(res) {
    $('ss-summary').textContent = '';
    $('ss-rows').textContent = '';

    if (!res.ok) {
      setState('error');
      $('ss-summary').textContent =
        "Sign Shield couldn't check this request. Only continue if you trust this site and expected this request.";
      addRow('Site', body.origin);
      addRow('Method', body.method, true);
      addRow('Reason', res.error);
    } else {
      const d = res.data;
      const det = d.details || {};
      const token = det.token || {};
      setState(d.verdict);
      $('ss-summary').textContent = d.summary || 'Sign Shield checked this request.';
      addRow('Type', TYPE_LABELS[d.request_type] || d.request_type);
      addRow('Token', [token.symbol || shortAddr(token.address), det.amount_display].filter(Boolean).join(', '));
      if (typeof det.exposure_percent === 'number') addRow('Exposed', `${det.exposure_percent}% of your balance`);
      addRow('Spender', shortAddr(det.spender), true);
      addRow('Expires', det.expiry_display || (TX_TYPES.has(d.request_type) ? 'Never' : null));
      addRow('Site', body.origin);

      const signals = Array.isArray(d.signals) ? d.signals : [];
      for (const s of signals) {
        const li = document.createElement('li');
        const label = document.createElement('span');
        const pts = document.createElement('span');
        label.textContent = s.label || s.id;
        pts.textContent = typeof s.points === 'number' ? (s.points > 0 ? `+${s.points}` : `−${-s.points}`) : '';
        li.append(label, pts);
        $('ss-signals').append(li);
      }
      $('ss-signals').hidden = signals.length === 0;

      const missing = Array.isArray(d.incomplete_checks) ? d.incomplete_checks : [];
      if (missing.length) {
        $('ss-note').textContent = `Some checks could not be completed: ${missing.map((m) => String(m).replace(/_/g, ' ')).join(', ')}.`;
        $('ss-note').hidden = false;
      }

      const meta = [];
      if (d.summary_source === 'ai') meta.push('AI explanation');
      if (d.summary_source === 'template') meta.push('Template explanation');
      if (typeof d.latency_ms === 'number') meta.push(`checked in ${d.latency_ms} ms`);
      if (meta.length) {
        $('ss-meta').textContent = meta.join(' · ');
        $('ss-meta').hidden = false;
      }
    }

    $('ss-buttons').hidden = false;
    $('ss-block').focus();

    return new Promise((resolve) => {
      const done = (allow) => {
        close();
        resolve(allow);
      };
      $('ss-block').addEventListener('click', (e) => e.isTrusted && done(false));
      $('ss-continue').addEventListener('click', (e) => e.isTrusted && done(true));
      onKey = (e) => {
        if (e.key === 'Escape' && e.isTrusted) {
          e.preventDefault();
          e.stopPropagation();
          done(false);
        }
      };
      document.addEventListener('keydown', onKey, true);
    });
  }

  return { show, close };
}
