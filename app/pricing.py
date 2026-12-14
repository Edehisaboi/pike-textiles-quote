from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from .config import PikeConfig
from .models import CostLine, OrderRequest, Quote

SIXTY = Decimal(60)


def penny(amount: Decimal) -> Decimal:
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class Job:
    def __init__(self, order: OrderRequest, config: PikeConfig):
        self.order = order
        self.config = config
        self.books = order.books
        self.swatches_per_book = order.swatches_per_book
        self.total_swatches = self.swatches_per_book * self.books
        self.swatch_area_m2 = (Decimal(order.swatch_size_cm) / 100) ** 2
        self.materials = [(config.material(m.code), len(m.colours)) for m in order.materials]

    def handled_swatches(self) -> Decimal:
        # Swatches cut, weighted by each material's handling factor.
        return sum((colours * self.books * m.handling_factor for m, colours in self.materials), Decimal(0))


class CostComponent:
    label = ""

    def calculate(self, job: Job) -> Decimal:
        raise NotImplementedError


class MaterialsCost(CostComponent):
    label = "Materials"

    def calculate(self, job):
        return sum(
            (penny(colours * job.swatch_area_m2 * job.books * m.price_per_m2) for m, colours in job.materials),
            Decimal(0),
        )


class MachineTimeCost(CostComponent):
    label = "Machine time"

    def calculate(self, job):
        p = job.config.production
        minutes = (job.swatches_per_book * p.setup_minutes_per_distinct_swatch
                   + job.handled_swatches() * p.cutting_seconds_per_swatch / SIXTY)
        return penny(minutes * p.machine_rate_per_hour / SIXTY)


class LabourCost(CostComponent):
    label = "Labour"

    def calculate(self, job):
        p = job.config.production
        # A person does the same setup as the machine, then finishes each swatch and assembles each book.
        per_book = (p.assembly_minutes_per_book + p.quality_check_minutes_per_book
                    + p.sorting_minutes_per_extra_material * (len(job.materials) - 1))
        minutes = (job.swatches_per_book * p.setup_minutes_per_distinct_swatch
                   + job.handled_swatches() * p.finishing_seconds_per_swatch / SIXTY
                   + job.books * per_book)
        return penny(minutes * p.labour_rate_per_hour / SIXTY)


class CoverAndLabelsCost(CostComponent):
    label = "Cover and labels"

    def calculate(self, job):
        cover = job.config.cover(job.order.cover)
        cost = cover.setup + cover.per_book * job.books
        if job.order.custom_labels:
            labels = job.config.extras.labels
            cost += labels.setup + labels.per_swatch * job.total_swatches
        return penny(cost)


COST_COMPONENTS: list[CostComponent] = [MaterialsCost(), MachineTimeCost(), LabourCost(), CoverAndLabelsCost()]


def price_quote(order: OrderRequest, config: PikeConfig, today: date) -> Quote:
    job = Job(order, config)
    commercial = config.commercial

    # Pipeline: cost components -> base cost -> rush surcharge -> margin -> shipping.
    lines = [CostLine(label=c.label, amount=c.calculate(job)) for c in COST_COMPONENTS]
    base_cost = sum((line.amount for line in lines), Decimal(0))
    days = (order.date_required - today).days
    rush = penny(base_cost * commercial.rush_surcharge_percent / 100) if days < commercial.standard_lead_time_days else Decimal("0.00")
    total_cost = base_cost + rush
    # Margin is a share of the selling price, not a markup on cost.
    price = penny(total_cost / (1 - commercial.margin_percent / 100))
    shipping = penny(commercial.shipping[order.delivery])
    quote_total = price + shipping

    return Quote(
        books=job.books,
        swatches_per_book=job.swatches_per_book,
        total_swatches=job.total_swatches,
        lines=lines,
        base_cost=base_cost,
        rush_surcharge_percent=commercial.rush_surcharge_percent,
        rush_surcharge=rush,
        total_cost=total_cost,
        margin_percent=commercial.margin_percent,
        margin=price - total_cost,
        price=price,
        delivery=order.delivery,
        shipping=shipping,
        quote_total=quote_total,
        price_per_book=penny(quote_total / job.books),
        valid_until=today + timedelta(days=commercial.quote_valid_days),
    )
