from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api import get_today
from main import create_app
from app.config import YamlConfigRepository
from app.models import OrderRequest

CONFIG_DIR = Path(__file__).parent.parent / "config"
TODAY = date(2026, 12, 14)

WOOL_ALL = ["Ivory", "Sand", "Stone", "Slate", "Navy", "Teal", "Sage", "Olive", "Rust", "Wine", "Plum", "Black"]
COTTON_5 = ["White", "Cream", "Grey", "Blue", "Green"]

EXAMPLE_1 = {
    "customer_name": "Oakbridge Furniture",
    "materials": [{"code": "WOL", "colours": WOOL_ALL}, {"code": "COT", "colours": COTTON_5}],
    "books": 80,
    "swatch_size_cm": 20,
    "date_required": "2027-01-25",
    "cover": "Standard cover and binding",
    "custom_labels": False,
    "delivery": "UK",
}
EXAMPLE_2 = {**EXAMPLE_1, "date_required": "2027-01-04", "cover": "Printed cover and binding"}


@pytest.fixture
def config():
    return YamlConfigRepository(CONFIG_DIR).get()


@pytest.fixture
def order():
    return OrderRequest.model_validate(EXAMPLE_1)


def make_client(config_dir: Path) -> TestClient:
    app = create_app(YamlConfigRepository(config_dir))
    app.dependency_overrides[get_today] = lambda: TODAY
    return TestClient(app)


@pytest.fixture
def client():
    return make_client(CONFIG_DIR)
