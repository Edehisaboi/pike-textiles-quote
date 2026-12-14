import shutil
import tempfile
from pathlib import Path

import pytest
import yaml
from conftest import CONFIG_DIR, EXAMPLE_1, make_client

from app.config import ConfigError, YamlConfigRepository


@pytest.fixture
def config_dir():
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(CONFIG_DIR, Path(tmp) / "config")
        yield Path(tmp) / "config"


def edit_yaml(path, change):
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")


def set_wool_price(config_dir, price):
    edit_yaml(config_dir / "materials.yaml",
              lambda d: next(m for m in d["materials"] if m["code"] == "WOL").update(price_per_m2=price))


def test_options(client):
    body = client.get("/api/options").json()
    assert [m["name"] for m in body["materials"]] == ["Velvet", "Linen blend", "Wool", "Cotton", "Faux leather"]
    assert body["swatch_sizes_cm"] == [10, 15, 20]
    assert body["max_swatches_per_book"] == 40


def test_valid_quote(client):
    body = client.post("/api/quote", json=EXAMPLE_1).json()
    assert body["ok"] is True
    assert body["quote"]["quote_total"] == "2421.77"


def test_rejected_quote(client):
    order = {**EXAMPLE_1, "books": 9, "date_required": "2026-12-21"}
    assert client.post("/api/quote", json=order).json() == {
        "ok": False,
        "errors": ["9 books ordered. The minimum is 10.",
                   "Books are needed in 7 days. The minimum lead time is 10 days."],
        "quote": None,
    }


def test_malformed_request(client):
    assert client.post("/api/quote", json={**EXAMPLE_1, "books": "eighty"}).status_code == 422


def test_changing_wool_price_changes_the_quote(config_dir):
    client = make_client(config_dir)
    before = client.post("/api/quote", json=EXAMPLE_1).json()["quote"]["lines"][0]["amount"]
    set_wool_price(config_dir, 20.00)
    after = client.post("/api/quote", json=EXAMPLE_1).json()["quote"]["lines"][0]["amount"]
    assert (before, after) == ("718.40", "872.00")


def test_missing_config_file(config_dir):
    (config_dir / "rules.yaml").unlink()
    with pytest.raises(ConfigError, match="^rules.yaml: .*No such file"):
        YamlConfigRepository(config_dir).get()


@pytest.mark.parametrize("file, change, message", [
    ("materials.yaml", lambda d: d["materials"][2].update(price_per_m2=0),
     "materials.yaml: materials.2.price_per_m2: Input should be greater than 0"),
    ("production.yaml", lambda d: d.update(labour_rate_per_hour=-18),
     "production.yaml: labour_rate_per_hour: Input should be greater than 0"),
    ("commercial.yaml", lambda d: d.update(margin_percent=100),
     "commercial.yaml: margin_percent: Input should be less than 100"),
    ("commercial.yaml", lambda d: d.update(minimum_lead_time_days=30),
     "commercial.yaml: minimum_lead_time_days: Value error, can't be longer than standard_lead_time_days"),
])
def test_invalid_config_file(config_dir, file, change, message):
    edit_yaml(config_dir / file, change)
    with pytest.raises(ConfigError) as error:
        YamlConfigRepository(config_dir).get()
    assert str(error.value) == message


def test_config_broken_while_running(config_dir):
    client = make_client(config_dir)
    set_wool_price(config_dir, -1)
    res = client.post("/api/quote", json=EXAMPLE_1)
    assert res.status_code == 500
    assert res.json() == {
        "detail": "Configuration problem: materials.yaml: materials.2.price_per_m2: Input should be greater than 0"}
