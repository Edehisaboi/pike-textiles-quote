from datetime import date
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from .config import PikeConfig
from .models import MaterialOption, Options, OrderRequest, QuoteResponse
from .pricing import price_quote
from .rules import check_order

STATIC_DIR = Path(__file__).parent / "static"
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")
router = APIRouter()


def get_config(request: Request) -> PikeConfig:
    return request.app.state.repository.get()


def get_today() -> date:
    return date.today()


@router.get("/", response_class=HTMLResponse)
def quote_screen(request: Request):
    reference = uuid4().hex[:8]
    return templates.TemplateResponse(request, "index.html", {"reference": reference})


@router.get("/api/options", response_model=Options)
def options(config: PikeConfig = Depends(get_config)):
    return Options(
        materials=[MaterialOption(code=m.code, name=m.name, colours=m.colours) for m in config.materials],
        swatch_sizes_cm=config.rules.swatch_sizes_cm,
        covers=[c.name for c in config.extras.covers],
        labels=config.extras.labels.name,
        delivery_regions=list(config.commercial.shipping),
        max_swatches_per_book=config.rules.max_swatches_per_book,
        standard_lead_time_days=config.commercial.standard_lead_time_days,
    )


@router.post("/api/quote", response_model=QuoteResponse)
def quote(order: OrderRequest, config: PikeConfig = Depends(get_config), today: date = Depends(get_today)):
    errors = check_order(order, config, today)
    if errors:
        return QuoteResponse(ok=False, errors=errors)
    return QuoteResponse(ok=True, quote=price_quote(order, config, today))
