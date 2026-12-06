"""Turn a wallet request into a normalised Decoded object, or say it's out of scope.

Raises BadRequest for input that claims to be in scope but can't be parsed.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

ADDR_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")
HEX_RE = re.compile(r"^0x[0-9a-fA-F]*$")

SEL_APPROVE = "095ea7b3"
SEL_INCREASE = "39509351"
SEL_SET_ALL = "a22cb465"

UINT256_MAX = 2**256 - 1
UINT160_MAX = 2**160 - 1
# Anything this big is treated as "unlimited". Covers max uint256, max uint160 (Permit2)
# and the near-max values some dApps send.
UNLIMITED_THRESHOLD = 2**159


class BadRequest(ValueError):
    pass


@dataclass
class TokenAmount:
    token: str  # contract address, lowercase
    amount: int | None  # None for setApprovalForAll


@dataclass
class Decoded:
    request_type: str
    spender: str
    items: list[TokenAmount]
    expiry: int | None = None  # unix seconds, permits only
    is_nft: bool = False
    extra: dict = field(default_factory=dict)


def _addr(v, what: str) -> str:
    if not isinstance(v, str) or not ADDR_RE.match(v):
        raise BadRequest(f"{what} is not a valid address")
    return v.lower()


def _uint(v, what: str) -> int:
    try:
        if isinstance(v, bool):
            raise ValueError
        if isinstance(v, int):
            n = v
        elif isinstance(v, str):
            s = v.strip()
            n = int(s, 16) if s.lower().startswith("0x") else int(s, 10)
        else:
            raise ValueError
    except (ValueError, TypeError):
        raise BadRequest(f"{what} is not a number")
    if n < 0 or n > UINT256_MAX:
        raise BadRequest(f"{what} is out of range")
    return n


def _word(data: bytes, i: int) -> bytes:
    w = data[i * 32 : (i + 1) * 32]
    if len(w) != 32:
        raise BadRequest("calldata too short")
    return w


def _word_addr(w: bytes) -> str:
    if any(w[:12]):
        raise BadRequest("calldata address word has dirty high bytes")
    return "0x" + w[12:].hex()


def decode_transaction(params: list) -> Decoded | None:
    if not params or not isinstance(params[0], dict):
        raise BadRequest("params[0] must be a transaction object")
    tx = params[0]
    data = tx.get("data", tx.get("input"))
    if not isinstance(data, str) or not HEX_RE.match(data) or len(data) % 2:
        return None  # no calldata, or not hex: not an approval
    body = data[2:].lower()
    sel = body[:8]
    if sel not in (SEL_APPROVE, SEL_INCREASE, SEL_SET_ALL):
        return None
    token = _addr(tx.get("to"), "transaction 'to'")
    args = bytes.fromhex(body[8:])
    who = _word_addr(_word(args, 0))
    val = int.from_bytes(_word(args, 1), "big")

    if sel == SEL_SET_ALL:
        if val > 1:
            raise BadRequest("setApprovalForAll flag is not a bool")
        if val == 0:
            return None  # revoking permission is safe, out of scope
        return Decoded("set_approval_for_all", who, [TokenAmount(token, None)], is_nft=True)
    rtype = "erc20_approve" if sel == SEL_APPROVE else "erc20_increase_allowance"
    return Decoded(rtype, who, [TokenAmount(token, val)])


def _typed_data(params: list) -> dict:
    if len(params) < 2:
        raise BadRequest("typed data request needs two params")
    td = params[1]
    if isinstance(td, str):
        if len(td) > 32_000:
            raise BadRequest("typed data too large")
        try:
            td = json.loads(td)
        except json.JSONDecodeError:
            raise BadRequest("params[1] is not valid JSON")
    if not isinstance(td, dict):
        raise BadRequest("params[1] must be an object or JSON string")
    return td


def _obj(v, what: str) -> dict:
    if not isinstance(v, dict):
        raise BadRequest(f"{what} must be an object")
    return v


def decode_typed(params: list) -> Decoded | None:
    td = _typed_data(params)
    ptype = td.get("primaryType")
    if ptype not in (
        "Permit",
        "PermitSingle",
        "PermitBatch",
        "PermitTransferFrom",
        "PermitBatchTransferFrom",
    ):
        return None
    domain = _obj(td.get("domain", {}), "domain")
    msg = _obj(td.get("message"), "message")

    if ptype == "Permit":
        token = _addr(domain.get("verifyingContract"), "domain.verifyingContract")
        spender = _addr(msg.get("spender"), "message.spender")
        if "value" in msg:  # ERC-2612
            amount = _uint(msg.get("value"), "message.value")
            expiry = _uint(msg.get("deadline", 0), "message.deadline")
        elif "allowed" in msg:  # DAI-style permit: allowed=true means unlimited
            if msg.get("allowed") in (False, "false", 0, "0"):
                return None
            amount = UINT256_MAX
            expiry = _uint(msg.get("expiry", 0), "message.expiry")
        else:
            raise BadRequest("Permit message has no value")
        return Decoded("erc2612_permit", spender, [TokenAmount(token, amount)], expiry=expiry or None)

    spender = _addr(msg.get("spender"), "message.spender")

    if ptype in ("PermitSingle", "PermitBatch"):
        details = msg.get("details")
        details = details if isinstance(details, list) else [_obj(details, "message.details")]
        if not details or len(details) > 50:
            raise BadRequest("message.details is empty or too long")
        items, expiries = [], []
        for i, d in enumerate(details):
            d = _obj(d, f"details[{i}]")
            items.append(TokenAmount(_addr(d.get("token"), "details.token"), _uint(d.get("amount"), "details.amount")))
            expiries.append(_uint(d.get("expiration", 0), "details.expiration"))
        return Decoded("permit2_allowance", spender, items, expiry=max(expiries) or None)

    # PermitTransferFrom, PermitBatchTransferFrom
    permitted = msg.get("permitted")
    permitted = permitted if isinstance(permitted, list) else [_obj(permitted, "message.permitted")]
    if not permitted or len(permitted) > 50:
        raise BadRequest("message.permitted is empty or too long")
    items = []
    for i, p in enumerate(permitted):
        p = _obj(p, f"permitted[{i}]")
        items.append(TokenAmount(_addr(p.get("token"), "permitted.token"), _uint(p.get("amount"), "permitted.amount")))
    expiry = _uint(msg.get("deadline", 0), "message.deadline")
    return Decoded("permit2_transfer", spender, items, expiry=expiry or None)


def decode(method: str, params: list) -> Decoded | None:
    """Return Decoded for in-scope requests, None for anything else."""
    if method == "eth_sendTransaction":
        return decode_transaction(params)
    if method in ("eth_signTypedData_v4", "eth_signTypedData_v3"):
        return decode_typed(params)
    return None


def is_unlimited_value(amount: int | None) -> bool:
    return amount is not None and amount >= UNLIMITED_THRESHOLD
