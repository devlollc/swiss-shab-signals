"""Stdlib client for the public Amtsblattportal (SHAB) publications API. No key, no login."""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import date
from typing import Any, Callable, Dict, Iterator, List, Optional

from .filters import legal_entity_name

BASE = "https://amtsblattportal.ch/api/v1/publications"
KINDS = {"new": "HR01", "changed": "HR02", "deleted": "HR03"}
CANTONS = frozenset(
    "AG AI AR BE BL BS FR GE GL GR JU LU NE NW OW SG SH SO SZ TG TI UR VD VS ZG ZH".split())
MAX_PAGES = 6
PAGE_SIZE = 50

Transport = Callable[[str], Dict[str, Any]]


class ShabError(Exception):
    """A request or an argument was refused."""


@dataclass(frozen=True)
class Signal:
    publication_number: str
    date: str
    kind: str
    canton: str
    company: str
    town: str
    url: str


def _default_transport(url: str) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "swiss-shab-signals/0.1 (+https://devlo.ch)"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise ShabError("SHAB API answered HTTP %d" % e.code) from None
    except (urllib.error.URLError, OSError, ValueError):
        raise ShabError("SHAB API unreachable or unreadable") from None


def _day(value: Optional[str], label: str) -> Optional[str]:
    if value is None or value == "":
        return None
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise ShabError("%s must be YYYY-MM-DD" % label) from None


class ShabClient:
    def __init__(self, transport: Optional[Transport] = None) -> None:
        self._get = transport or _default_transport

    def _query(self, kind: str, canton: Optional[str], start: Optional[str], end: Optional[str], page: int, size: int) -> str:
        if kind not in KINDS:
            raise ShabError("kind must be one of: " + ", ".join(sorted(KINDS)))
        p = [("publicationStates", "PUBLISHED"), ("subRubrics", KINDS[kind]),
             ("pageRequest.page", str(page)), ("pageRequest.size", str(size))]
        if canton:
            c = canton.upper()
            if c not in CANTONS:
                raise ShabError("unknown canton code")
            p.append(("cantons", c))
        if start:
            p.append(("publicationDate.start", start))
        if end:
            p.append(("publicationDate.end", end))
        return BASE + "?" + urllib.parse.urlencode(p)

    def signals(self, kind: str = "new", canton: Optional[str] = None, date_from: Optional[str] = None,
                date_to: Optional[str] = None, max_results: int = 20) -> List[Signal]:
        """Legal-entity publications only (sole proprietorships and partnerships are dropped)."""
        max_results = max(1, min(int(max_results), 100))
        start, end = _day(date_from, "date_from"), _day(date_to, "date_to")
        out: List[Signal] = []
        for page in range(MAX_PAGES):
            data = self._get(self._query(kind, canton, start, end, page, PAGE_SIZE))
            items = data.get("content") or []
            for it in items:
                meta = it.get("meta") or {}
                title = (meta.get("title") or {}).get("de") or ""
                hit = legal_entity_name(title)
                if not hit:
                    continue
                cantons = meta.get("cantons") or [""]
                out.append(Signal(
                    publication_number=str(meta.get("publicationNumber", "")),
                    date=str(meta.get("publicationDate", ""))[:10],
                    kind=kind, canton=str(cantons[0]), company=hit[0], town=hit[1],
                    url="https://www.shab.ch/#!/search/publications/detail/" + str(meta.get("id", "")),
                ))
                if len(out) >= max_results:
                    return out
            if len(items) < PAGE_SIZE:
                break
        return out

    def count(self, kind: str, canton: Optional[str], date_from: Optional[str], date_to: Optional[str]) -> int:
        data = self._get(self._query(kind, canton, _day(date_from, "date_from"), _day(date_to, "date_to"), 0, 1))
        return int(data.get("total") or 0)

    def summary(self, date_from: str, date_to: str, by_canton: bool = False) -> Dict[str, Any]:
        """Aggregate counts only, no names. Counts every commercial-register publication of the period,
        sole proprietorships included."""
        if not date_from or not date_to:
            raise ShabError("date_from and date_to are required")
        res: Dict[str, Any] = {"date_from": date_from, "date_to": date_to,
                               "totals": {k: self.count(k, None, date_from, date_to) for k in KINDS}}
        if by_canton:
            res["by_canton"] = {c: {k: self.count(k, c, date_from, date_to) for k in KINDS} for c in sorted(CANTONS)}
        return res
