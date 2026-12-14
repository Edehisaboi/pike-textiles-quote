from datetime import timedelta
from decimal import Decimal as D

import pytest
from conftest import TODAY

from app import rules
from app.models import MaterialChoice
from app.pricing import price_quote


def test_at_least_one_material(config, order):
    order.materials = []
    assert rules.MaterialsAndColoursChosen().check(order, config, TODAY) == "Add at least one material."


def test_each_material_needs_a_colour(config, order):
    order.materials[1].colours = []
    assert rules.MaterialsAndColoursChosen().check(order, config, TODAY) == (
        "Choose at least one colour for each material.")


def test_same_material_twice(config, order):
    order.materials.append(MaterialChoice(code="WOL", colours=["Ivory"]))
    assert rules.NoMaterialTwice().check(order, config, TODAY) == "Each material can only be added once."


def test_colour_must_belong_to_its_material(config, order):
    order.materials[1].colours = ["White", "Teal"]
    assert rules.ColoursBelongToMaterial().check(order, config, TODAY) == "Teal is not a Cotton colour."


def test_unknown_material(config, order):
    order.materials.append(MaterialChoice(code="SILK", colours=["Red"]))
    assert rules.ColoursBelongToMaterial().check(order, config, TODAY) == "Unknown material: SILK."


def test_same_colour_twice(config, order):
    order.materials[1].colours = ["White", "White"]
    assert rules.NoColourTwice().check(order, config, TODAY) == "White is chosen more than once for Cotton."


@pytest.mark.parametrize("count, ok", [(40, True), (41, False)])
def test_swatches_per_book(config, order, count, ok):
    order.materials = []
    for material in config.materials:
        take = min(count, len(material.colours))
        if take:
            order.materials.append(MaterialChoice(code=material.code, colours=material.colours[:take]))
        count -= take
    assert (rules.SwatchesPerBookLimit().check(order, config, TODAY) is None) == ok


@pytest.mark.parametrize("books, ok", [(10, True), (9, False), (2000, True), (2001, False)])
def test_books_in_range(config, order, books, ok):
    order.books = books
    assert (rules.BooksInRange().check(order, config, TODAY) is None) == ok


@pytest.mark.parametrize("size, ok", [(20, True), (25, False)])
def test_swatch_size(config, order, size, ok):
    order.swatch_size_cm = size
    assert (rules.SwatchSizeAllowed().check(order, config, TODAY) is None) == ok


@pytest.mark.parametrize("days, ok", [(10, True), (9, False)])
def test_minimum_lead_time(config, order, days, ok):
    order.date_required = TODAY + timedelta(days=days)
    assert (rules.LeadTime().check(order, config, TODAY) is None) == ok


@pytest.mark.parametrize("cover, delivery, ok", [
    ("Standard cover and binding", "UK", True),
    ("Gold leaf cover", "UK", False),
    ("Standard cover and binding", "Moon", False),
])
def test_cover_and_delivery(config, order, cover, delivery, ok):
    order.cover, order.delivery = cover, delivery
    assert (rules.CoverAndDeliveryChosen().check(order, config, TODAY) is None) == ok


@pytest.mark.parametrize("days, surcharge", [(28, D("0.00")), (27, D("234.66"))])
def test_rush_surcharge(config, order, days, surcharge):
    order.date_required = TODAY + timedelta(days=days)
    assert price_quote(order, config, TODAY).rush_surcharge == surcharge
