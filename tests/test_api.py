import shutil
import tempfile
from pathlib import Path

import yaml
from conftest import CONFIG_DIR, EXAMPLE_1, make_client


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


def test_changing_wool_price_changes_the_quote():
    with tempfile.TemporaryDirectory() as tmp:
        config_dir = Path(tmp) / "config"
        shutil.copytree(CONFIG_DIR, config_dir)
        client = make_client(config_dir)
        before = client.post("/api/quote", json=EXAMPLE_1).json()["quote"]["lines"][0]["amount"]

        materials = config_dir / "materials.yaml"
        data = yaml.safe_load(materials.read_text(encoding="utf-8"))
        next(m for m in data["materials"] if m["code"] == "WOL")["price_per_m2"] = 20.00
        materials.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")

        after = client.post("/api/quote", json=EXAMPLE_1).json()["quote"]["lines"][0]["amount"]
        assert (before, after) == ("718.40", "872.00")
