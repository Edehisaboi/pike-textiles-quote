from datetime import timedelta
from decimal import Decimal as D

import pytest
from conftest import TODAY

from app import rules
from app.models import MaterialChoice
from app.pricing import price_quote


@pytest.mark.parametrize("count, ok", [(40, True), (41, False)])
def test_swatches_per_book(config, order, count, ok):
    order.materials = []
    for material in config.materials:
        take = min(count, len(material.colours))
        if take:
            order.materials.append(MaterialChoice(code=material.code, colours=material.colours[:take]))
        count -= take
    assert (rules.SwatchesPerBookLimit().check(order, config, TODAY) is None) == ok


@pytest.mark.parametrize("books, ok", [(10, True), (9, False)])
def test_minimum_books(config, order, books, ok):
    order.books = books
    assert (rules.BooksInRange().check(order, config, TODAY) is None) == ok


@pytest.mark.parametrize("days, ok", [(10, True), (9, False)])
def test_minimum_lead_time(config, order, days, ok):
    order.date_required = TODAY + timedelta(days=days)
    assert (rules.LeadTime().check(order, config, TODAY) is None) == ok


@pytest.mark.parametrize("days, surcharge", [(28, D("0.00")), (27, D("234.66"))])
def test_rush_surcharge(config, order, days, surcharge):
    order.date_required = TODAY + timedelta(days=days)
    assert price_quote(order, config, TODAY).rush_surcharge == surcharge
