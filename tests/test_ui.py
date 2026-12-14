import threading
import time

import pytest
import uvicorn
from conftest import CONFIG_DIR, COTTON_5, TODAY

from app.api import get_today
from main import create_app
from app.config import YamlConfigRepository


@pytest.fixture(scope="module")
def server_url():
    app = create_app(YamlConfigRepository(CONFIG_DIR))
    app.dependency_overrides[get_today] = lambda: TODAY
    # Port 8001, so the test can run while the app itself is open on 8000.
    server = uvicorn.Server(uvicorn.Config(app, host="localhost", port=8001, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield "http://localhost:8001"
    server.should_exit = True
    thread.join()


def test_example_1_on_screen_then_a_broken_rule(page, server_url):
    page.goto(server_url)
    page.get_by_text("Fill in the order to see a quote.").wait_for()
    assert page.locator("#reference-line").is_hidden()
    assert page.locator("#print-quote").is_hidden()
    page.fill("#customer-name", "Oakbridge Furniture")

    page.select_option("#material-select", label="Wool")
    page.click("#add-material")
    for chip in page.locator('[data-material="WOL"] .chip').all():
        chip.click()
    page.select_option("#material-select", label="Cotton")
    page.click("#add-material")
    for colour in COTTON_5:
        page.locator('[data-material="COT"] .chip', has_text=colour).click()

    assert page.locator("#material-select option", has_text="Wool").count() == 0

    page.fill("#books", "80")
    page.check('input[name="swatch-size"][value="20"]')
    page.fill("#date-required", "2027-01-25")

    panel = page.locator("#quote-panel")
    page.get_by_text("Quote total: £2,421.77").wait_for()
    assert "Price per book: £30.27" in panel.inner_text()
    assert "Valid until 13 January 2027" in panel.inner_text()
    assert page.locator("#swatch-counter").inner_text() == "Swatches per book: 17 / 40"
    assert page.locator("#reference-line").inner_text().startswith("Quote ref: Q-2026-")
    assert page.locator("#print-quote").is_visible()

    page.fill("#books", "9")
    page.get_by_text("9 books ordered. The minimum is 10.").wait_for()
    assert "This order cannot be quoted yet" in panel.inner_text()
    assert "£" not in panel.inner_text()
    assert page.locator("#print-quote").is_hidden()
