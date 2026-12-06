// Sign Shield page script. Runs in the page's own JS world at document_start.
// Wraps every wallet provider's request(). Approvals and Permits (CONTRACT section 3)
// are held until the user picks Block or Continue. Everything else goes straight through.
(() => {
  const MARK = Symbol.for('signShield.wrapped');
  const post = window.postMessage.bind(window);
  const pending = new Map();

  const SELECTORS = new Map([
    ['0x095ea7b3', 'erc20_approve'],
    ['0x39509351', 'erc20_increase_allowance'],
    ['0xa22cb465', 'set_approval_for_all'],
  ]);
  const PRIMARY_TYPES = new Map([
    ['Permit', 'erc2612_permit'],
    ['PermitSingle', 'permit2_allowance'],
    ['PermitBatch', 'permit2_allowance'],
    ['PermitTransferFrom', 'permit2_transfer'],
    ['PermitBatchTransferFrom', 'permit2_transfer'],
  ]);
  const TYPED_METHODS = new Set(['eth_signTypedData_v4', 'eth_signTypedData_v3']);

  function txOf(params) {
    const tx = Array.isArray(params) ? params[0] : null;
    return tx && typeof tx === 'object' ? tx : null;
  }

  function typedDataOf(params) {
    try {
      const td = Array.isArray(params) ? params[1] : null;
      const obj = typeof td === 'string' ? JSON.parse(td) : td;
      return obj && typeof obj === 'object' ? obj : null;
    } catch {
      return null;
    }
  }

  // Returns the CONTRACT request_type, or null when out of scope.
  function classify(method, params) {
    if (method === 'eth_sendTransaction') {
      const tx = txOf(params);
      const data = tx ? String(tx.data || tx.input || '').toLowerCase() : '';
      return SELECTORS.get(data.slice(0, 10)) || null;
    }
    if (TYPED_METHODS.has(method)) {
      const td = typedDataOf(params);
      return (td && PRIMARY_TYPES.get(td.primaryType)) || null;
    }
    return null;
  }

  function newId() {
    return Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, '0')).join('');
  }

  function withTimeout(promise, ms) {
    return Promise.race([promise, new Promise((resolve) => setTimeout(() => resolve(null), ms))]).catch(() => null);
  }

  function toChainId(v) {
    if (v === null || v === undefined || v === '') return null;
    const n = Number(v);
    return Number.isSafeInteger(n) ? n : null;
  }

  function isAddress(v) {
    return typeof v === 'string' && /^0x[0-9a-fA-F]{40}$/.test(v);
  }

  // JSON-safe copy for the scanner. The original params go to the wallet untouched.
  function jsonCopy(v) {
    try {
      return JSON.parse(JSON.stringify(v, (_, x) => (typeof x === 'bigint' ? x.toString() : x)));
    } catch {
      return null;
    }
  }

  async function buildScanBody(provider, orig, args) {
    const tx = args.method === 'eth_sendTransaction' ? txOf(args.params) : null;
    const td = tx ? null : typedDataOf(args.params);
    const ask = (method) => {
      try {
        return withTimeout(Promise.resolve(orig.call(provider, { method })), 1500);
      } catch {
        return null;
      }
    };

    let chainId = toChainId(await ask('eth_chainId'));
    if (chainId === null) chainId = toChainId(tx ? tx.chainId : td && td.domain && td.domain.chainId);

    let from = tx ? tx.from : args.params[0];
    if (!isAddress(from)) {
      const accounts = await ask('eth_accounts');
      from = Array.isArray(accounts) && isAddress(accounts[0]) ? accounts[0] : null;
    }

    return {
      request_id: newId(),
      origin: location.hostname,
      chain_id: chainId,
      from,
      method: args.method,
      params: jsonCopy(args.params),
    };
  }

  // Hand the request to the content script and wait for the user's choice.
  function askUser(body) {
    return new Promise((resolve) => {
      pending.set(body.request_id, resolve);
      post({ signShield: 'scan', body }, '*');
    });
  }

  window.addEventListener('message', (e) => {
    if (e.source !== window || !e.data || e.data.signShield !== 'decision') return;
    const resolve = pending.get(e.data.id);
    if (!resolve) return;
    pending.delete(e.data.id);
    resolve(e.data.allow === true);
  });

  function userRejected() {
    return Object.assign(new Error('User rejected the request.'), { code: 4001 });
  }

  function wrap(provider) {
    try {
      if (!provider || (typeof provider !== 'object' && typeof provider !== 'function')) return;
      const orig = provider.request;
      if (typeof orig === 'function' && !orig[MARK]) {
        const wrapped = function (args) {
          if (!args || !classify(args.method, args.params)) return orig.apply(this, arguments);
          const self = this;
          return (async () => {
            const body = await buildScanBody(provider, orig, args);
            if (!(await askUser(body))) throw userRejected();
            return orig.call(self, args);
          })();
        };
        wrapped[MARK] = true;
        try {
          provider.request = wrapped;
        } catch {}
        if (provider.request !== wrapped) {
          Object.defineProperty(provider, 'request', { value: wrapped, writable: true, configurable: true });
        }
      }
      if (Array.isArray(provider.providers)) provider.providers.forEach(wrap);
    } catch (err) {
      console.warn('[Sign Shield] could not wrap a wallet provider', err);
    }
  }

  const check = () => wrap(window.ethereum);

  // Wallet injected before us, or after us (events, then a short poll as a fallback).
  check();
  window.addEventListener('ethereum#initialized', check);
  document.addEventListener('DOMContentLoaded', check);
  window.addEventListener('load', check);
  let polls = 0;
  const timer = setInterval(() => {
    check();
    if (++polls >= 200) clearInterval(timer); // 10 s
  }, 50);

  // EIP-6963 wallets. Ask them to announce again in case they did before we listened.
  window.addEventListener('eip6963:announceProvider', (e) => wrap(e.detail && e.detail.provider));
  window.dispatchEvent(new Event('eip6963:requestProvider'));
})();
