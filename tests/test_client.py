from datetime import date
from decimal import Decimal

import pytest

from cupiu_bnr import client
from cupiu_bnr.client import BnrError

SAMPLE = b"""<?xml version="1.0" encoding="utf-8"?>
<DataSet xmlns="http://www.bnr.ro/xsd">
  <Header><Publisher>National Bank of Romania</Publisher>
    <PublishingDate>2026-07-15</PublishingDate><MessageType>DR</MessageType></Header>
  <Body>
    <Subject>Reference rates</Subject><OrigCurrency>RON</OrigCurrency>
    <Cube date="2026-07-15">
      <Rate currency="EUR">5.2411</Rate>
      <Rate currency="USD">4.5000</Rate>
      <Rate currency="HUF" multiplier="100">1.4588</Rate>
    </Cube>
  </Body>
</DataSet>"""


@pytest.fixture()
def rateset():
    return next(client._parse(SAMPLE))


def test_parse_basic(rateset):
    assert rateset.date == date(2026, 7, 15)
    assert rateset["EUR"].value == Decimal("5.2411")
    assert "usd" in rateset  # case-insensitive membership


def test_multiplier_normalised(rateset):
    # 100 HUF = 1.4588 RON  ->  1 HUF = 0.014588 RON
    assert rateset["HUF"].ron_per_unit == Decimal("1.4588") / 100


def test_ron_is_identity(rateset):
    assert rateset.ron_per_unit("RON") == Decimal(1)


def test_convert_cross_rate(rateset):
    # 100 EUR -> USD  =  100 * 5.2411 / 4.5000
    out = client.convert(100, "EUR", "USD", rates=rateset)
    assert out == Decimal("100") * Decimal("5.2411") / Decimal("4.5000")


def test_missing_currency_raises(rateset):
    with pytest.raises(BnrError):
        rateset["XYZ"]


def test_skips_empty_rate():
    xml = SAMPLE.replace(b'<Rate currency="USD">4.5000</Rate>',
                         b'<Rate currency="USD"></Rate>')
    rs = next(client._parse(xml))
    assert "USD" not in rs
    assert "EUR" in rs
