from datetime import date

from .config import PikeConfig
from .models import OrderRequest


class Rule:
    def check(self, order: OrderRequest, config: PikeConfig, today: date) -> str | None:
        raise NotImplementedError


class MaterialsAndColoursChosen(Rule):
    def check(self, order, config, today):
        if not order.materials:
            return "Add at least one material."
        if any(not m.colours for m in order.materials):
            return "Choose at least one colour for each material."
        return None


class NoMaterialTwice(Rule):
    def check(self, order, config, today):
        codes = [m.code for m in order.materials]
        if len(codes) != len(set(codes)):
            return "Each material can only be added once."
        return None


class ColoursBelongToMaterial(Rule):
    def check(self, order, config, today):
        for choice in order.materials:
            material = config.material(choice.code)
            if material is None:
                return f"Unknown material: {choice.code}."
            wrong = [c for c in choice.colours if c not in material.colours]
            if wrong:
                return f"{', '.join(wrong)} is not a {material.name} colour."
        return None


class NoColourTwice(Rule):
    def check(self, order, config, today):
        for choice in order.materials:
            twice = sorted({c for c in choice.colours if choice.colours.count(c) > 1})
            if twice:
                material = config.material(choice.code)
                name = material.name if material else choice.code
                return f"{', '.join(twice)} is chosen more than once for {name}."
        return None


class SwatchesPerBookLimit(Rule):
    def check(self, order, config, today):
        limit = config.rules.max_swatches_per_book
        if order.swatches_per_book > limit:
            return f"{order.swatches_per_book} swatches per book. The maximum is {limit}."
        return None


class BooksInRange(Rule):
    def check(self, order, config, today):
        low, high = config.rules.min_books, config.rules.max_books
        if order.books is None:
            return "Enter the number of books."
        if order.books < low:
            return f"{order.books} books ordered. The minimum is {low}."
        if order.books > high:
            return f"{order.books} books ordered. The maximum is {high}."
        return None


class SwatchSizeAllowed(Rule):
    def check(self, order, config, today):
        if order.swatch_size_cm not in config.rules.swatch_sizes_cm:
            return "Choose a swatch size."
        return None


class LeadTime(Rule):
    def check(self, order, config, today):
        minimum = config.commercial.minimum_lead_time_days
        if order.date_required is None:
            return "Enter the date the books are required."
        days = (order.date_required - today).days
        if days < minimum:
            return f"Books are needed in {days} days. The minimum lead time is {minimum} days."
        return None


class CoverAndDeliveryChosen(Rule):
    def check(self, order, config, today):
        if config.cover(order.cover) is None or order.delivery not in config.commercial.shipping:
            return "Choose a cover and a delivery region."
        return None


RULES: list[Rule] = [
    MaterialsAndColoursChosen(),
    NoMaterialTwice(),
    ColoursBelongToMaterial(),
    NoColourTwice(),
    SwatchesPerBookLimit(),
    BooksInRange(),
    SwatchSizeAllowed(),
    LeadTime(),
    CoverAndDeliveryChosen(),
]


def check_order(order: OrderRequest, config: PikeConfig, today: date) -> list[str]:
    return [error for rule in RULES if (error := rule.check(order, config, today))]
