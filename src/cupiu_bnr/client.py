"""Fetch official BNR (National Bank of Romania) reference exchange rates.

Data source: the National Bank of Romania public XML feeds at bnr.ro.
Live rates and full history for humans: https://cupiu.ro
"""

from __future__ import annotations

import urllib.request
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Dict, Iterator, Optional
from xml.etree import ElementTree as ET

__all__ = ["Rate", "RateSet", "latest", "last_10_days", "year", "convert", "BnrError"]

_LATEST_URL = "https://www.bnr.ro/nbrfxrates.xml"
_TEN_DAYS_URL = "https://www.bnr.ro/nbrfxrates10days.xml"
_YEAR_URL = "https://www.bnr.ro/files/xml/years/nbrfxrates{year}.xml"
_NS = "{http://www.bnr.ro/xsd}"
_USER_AGENT = "cursbnr (+https://cupiu.ro)"
_TIMEOUT = 15


class BnrError(RuntimeError):
    """Raised when the BNR feed cannot be fetched or parsed."""


@dataclass(frozen=True)
class Rate:
    """One currency's reference rate for a given day.

    BNR quotes RON per ``multiplier`` units of the currency (e.g. HUF is quoted
    per 100 units). ``ron_per_unit`` normalises that to a single unit.
    """

    currency: str
    value: Decimal
    multiplier: int
    date: date

    @property
    def ron_per_unit(self) -> Decimal:
        return self.value / self.multiplier


@dataclass(frozen=True)
class RateSet:
    """All reference rates published for one day."""

    date: date
    rates: Dict[str, Rate]

    def __getitem__(self, currency: str) -> Rate:
        try:
            return self.rates[currency.upper()]
        except KeyError:
            raise BnrError(f"No BNR rate for {currency!r} on {self.date}") from None

    def __contains__(self, currency: str) -> bool:
        return currency.upper() in self.rates

    def __iter__(self) -> Iterator[Rate]:
        return iter(self.rates.values())

    def ron_per_unit(self, currency: str) -> Decimal:
        """RON per single unit of ``currency`` (RON itself is 1)."""
        if currency.upper() == "RON":
            return Decimal(1)
        return self[currency].ron_per_unit


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:
            return resp.read()
    except Exception as exc:  # noqa: BLE001 - surface a single clean error type
        raise BnrError(f"Could not fetch {url}: {exc}") from exc


def _parse_cube(cube: ET.Element) -> RateSet:
    day = date.fromisoformat(cube.attrib["date"])
    rates: Dict[str, Rate] = {}
    for node in cube.findall(f"{_NS}Rate"):
        cur = node.attrib["currency"]
        mult = int(node.attrib.get("multiplier", "1"))
        text = (node.text or "").strip()
        if not text:  # BNR omits the value on non-banking days
            continue
        rates[cur] = Rate(cur, Decimal(text), mult, day)
    return RateSet(day, rates)


def _parse(xml: bytes) -> Iterator[RateSet]:
    root = ET.fromstring(xml)
    for cube in root.iter(f"{_NS}Cube"):
        yield _parse_cube(cube)


def latest() -> RateSet:
    """Today's official reference rates (updated ~13:00 Bucharest on banking days)."""
    for rs in _parse(_get(_LATEST_URL)):
        return rs
    raise BnrError("BNR feed contained no rates")


def last_10_days() -> list[RateSet]:
    """The most recent ~10 banking days of rates, oldest first."""
    return list(_parse(_get(_TEN_DAYS_URL)))


def year(year_num: int) -> list[RateSet]:
    """Every banking day of a given year from the BNR archive (2005–present)."""
    return list(_parse(_get(_YEAR_URL.format(year=year_num))))


def convert(
    amount, src: str, dst: str, rates: Optional[RateSet] = None
) -> Decimal:
    """Convert ``amount`` from ``src`` to ``dst`` currency via the RON cross rate.

    Uses today's rates unless a ``RateSet`` is supplied (e.g. a historical day).
    """
    rs = rates or latest()
    amount = Decimal(str(amount))
    return amount * rs.ron_per_unit(src) / rs.ron_per_unit(dst)
