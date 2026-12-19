"""Legal-entity filter for SHAB commercial-register titles.

A title looks like ``<Neueintragung|Mutation|Loeschung> <name>, <town>``. Sole proprietorships and
partnerships carry a natural person's name, so they are dropped. Only titles whose name part carries
the legal form of a juridical person (AG, SA, GmbH, Sarl, Sagl, Genossenschaft, Stiftung and their
French and Italian equivalents) are kept. The filter looks at the title only: publication bodies,
which list board members, are never fetched.
"""
from __future__ import annotations

import re
from typing import Optional, Tuple

_PREFIXES = (
    "Neueintragung", "Mutation", "Löschung", "Loeschung", "Nouvelle inscription", "Inscription",
    "Modification", "Radiation", "Nuova iscrizione", "Cambiamenti", "Cancellazione", "Annulation",
    "Change", "Deletion", "New entry",
)
_FORMS = r"(?:AG|SA|GmbH|Sàrl|Sarl|S\.à r\.l\.|Sagl|Genossenschaft|Société coopérative|Società cooperativa|Stiftung|Fondation|Fondazione)"
_FORM_RE = re.compile(r"(?<![\wÀ-ÿ])" + _FORMS + r"(?![\wÀ-ÿ])")
_TAIL_OK = re.compile(
    r"^(?:\s+(?:en liquidation|in Liquidation|in liquidazione|in Konkurs|en faillite|in fallimento|"
    r"in Nachlassliquidation|en liquidation concordataire))?\s*$", re.I)
_LEADING = re.compile(r"^(?:Stiftung|Fondation|Fondazione|Genossenschaft|Société coopérative|Società cooperativa)(?![\wÀ-ÿ])")
_DENY = re.compile(
    r"(?<![\wÀ-ÿ])(?:Inh\.|Inhaber(?:in)?|Einzelunternehmen|Einzelfirma|Kollektivgesellschaft|Kommanditgesellschaft|"
    r"KollG|KmG|raison individuelle|ditta individuale|SNC|SCS|Vertretung|Zweigniederlassung von)(?![\wÀ-ÿ])", re.I)


def split_title(title: str) -> Optional[Tuple[str, str]]:
    """Return (name, town) from a SHAB title, or None if it does not parse."""
    t = (title or "").strip()
    for p in _PREFIXES:
        if t.startswith(p + " "):
            t = t[len(p) + 1:].strip()
            break
    if ", " not in t:
        return None
    name, town = t.rsplit(", ", 1)
    name, town = name.strip(), town.strip()
    return (name, town) if name and town else None


def legal_entity_name(title: str) -> Optional[Tuple[str, str]]:
    """(name, town) if the title names a juridical person, else None (sole proprietor, partnership, unknown)."""
    parsed = split_title(title)
    if not parsed:
        return None
    name, town = parsed
    if _DENY.search(name):
        return None
    if _LEADING.match(name):
        return name, town
    last = None
    for m in _FORM_RE.finditer(name):
        last = m
    if last is None:
        return None
    if not _TAIL_OK.match(name[last.end():]):
        return None
    return name, town
