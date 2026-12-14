from decimal import Decimal as D

from conftest import EXAMPLE_1, EXAMPLE_2, TODAY

from app.models import OrderRequest
from app.pricing import price_quote


def test_example_1(config):
    q = price_quote(OrderRequest.model_validate(EXAMPLE_1), config, TODAY)

    assert (q.swatches_per_book, q.books, q.total_swatches) == (17, 80, 1360)
    assert {line.label: line.amount for line in q.lines} == {
        "Materials": D("718.40"),
        "Machine time": D("255.00"),
        "Labour": D("447.00"),
        "Cover and labels": D("144.00"),
    }
    assert q.base_cost == D("1564.40")
    assert q.rush_surcharge == D("0.00")
    assert q.price == D("2406.77")
    assert q.quote_total == D("2421.77")
    assert q.price_per_book == D("30.27")
    assert q.valid_until.isoformat() == "2027-01-13"


def test_example_2_rush_with_printed_cover(config):
    q = price_quote(OrderRequest.model_validate(EXAMPLE_2), config, TODAY)

    assert q.lines[3].amount == D("300.00")
    assert q.base_cost == D("1720.40")
    assert q.rush_surcharge == D("258.06")
    assert q.total_cost == D("1978.46")
    assert q.price == D("3043.78")
    assert q.quote_total == D("3058.78")
