"""On-chain and block explorer lookups. Every lookup has a short timeout and may fail;
failures are reported as incomplete checks, never as "safe"."""
from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field

import httpx

import settings

log = logging.getLogger("scanner.chain")

ETHERSCAN_V2 = "https://api.etherscan.io/v2/api"

SEL_SYMBOL = "0x95d89b41"
SEL_NAME = "0x06fdde03"
SEL_DECIMALS = "0x313ce567"
SEL_BALANCE_OF = "0x70a08231"


class LookupFailed(Exception):
    pass


# ---------- tiny TTL cache (per address, 10 minutes) ----------
_cache: dict[tuple, tuple[float, object]] = {}


def _cache_get(key):
    hit = _cache.get(key)
    if hit and hit[0] > time.monotonic():
        return hit[1]
    return None


def _cache_put(key, value, ttl=settings.CACHE_TTL_S):
    if len(_cache) > 5000:
        _cache.clear()
    _cache[key] = (time.monotonic() + ttl, value)


def clear_cache():
    _cache.clear()


# ---------- low-level calls ----------
_client: httpx.AsyncClient | None = None


def client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(timeout=settings.LOOKUP_TIMEOUT_S, follow_redirects=False)
    return _client


async def rpc(chain_id: int, method: str, params: list):
    url = settings.rpc_url(chain_id)
    if not url:
        raise LookupFailed("no RPC URL for this chain")
    try:
        r = await client().post(url, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
        r.raise_for_status()
        j = r.json()
    except (httpx.HTTPError, ValueError) as e:
        raise LookupFailed(f"rpc {method}: {type(e).__name__}")
    if "error" in j or "result" not in j:
        raise LookupFailed(f"rpc {method} error")
    return j["result"]


async def etherscan(chain_id: int, **params):
    if not settings.ETHERSCAN_API_KEY:
        raise LookupFailed("no ETHERSCAN_API_KEY")
    q = {"chainid": str(chain_id), "apikey": settings.ETHERSCAN_API_KEY, **params}
    try:
        r = await client().get(ETHERSCAN_V2, params=q)
        r.raise_for_status()
        j = r.json()
    except (httpx.HTTPError, ValueError) as e:
        raise LookupFailed(f"etherscan {params.get('action')}: {type(e).__name__}")
    return j


async def eth_call(chain_id: int, to: str, data: str) -> str:
    res = await rpc(chain_id, "eth_call", [{"to": to, "data": data}, "latest"])
    if not isinstance(res, str) or not res.startswith("0x"):
        raise LookupFailed("bad eth_call result")
    return res


def _abi_string(hexdata: str) -> str | None:
    b = bytes.fromhex(hexdata[2:])
    if len(b) == 32:  # bytes32 symbols (MKR and friends)
        return b.rstrip(b"\x00").decode("utf-8", "replace") or None
    if len(b) < 64:
        return None
    off = int.from_bytes(b[:32], "big")
    ln = int.from_bytes(b[off : off + 32], "big")
    if ln > 256:
        return None
    return b[off + 32 : off + 32 + ln].decode("utf-8", "replace")


def clean_text(s: str | None, limit: int = 32) -> str | None:
    """Token names come from contracts the attacker controls. Keep printable chars only, and cap length."""
    if not s:
        return None
    s = "".join(ch for ch in s if ch.isprintable() and ch not in "<>`")
    s = " ".join(s.split())[:limit]
    return s or None


# ---------- individual checks ----------
async def is_contract(chain_id: int, addr: str) -> bool:
    key = ("code", chain_id, addr)
    if (v := _cache_get(key)) is not None:
        return v
    code = await rpc(chain_id, "eth_getCode", [addr, "latest"])
    if not isinstance(code, str):
        raise LookupFailed("bad getCode")
    v = code not in ("0x", "0x0", "")
    _cache_put(key, v)
    return v


async def creation_time(chain_id: int, addr: str) -> int:
    key = ("created", chain_id, addr)
    if (v := _cache_get(key)) is not None:
        return v
    j = await etherscan(chain_id, module="contract", action="getcontractcreation", contractaddresses=addr)
    res = j.get("result")
    if not isinstance(res, list) or not res or not isinstance(res[0], dict):
        raise LookupFailed("no creation record")
    rec = res[0]
    ts = rec.get("timestamp")
    if ts:
        v = int(ts)
    else:  # older response shape: go via the creation tx's block
        tx = await rpc(chain_id, "eth_getTransactionByHash", [rec.get("txHash")])
        blk = await rpc(chain_id, "eth_getBlockByNumber", [tx["blockNumber"], False])
        v = int(blk["timestamp"], 16)
    _cache_put(key, v)
    return v


async def is_verified(chain_id: int, addr: str) -> bool:
    key = ("verified", chain_id, addr)
    if (v := _cache_get(key)) is not None:
        return v
    j = await etherscan(chain_id, module="contract", action="getsourcecode", address=addr)
    res = j.get("result")
    if str(j.get("status")) != "1" or not isinstance(res, list) or not res:
        raise LookupFailed("getsourcecode failed")
    v = bool((res[0].get("SourceCode") or "").strip())
    _cache_put(key, v)
    return v


async def token_info(chain_id: int, token: str, nft: bool) -> dict:
    key = ("token", chain_id, token)
    if (v := _cache_get(key)) is not None:
        return v
    calls = [eth_call(chain_id, token, SEL_SYMBOL), eth_call(chain_id, token, SEL_NAME)]
    if not nft:
        calls.append(eth_call(chain_id, token, SEL_DECIMALS))
    out = await asyncio.gather(*calls, return_exceptions=True)
    sym = _abi_string(out[0]) if isinstance(out[0], str) else None
    name = _abi_string(out[1]) if isinstance(out[1], str) else None
    dec = None
    if not nft and isinstance(out[2], str) and len(out[2]) > 2:
        d = int(out[2], 16)
        dec = d if d <= 77 else None
    if sym is None and name is None and dec is None:
        raise LookupFailed("token has no symbol, name or decimals")
    v = {"symbol": clean_text(sym, 16), "name": clean_text(name, 40), "decimals": dec}
    _cache_put(key, v)
    return v


async def balance_of(chain_id: int, token: str, owner: str) -> int:
    # Balances change, so cache for 30 s only.
    key = ("bal", chain_id, token, owner)
    if (v := _cache_get(key)) is not None:
        return v
    data = SEL_BALANCE_OF + owner[2:].rjust(64, "0")
    res = await eth_call(chain_id, token, data)
    if len(res) < 66:
        raise LookupFailed("bad balanceOf")
    v = int(res[:66], 16)
    _cache_put(key, v, ttl=30)
    return v


# ---------- run everything in parallel ----------
@dataclass
class Lookups:
    is_contract: bool | None = None
    created_at: int | None = None
    verified: bool | None = None
    token: dict | None = None
    balance: int | None = None
    incomplete: list[str] = field(default_factory=list)


async def _timed(coro):
    return await asyncio.wait_for(coro, settings.LOOKUP_TIMEOUT_S)


async def run_lookups(chain_id: int, spender: str, token: str, owner: str, nft: bool) -> Lookups:
    tasks = {
        "is_contract": _timed(is_contract(chain_id, spender)),
        "contract_age": _timed(creation_time(chain_id, spender)),
        "verification": _timed(is_verified(chain_id, spender)),
        "token_info": _timed(token_info(chain_id, token, nft)),
    }
    if not nft:
        tasks["balance"] = _timed(balance_of(chain_id, token, owner))
    results = dict(zip(tasks, await asyncio.gather(*tasks.values(), return_exceptions=True)))

    lk = Lookups()
    failed = set()
    for k, v in results.items():
        if isinstance(v, BaseException):
            failed.add(k)
            log.info("lookup %s failed: %s", k, v if isinstance(v, LookupFailed) else type(v).__name__)
            continue
        if k == "is_contract":
            lk.is_contract = v
        elif k == "contract_age":
            lk.created_at = v
        elif k == "verification":
            lk.verified = v
        elif k == "token_info":
            lk.token = v
        elif k == "balance":
            lk.balance = v

    # A plain wallet has no creation record and no source code. That's not a failed check.
    if lk.is_contract is False:
        failed -= {"contract_age", "verification"}
        lk.created_at = lk.verified = None

    if lk.token is None:
        known = settings.known_token(chain_id, token)
        if known:
            lk.token = known
            failed.discard("token_info")

    order = ["contract_age", "verification", "balance", "token_info", "is_contract"]
    lk.incomplete = [k for k in order if k in failed]
    return lk
