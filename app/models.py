from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class MaterialChoice(BaseModel):
    code: str
    colours: list[str] = []


class OrderRequest(BaseModel):
    customer_name: str = ""
    notes: str = ""
    materials: list[MaterialChoice] = []
    # Optional so a half-filled form gets a rule message instead of a 422.
    books: int | None = None
    swatch_size_cm: int | None = None
    date_required: date | None = None
    cover: str | None = None
    custom_labels: bool = False
    delivery: str | None = None

    @property
    def swatches_per_book(self) -> int:
        return sum(len(m.colours) for m in self.materials)


class MaterialOption(BaseModel):
    code: str
    name: str
    colours: list[str]


class Options(BaseModel):
    materials: list[MaterialOption]
    swatch_sizes_cm: list[int]
    covers: list[str]
    labels: str
    delivery_regions: list[str]
    max_swatches_per_book: int
    standard_lead_time_days: int


class CostLine(BaseModel):
    label: str
    amount: Decimal


class Quote(BaseModel):
    books: int
    swatches_per_book: int
    total_swatches: int
    lines: list[CostLine]
    base_cost: Decimal
    rush_surcharge_percent: Decimal
    rush_surcharge: Decimal
    total_cost: Decimal
    margin_percent: Decimal
    margin: Decimal
    price: Decimal
    delivery: str
    shipping: Decimal
    quote_total: Decimal
    price_per_book: Decimal
    valid_until: date


class QuoteResponse(BaseModel):
    ok: bool
    errors: list[str] = []
    quote: Quote | None = None
