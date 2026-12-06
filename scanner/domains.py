"""Lookalike domain check."""
from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit

from settings import PROTECTED_DOMAINS

# Small list of two-part public suffixes so example.co.uk splits correctly.
_TWO_PART_SUFFIXES = {"co.uk", "com.au", "com.my", "com.sg", "co.jp", "com.br", "co.in", "co.kr"}


def normalise_host(origin: str) -> str:
    o = (origin or "").strip().lower()
    if "://" in o:
        o = urlsplit(o).hostname or ""
    else:
        o = o.split("/")[0]
        if o.startswith("["):  # [ipv6]:port
            o = o[1 : o.find("]")] if "]" in o else o
        elif o.count(":") == 1:
            o = o.split(":")[0]
    o = o.strip(".")
    if o.startswith("www."):
        o = o[4:]
    try:
        o = o.encode("idna").decode("ascii")
    except UnicodeError:
        pass
    return o


def registrable(host: str) -> str:
    labels = host.split(".")
    if len(labels) >= 3 and ".".join(labels[-2:]) in _TWO_PART_SUFFIXES:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def _sld(reg: str) -> str:
    return reg.split(".")[0]


def edit_distance(a: str, b: str) -> int:
    if abs(len(a) - len(b)) > 2:
        return 3
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _is_ip_or_local(host: str) -> bool:
    if not host or "." not in host or host.endswith(".localhost") or host == "localhost":
        return True
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def lookalike(origin: str) -> str | None:
    """Return the protected domain being imitated, or None."""
    host = normalise_host(origin)
    if _is_ip_or_local(host):
        return None
    # The real site, or a subdomain of it, is never a lookalike.
    for p in PROTECTED_DOMAINS:
        if host == p or host.endswith("." + p) or registrable(host) == registrable(p):
            return None

    reg = registrable(host)
    sld = _sld(reg)
    # Compare every label plus the dash-free host so "uniswap-rewards" and "claim.uniswap.io.xyz" both hit.
    flat = host.replace("-", "").replace(".", "")
    for p in PROTECTED_DOMAINS:
        brand = _sld(registrable(p))
        if len(brand) >= 4 and brand in flat:
            return registrable(p)
    for p in PROTECTED_DOMAINS:
        brand = _sld(registrable(p))
        nb = _glyphs(brand)
        for cand in {sld, sld.replace("-", "")}:
            if cand == brand:
                continue
            nc = _glyphs(cand)
            dist = edit_distance(nc, nb)
            if len(brand) >= 6 and dist <= 2:
                return registrable(p)
            # Short brands: one edit, same first letter, so "aav3" hits but "dave" and "save" don't.
            if len(brand) < 6 and dist <= 1 and nc[:1] == nb[:1]:
                return registrable(p)
    return None


_GLYPHS = str.maketrans({"0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b", "i": "l"})


def _glyphs(s: str) -> str:
    """Fold characters that look alike, so un1swap and uniswap compare as equal."""
    return s.replace("rn", "m").replace("vv", "w").translate(_GLYPHS)
