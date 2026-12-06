"""Sign Shield scanner. Run: uvicorn main:app --port 8000"""
from __future__ import annotations

import json
import logging
import re
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import settings
from chain import run_lookups
from decode import ADDR_RE, BadRequest, decode
from explain import explain
from scoring import assess, riskiest

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("scanner")

app = FastAPI(title="Sign Shield scanner", docs_url=None, redoc_url=None, openapi_url=None)
# Open CORS is for local development only. Lock this to the extension's origin before shipping.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

HOST_RE = re.compile(r"^[A-Za-z0-9.\-:\[\]/]{1,300}$")


def err(msg: str, code: int = 400) -> JSONResponse:
    return JSONResponse({"error": msg}, status_code=code)


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    log.exception("unhandled error")
    return err("internal error", 500)


@app.get("/health")
async def health():
    return {"ok": True}


def validate(body) -> dict:
    if not isinstance(body, dict):
        raise BadRequest("body must be a JSON object")
    rid = body.get("request_id")
    if not isinstance(rid, str) or not 0 < len(rid) <= 128:
        raise BadRequest("request_id must be a string of 1 to 128 chars")
    origin = body.get("origin")
    if not isinstance(origin, str) or not HOST_RE.match(origin):
        raise BadRequest("origin must be a hostname")
    chain_id = body.get("chain_id")
    if isinstance(chain_id, str):
        try:
            chain_id = int(chain_id, 16) if chain_id.lower().startswith("0x") else int(chain_id)
        except ValueError:
            raise BadRequest("chain_id must be a number")
    if not isinstance(chain_id, int) or isinstance(chain_id, bool) or not 0 < chain_id < 2**53:
        raise BadRequest("chain_id must be a positive integer")
    frm = body.get("from")
    if not isinstance(frm, str) or not ADDR_RE.match(frm):
        raise BadRequest("from must be an address")
    method = body.get("method")
    if not isinstance(method, str) or len(method) > 64:
        raise BadRequest("method must be a string")
    params = body.get("params")
    if not isinstance(params, list) or len(params) > 10:
        raise BadRequest("params must be an array")
    return {"request_id": rid, "origin": origin, "chain_id": chain_id, "from": frm.lower(), "method": method, "params": params}


def out_of_scope(rid: str, t0: float) -> dict:
    return {
        "request_id": rid,
        "in_scope": False,
        "verdict": None,
        "score": None,
        "request_type": None,
        "summary": None,
        "summary_source": None,
        "details": None,
        "signals": [],
        "incomplete_checks": [],
        "latency_ms": int((time.perf_counter() - t0) * 1000),
    }


@app.post("/scan")
async def scan(request: Request):
    t0 = time.perf_counter()
    raw = await request.body()
    if len(raw) > settings.MAX_BODY_BYTES:
        return err("body too large")
    try:
        body = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return err("body is not valid JSON")
    try:
        req = validate(body)
        dec = decode(req["method"], req["params"])
    except BadRequest as e:
        return err(str(e))

    if dec is None:
        log.info("%s out of scope (%s)", req["request_id"], req["method"])
        return out_of_scope(req["request_id"], t0)

    item = riskiest(dec.items)
    lk = await run_lookups(req["chain_id"], dec.spender, item.token, req["from"], dec.is_nft)
    a = assess(dec, req["origin"], req["chain_id"], lk)
    summary, source = await explain(dec.request_type, a, lk.incomplete, a.signals, req["origin"])

    resp = {
        "request_id": req["request_id"],
        "in_scope": True,
        "verdict": a.verdict,
        "score": a.score,
        "request_type": dec.request_type,
        "summary": summary,
        "summary_source": source,
        "details": a.details,
        "signals": a.signals,
        "incomplete_checks": lk.incomplete,
        "latency_ms": int((time.perf_counter() - t0) * 1000),
    }
    log.info(
        "%s %s %s score=%s incomplete=%s src=%s %sms",
        req["request_id"], dec.request_type, a.verdict, a.score, lk.incomplete, source, resp["latency_ms"],
    )
    return resp
