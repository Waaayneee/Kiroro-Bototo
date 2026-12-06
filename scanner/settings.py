"""Configuration: env vars, protected domains, trusted spenders, demo deployments."""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
load_dotenv(HERE / ".env")

log = logging.getLogger("scanner")

SEPOLIA_CHAIN_ID = 11155111

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "").strip() or "gpt-5.4-nano"
OPENAI_REASONING_EFFORT = os.getenv("OPENAI_REASONING_EFFORT", "").strip() or "low"
ETHERSCAN_API_KEY = os.getenv("ETHERSCAN_API_KEY", "").strip()

AI_TIMEOUT_S = 3.0
LOOKUP_TIMEOUT_S = 2.0
CACHE_TTL_S = 600
MAX_BODY_BYTES = 64 * 1024

DEPLOYMENTS_PATH = Path(
    os.getenv("DEPLOYMENTS_PATH", "").strip() or (HERE.parent / "demo" / "deployments.json")
)


def rpc_url(chain_id: int) -> str | None:
    url = os.getenv(f"RPC_URL_{chain_id}", "").strip()
    if not url and chain_id == SEPOLIA_CHAIN_ID:
        url = os.getenv("SEPOLIA_RPC_URL", "").strip()
    return url or None


def _load_json(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


PROTECTED_DOMAINS: list[str] = [
    d.lower().strip(".") for d in _load_json(HERE / "config" / "protected_domains.json")["domains"]
]

_TRUSTED_RAW = _load_json(HERE / "config" / "trusted_spenders.json")
_TRUSTED_STATIC: dict[str, set[str]] = {
    k: {a.lower() for a in v} for k, v in _TRUSTED_RAW.items() if not k.startswith("_")
}

# demo/deployments.json is owned by Role 3. Read only. Reloaded when the file changes,
# so the scanner picks it up even if it was started before Role 3 pushed.
_deploy_cache: dict = {"mtime": None, "data": None}


def deployments() -> dict | None:
    try:
        mtime = DEPLOYMENTS_PATH.stat().st_mtime
    except OSError:
        return None
    if _deploy_cache["mtime"] != mtime:
        try:
            data = _load_json(DEPLOYMENTS_PATH)
            if not isinstance(data, dict):
                raise ValueError("not an object")
            _deploy_cache.update(mtime=mtime, data=data)
            log.info("loaded %s", DEPLOYMENTS_PATH)
        except Exception as e:  # bad file must not crash the scanner
            log.warning("could not read %s: %s", DEPLOYMENTS_PATH, e)
            _deploy_cache.update(mtime=mtime, data=None)
    return _deploy_cache["data"]


def trusted_spenders(chain_id: int) -> set[str]:
    out = set(_TRUSTED_STATIC.get("*", set())) | _TRUSTED_STATIC.get(str(chain_id), set())
    d = deployments()
    if d and int(d.get("chain_id", chain_id)) == chain_id:
        for a in d.get("trusted_spenders") or []:
            if isinstance(a, str):
                out.add(a.lower())
    return out


def known_token(chain_id: int, address: str) -> dict | None:
    """Token info from deployments.json, used when the on-chain lookup fails."""
    d = deployments()
    if not d or int(d.get("chain_id", chain_id)) != chain_id:
        return None
    t = d.get("mock_token") or {}
    if isinstance(t.get("address"), str) and t["address"].lower() == address.lower():
        return {
            "symbol": t.get("symbol"),
            "name": t.get("name"),
            "decimals": t.get("decimals"),
        }
    return None
