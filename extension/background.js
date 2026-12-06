// Sign Shield background worker. Does the scanner fetch, since page CSP can block fetches from the page.
const SCANNER_URL = 'http://localhost:8000';
const TIMEOUT_MS = 8000; // CONTRACT section 8
const MOCK_SCANNER = false; // true = answer from dev-fixtures/ instead of the scanner
const VERDICTS = new Set(['green', 'amber', 'red']);

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (!msg || msg.type !== 'scan') return;
  (MOCK_SCANNER ? mockScan(msg.body) : scan(msg.body)).then(
    (data) => sendResponse({ ok: true, data }),
    (err) => sendResponse({ ok: false, error: String((err && err.message) || err) })
  );
  return true; // async sendResponse
});

async function scan(body) {
  let res;
  try {
    res = await fetch(`${SCANNER_URL}/scan`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
  } catch (err) {
    throw new Error(err && err.name === 'TimeoutError' ? 'Scanner timed out' : 'Scanner unreachable');
  }
  if (!res.ok) throw new Error(`Scanner returned HTTP ${res.status}`);
  return check(await res.json());
}

function check(data) {
  if (!data || typeof data.in_scope !== 'boolean') throw new Error('Scanner reply was not understood');
  if (data.in_scope && !VERDICTS.has(data.verdict)) throw new Error('Scanner reply had no verdict');
  return data;
}

// Red for Permits and unlimited approvals, green for everything else.
async function mockScan(body) {
  const tx = (Array.isArray(body.params) && body.params[0]) || {};
  const data = String(tx.data || tx.input || '').toLowerCase();
  const isApproval = data.startsWith('0x095ea7b3') || data.startsWith('0x39509351');
  const unlimited = isApproval && data.slice(74, 138) === 'f'.repeat(64);
  const red = String(body.method).startsWith('eth_signTypedData') || unlimited;
  const file = red ? 'response_red_example.json' : 'response_green_example.json';
  const fixture = await (await fetch(chrome.runtime.getURL(`dev-fixtures/${file}`))).json();
  await new Promise((r) => setTimeout(r, 600)); // so the Checking state is visible
  return check({ ...fixture, request_id: body.request_id });
}
