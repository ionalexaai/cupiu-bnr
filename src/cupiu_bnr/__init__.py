"""cupiu-bnr — official BNR (National Bank of Romania) exchange rates in Python.

    >>> import cupiu_bnr
    >>> cupiu_bnr.latest()["EUR"].ron_per_unit
    Decimal('5.2411')
    >>> cupiu_bnr.convert(100, "EUR", "USD")

Live rates, charts and full 2005-present history for humans: https://cupiu.ro
"""

from .client import (
    BnrError,
    Rate,
    RateSet,
    convert,
    last_10_days,
    latest,
    year,
)

__version__ = "0.1.1"
__all__ = [
    "BnrError",
    "Rate",
    "RateSet",
    "convert",
    "last_10_days",
    "latest",
    "year",
    "__version__",
]
