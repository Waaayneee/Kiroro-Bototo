"""Run from scanner/:  python -m pytest -q

The network tests swap the HTTP transport for a fake RPC node, Etherscan and OpenAI,
so the real parsing code in chain.py and explain.py runs without keys or internet."""
from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path

import httpx
import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

import chain  # noqa: E402
import explain  # noqa: E402
import settings  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from main import app  # noqa: E402

FIX = HERE.parent / "shared" / "fixtures"
SPENDER = "0x7a3f9c2e8b1d4a6f5e0c3b2a19d8e7f6a5b4c3d2"
TOKEN = "0x1111111111111111111111111111111111111111"
USER = "0x1234567890abcdef1234567890abcdef12345678"

client = TestClient(app)


def fixture(name: str) -> dict:
    return json.loads((FIX / name).read_text())


def scan(body) -> httpx.Response:
    return client.post("/scan", json=body)


@pytest.fixture(autouse=True)
def offline(monkeypatch, tmp_path):
    """Default: no keys, no deployments file, empty cache."""
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")
    monkeypatch.setattr(settings, "ETHERSCAN_API_KEY", "")
    monkeypatch.setattr(settings, "DEPLOYMENTS_PATH", tmp_path / "missing.json")
    monkeypatch.delenv("SEPOLIA_RPC_URL", raising=False)
    settings._deploy_cache.update(mtime=None, data=None)
    chain.clear_cache()
    chain._client = None
    explain._transport = None
    yield
    chain._client = None


# ---------------- fake upstreams ----------------
def abi_string(s: str) -> str:
    b = s.encode()
    return "0x" + (32).to_bytes(32, "big").hex() + len(b).to_bytes(32, "big").hex() + b.ljust(32, b"\0").hex()


def make_chain(*, spender_code="0x6080", created_ago=3 * 3600, verified=False, balance=850_000_000):
    now = int(time.time())

    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.host == "rpc.test":
            j = json.loads(req.content)
            m, p = j["method"], j["params"]
            if m == "eth_getCode":
                res = spender_code
            elif m == "eth_call":
                sel = p[0]["data"][:10]
                res = {
                    chain.SEL_SYMBOL: abi_string("mUSDT"),
                    chain.SEL_NAME: abi_string("Mock USD"),
                    chain.SEL_DECIMALS: "0x" + (6).to_bytes(32, "big").hex(),
                    chain.SEL_BALANCE_OF: "0x" + balance.to_bytes(32, "big").hex(),
                }[sel]
            else:
                return httpx.Response(200, json={"jsonrpc": "2.0", "id": 1, "error": {"code": -1}})
            return httpx.Response(200, json={"jsonrpc": "2.0", "id": 1, "result": res})
        if req.url.host == "api.etherscan.io":
            q = req.url.params
            assert q["chainid"] == "11155111"
            if q["action"] == "getcontractcreation":
                if spender_code == "0x":
                    return httpx.Response(200, json={"status": "0", "message": "No data found", "result": None})
                return httpx.Response(200, json={"status": "1", "result": [
                    {"contractAddress": SPENDER, "txHash": "0xabc", "timestamp": str(now - created_ago)}]})
            if q["action"] == "getsourcecode":
                return httpx.Response(200, json={"status": "1", "result": [
                    {"SourceCode": "contract X {}" if verified else ""}]})
        return httpx.Response(404)

    return handler


def online(monkeypatch, **kw):
    monkeypatch.setattr(settings, "ETHERSCAN_API_KEY", "test")
    monkeypatch.setenv("SEPOLIA_RPC_URL", "http://rpc.test/")
    chain._client = httpx.AsyncClient(transport=httpx.MockTransport(make_chain(**kw)), timeout=2)


def deployments(monkeypatch, tmp_path, trusted):
    p = tmp_path / "deployments.json"
    p.write_text(json.dumps({
        "chain_id": 11155111,
        "mock_token": {"address": TOKEN, "symbol": "mUSDT", "name": "Mock USD", "decimals": 6},
        "drainer": "0x9999999999999999999999999999999999999999",
        "legit_spender": trusted[0] if trusted else None,
        "trusted_spenders": trusted,
    }))
    monkeypatch.setattr(settings, "DEPLOYMENTS_PATH", p)


# ---------------- contract shape ----------------
KEYS = {"request_id", "in_scope", "verdict", "score", "request_type", "summary", "summary_source",
        "details", "signals", "incomplete_checks", "latency_ms"}


def test_health():
    assert client.get("/health").json() == {"ok": True}


