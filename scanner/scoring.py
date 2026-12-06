"""Signals, points and verdict bands. CONTRACT sections 5 and 6. Rules decide the verdict; the AI never does."""
from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import datetime, timezone

import settings
from chain import Lookups
from decode import Decoded, TokenAmount, is_unlimited_value
from domains import lookalike

POINTS = {
    "unlimited_amount": 20,
    "approve_all_nfts": 25,
    "balance_exposed_over_50": 40,
    "spender_new_under_7_days": 20,
    "spender_unverified": 15,
    "lookalike_domain": 30,
    "spender_is_eoa": 25,
    "long_expiry_over_30_days": 10,
    "trusted_spender": -40,
}

DAY = 86400


def band(score: int) -> str:
    if score < 30:
        return "green"
    if score < 60:
        return "amber"
    return "red"


def verdict(score: int, incomplete: list[str]) -> str:
    v = band(score)
    # Missing data must never produce green.
    if incomplete and v == "green":
        return "amber"
    return v


def riskiest(items: list[TokenAmount]) -> TokenAmount:
    """For batches, show the token with the biggest offline risk. Unlimited first, then largest amount."""
    return max(items, key=lambda t: (is_unlimited_value(t.amount), t.amount or 0))


def age_words(seconds: float) -> str:
    s = max(0, int(seconds))
    if s < 3600:
        m = max(1, s // 60)
        return f"{m} minute{'s' if m != 1 else ''} ago"
    if s < DAY:
        h = s // 3600
        return f"{h} hour{'s' if h != 1 else ''} ago"
    d = s // DAY
    return f"{d} day{'s' if d != 1 else ''} ago"


def date_str(ts: int | None) -> str | None:
    if not ts:
        return None
    try:
        dt = datetime.fromtimestamp(ts, tz=timezone.utc)
    except (OverflowError, OSError, ValueError):
        return "Never"
    if dt.year >= 9999:
        return "Never"
    return dt.strftime("%Y-%m-%d")


def fmt_amount(amount: int, decimals: int | None, symbol: str | None) -> str:
    sym = symbol or "tokens"
    if decimals is None:
        return f"{amount:,} base units of {sym}"
    whole, frac = divmod(amount, 10**decimals)
    if frac:
        frac_s = str(frac).rjust(decimals, "0").rstrip("0")[:6]
        num = f"{whole:,}.{frac_s}" if frac_s else f"{whole:,}"
    else:
        num = f"{whole:,}"
    return f"{num} {sym}"


@dataclass
class Assessment:
    signals: list[dict]
    score: int
    verdict: str
    details: dict
    facts: dict  # extra values the explanation can use


def assess(dec: Decoded, origin: str, chain_id: int, lk: Lookups, now: float | None = None) -> Assessment:
    now = now or time.time()
    item = riskiest(dec.items)
    tok = lk.token or {}
    symbol = tok.get("symbol")
    decimals = tok.get("decimals")
    signals: list[dict] = []

    def add(sid: str, label: str):
        signals.append({"id": sid, "label": label, "points": POINTS[sid]})

    # amount and exposure
    max_value = any(is_unlimited_value(t.amount) for t in dec.items)
    over_10x = (
        not dec.is_nft
        and lk.balance is not None
        and lk.balance > 0
        and item.amount is not None
        and item.amount > 10 * lk.balance
    )
    exposure = None
    if dec.is_nft:
        exposure = 100
    elif lk.balance is not None and item.amount is not None:
        exposure = 0 if lk.balance == 0 else min(100, round(item.amount * 100 / lk.balance))

    if dec.is_nft:
        add("approve_all_nfts", "Covers every NFT in this collection")
    if max_value or over_10x:
        add("unlimited_amount", "Unlimited amount" if max_value else "Far more than you hold")
    if exposure is not None and not dec.is_nft and lk.balance and item.amount and item.amount * 2 > lk.balance:
        add("balance_exposed_over_50", f"{exposure}% of your {symbol or 'tokens'} exposed")

    # spender
    if lk.is_contract is False:
        add("spender_is_eoa", "Spender is a plain wallet, not a contract")
    if lk.created_at is not None and now - lk.created_at < 7 * DAY:
        add("spender_new_under_7_days", f"Spender created {age_words(now - lk.created_at)}")
    if lk.verified is False:
        add("spender_unverified", "Spender code not verified")

    # site
    imitated = lookalike(origin)
    if imitated:
        add("lookalike_domain", f"Site imitates {imitated}")

    # expiry
    if dec.expiry and dec.expiry - now > 30 * DAY:
        add("long_expiry_over_30_days", f"Lasts until {date_str(dec.expiry)}")

    if dec.spender in settings.trusted_spenders(chain_id):
        add("trusted_spender", "Known trusted contract")

    score = sum(s["points"] for s in signals)

    if dec.is_nft:
        amount_display = "All NFTs in this collection"
    elif is_unlimited_value(item.amount):
        amount_display = "Unlimited"
    else:
        amount_display = fmt_amount(item.amount or 0, decimals, symbol)

    details = {
        "token": {"address": item.token, "symbol": symbol, "name": tok.get("name")} if lk.token else None,
        "spender": dec.spender,
        "amount_display": amount_display,
        "expiry_display": date_str(dec.expiry),
        "exposure_percent": exposure,
    }
    facts = {
        "imitated_domain": imitated,
        "spender_age": age_words(now - lk.created_at) if lk.created_at else None,
        "balance_display": fmt_amount(lk.balance, decimals, symbol) if lk.balance is not None and not dec.is_nft else None,
        "token_count": len(dec.items),
    }
    return Assessment(signals, score, verdict(score, lk.incomplete), details, facts)