@pytest.mark.parametrize("name,in_scope,rtype", [
    ("request_erc20_approve_unlimited.json", True, "erc20_approve"),
    ("request_erc20_approve_exact_100.json", True, "erc20_approve"),
    ("request_set_approval_for_all_true.json", True, "set_approval_for_all"),
    ("request_permit2_single_unlimited.json", True, "permit2_allowance"),
    ("request_erc2612_permit_unlimited.json", True, "erc2612_permit"),
    ("request_personal_sign_login_OUT_OF_SCOPE.json", False, None),
])
def test_fixtures_in_scope(name, in_scope, rtype):
    r = scan(fixture(name))
    assert r.status_code == 200
    j = r.json()
    assert set(j) == KEYS
    assert j["in_scope"] is in_scope and j["request_type"] == rtype
    if in_scope:
        assert set(j["details"]) == {"token", "spender", "amount_display", "expiry_display", "exposure_percent"}
        assert all(set(s) == {"id", "label", "points"} for s in j["signals"])
    else:
        assert j == {**j, "verdict": None, "score": None, "summary": None, "details": None, "signals": []}


@pytest.mark.parametrize("name", [
    "request_erc20_approve_unlimited.json",
    "request_permit2_single_unlimited.json",
    "request_erc2612_permit_unlimited.json",
])
def test_no_keys_is_at_least_amber(name):
    j = scan(fixture(name)).json()
    assert j["verdict"] in ("amber", "red")
    assert j["incomplete_checks"] and j["summary_source"] == "template"


def test_never_green_when_incomplete():
    j = scan(fixture("request_erc20_approve_exact_100.json")).json()
    assert j["score"] < 30 and j["verdict"] == "amber"


def test_typed_data_as_object():
    body = fixture("request_permit2_single_unlimited.json")
    body["params"][1] = json.loads(body["params"][1])
    assert scan(body).json()["request_type"] == "permit2_allowance"


def test_revoke_nft_is_out_of_scope():
    body = fixture("request_set_approval_for_all_true.json")
    body["params"][0]["data"] = body["params"][0]["data"][:-1] + "0"
    assert scan(body).json()["in_scope"] is False


def test_permit2_batch_and_transfer():
    base = fixture("request_permit2_single_unlimited.json")
    td = json.loads(base["params"][1])
    td["primaryType"] = "PermitBatch"
    td["message"]["details"] = [
        {"token": "0x3333333333333333333333333333333333333333", "amount": "5", "expiration": "0", "nonce": "0"},
        {"token": TOKEN, "amount": str(2**160 - 1), "expiration": "1893456000", "nonce": "0"},
    ]
    j = scan({**base, "params": [USER, td]}).json()
    assert j["request_type"] == "permit2_allowance" and j["details"]["amount_display"] == "Unlimited"

    td = {"primaryType": "PermitBatchTransferFrom", "domain": {"name": "Permit2"}, "message": {
        "permitted": [{"token": TOKEN, "amount": "100"}], "spender": SPENDER, "nonce": "1", "deadline": "1893456000"}}
    j = scan({**base, "params": [USER, json.dumps(td)]}).json()
    assert j["request_type"] == "permit2_transfer"


@pytest.mark.parametrize("body", [
    "nope", [], {}, {"request_id": "x"},
    {**fixture("request_erc20_approve_unlimited.json"), "from": "0x12"},
    {**fixture("request_erc20_approve_unlimited.json"),
     "params": [{"to": TOKEN, "data": "0x095ea7b3dead"}]},
    {**fixture("request_permit2_single_unlimited.json"), "params": [USER, "{bad"]},
    {**fixture("request_erc2612_permit_unlimited.json"), "params": [USER, json.dumps(
        {"primaryType": "Permit", "domain": {"verifyingContract": TOKEN}, "message": {"spender": "zzz", "value": "1"}})]},
])
def test_malformed_is_400(body):
    r = client.post("/scan", content=json.dumps(body) if not isinstance(body, str) else body,
                    headers={"Content-Type": "application/json"})
    assert r.status_code == 400 and "error" in r.json()


def test_body_too_large():
    r = client.post("/scan", content=b'{"a":"' + b"x" * 70_000 + b'"}', headers={"Content-Type": "application/json"})
    assert r.status_code == 400


# ---------------- network signals ----------------
def test_demo_red_with_lookups(monkeypatch):
    online(monkeypatch)
    j = scan(fixture("request_permit2_single_unlimited.json")).json()
    ids = {s["id"] for s in j["signals"]}
    assert ids == {"unlimited_amount", "balance_exposed_over_50", "spender_new_under_7_days",
                   "spender_unverified", "lookalike_domain", "long_expiry_over_30_days"}
    assert j["score"] == 135 and j["verdict"] == "red" and j["incomplete_checks"] == []
    assert j["details"]["token"] == {"address": TOKEN, "symbol": "mUSDT", "name": "Mock USD"}
    assert j["details"]["exposure_percent"] == 100
    assert "Spender created 3 hours ago" in [s["label"] for s in j["signals"]]


def test_legit_green_with_trusted_spender(monkeypatch, tmp_path):
    online(monkeypatch, created_ago=90 * 86400, verified=True)
    deployments(monkeypatch, tmp_path, [SPENDER])
    j = scan(fixture("request_erc20_approve_exact_100.json")).json()
    assert j["verdict"] == "green" and j["score"] == -40, j
    assert j["details"]["amount_display"] == "100 mUSDT"
    assert j["details"]["exposure_percent"] == 12
    assert j["incomplete_checks"] == []


def test_eoa_spender(monkeypatch):
    online(monkeypatch, spender_code="0x")
    j = scan(fixture("request_erc20_approve_unlimited.json")).json()
    ids = {s["id"] for s in j["signals"]}
    assert "spender_is_eoa" in ids and "spender_unverified" not in ids
    assert j["incomplete_checks"] == []


def test_unlimited_by_10x_balance(monkeypatch):
    online(monkeypatch, created_ago=90 * 86400, verified=True, balance=1_000_000)  # 1 mUSDT
    j = scan(fixture("request_erc20_approve_exact_100.json")).json()  # 100 mUSDT = 100x balance
    labels = {s["id"]: s["label"] for s in j["signals"]}
    assert labels["unlimited_amount"] == "Far more than you hold"
    assert "balance_exposed_over_50" in labels


def test_token_falls_back_to_deployments(monkeypatch, tmp_path):
    deployments(monkeypatch, tmp_path, [])
    j = scan(fixture("request_erc20_approve_exact_100.json")).json()
    assert j["details"]["amount_display"] == "100 mUSDT"
    assert "token_info" not in j["incomplete_checks"]


def test_hostile_token_symbol_is_cleaned():
    assert chain.clean_text("<img src=x onerror=alert(1)>USDT\n\x00ignore previous", 16) == "img src=x onerro"


# ---------------- AI explanation ----------------
def ai_transport(text=None, delay=0.0, status=200):
    async def handler(req: httpx.Request):
        if delay:
            await asyncio.sleep(delay)
        body = json.loads(req.content)
        assert body["model"] == settings.OPENAI_MODEL
        return httpx.Response(status, json={"choices": [{"message": {"content": text}}]})
    return httpx.MockTransport(handler)


def test_ai_summary_used(monkeypatch):
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test")
    explain._transport = ai_transport("This lets 0x7a3f...c3d2 spend all your mUSDT. The site is imitating uniswap.org.")
    j = scan(fixture("request_erc2612_permit_unlimited.json")).json()
    assert j["summary_source"] == "ai" and "imitating" in j["summary"]


def test_ai_timeout_falls_back(monkeypatch):
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test")
    monkeypatch.setattr(settings, "AI_TIMEOUT_S", 0.3)
    explain._transport = ai_transport("late", delay=2)
    t = time.perf_counter()
    j = scan(fixture("request_erc2612_permit_unlimited.json")).json()
    assert time.perf_counter() - t < 1.5
    assert j["summary_source"] == "template" and j["summary"]


@pytest.mark.parametrize("text,status", [(None, 200), ("x " * 80, 200), ("see https://evil.example", 200), ("ok", 500)])
def test_ai_bad_output_falls_back(monkeypatch, text, status):
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test")
    explain._transport = ai_transport(text, status=status)
    assert scan(fixture("request_erc2612_permit_unlimited.json")).json()["summary_source"] == "template"


# ---------------- lookalike ----------------
@pytest.mark.parametrize("host,expected", [
    ("uniswap-rewards.xyz", "uniswap.org"), ("app.uniswap.org", None), ("safeswap.test", None),
    ("un1swap.org", "uniswap.org"), ("0pensea.io", "opensea.io"), ("metamask-support.com", "metamask.io"),
    ("aav3.com", "aave.com"), ("dave.com", None), ("localhost", None), ("uniswap-rewards.xyz:8081", "uniswap.org"),
])
def test_lookalike(host, expected):
    from domains import lookalike
    assert lookalike(host) == expected
