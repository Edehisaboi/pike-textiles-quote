# Pike Textiles Quote Tool

A prototype of the Configure-Price-Quote part of Pike Textiles' decision support system.
A designer enters a customer's order for upholstery sample books, the tool checks it
against Pike's rules, and it shows a proposed quote with a full cost breakdown.

## Run the exe

1. Double-click `PikeQuote.exe`. No Python or installation is needed.
2. A console window opens, and the quote screen opens in your browser at
   **http://localhost:8000** once the server is ready. If port 8000 is already in use, the
   tool uses the next free port (8001, 8002, …); the console window shows which one.
3. Keep the console window open while you work. Close it to stop the tool.

`PikeQuote.exe` must stay next to the `config` folder, which holds every price, rate and rule.

The first time, Windows may show "Windows protected your PC" because the exe is not
signed. Click **More info**, then **Run anyway**.

## Change a price and watch the quote change

1. With the tool running, enter an order: Wool, all 12 colours, 80 books, 20 x 20 cm,
   required in six weeks. The quote panel shows **Materials £614.40**.
2. Open `config\materials.yaml` in Notepad. Under `name: Wool`, change
   `price_per_m2: 16.00` to `price_per_m2: 20.00` and save the file.
3. Change anything on the screen. Materials is now **£768.00**.

Every price, rate and rule is in the YAML files in the `config` folder, and any of them
can be changed and updated the same way.

## Run the tests

From the project folder, set up a virtual environment once, including Playwright's
Chromium browser for the screen test:

    python -m venv .venv
    .venv\Scripts\pip install -r requirements.txt
    .venv\Scripts\python -m playwright install chromium

Then run the tests:

    .venv\Scripts\python -m pytest

- **test_pricing.py:** the four worked examples to the penny.
- **test_rules.py:** every rule, including the boundaries (40/41 swatches, 10/9 and
  2,000/2,001 books, 10/9 days' lead time, 28/27 days for the rush surcharge).
- **test_api.py:** the API, a price change in config, and missing or invalid config files.
- **test_ui.py:** Playwright fills in the first example on the screen, checks £2,421.77,
  then breaks a rule and checks the error shows with no price.

To run the tool from source, use `.venv\Scripts\python main.py`. To rebuild `PikeQuote.exe`
after changing code (not config), run `.\build.ps1`.

## Assumptions

- Costs, rates and times are the estimates in the requirements. Prices are in pounds
  sterling, excluding VAT. The designer reviews the quote before sending it to the customer.
- Lead time is counted in calendar days from today. Needed in exactly 28 days means no rush
  surcharge; 27 days or fewer adds it. Exactly 10 days is allowed; 9 or fewer is rejected.
- The rush surcharge is a percentage of the base cost, and the margin is a share of the
  selling price (price = total cost ÷ (1 − margin)).
- Each cost line is rounded to the nearest penny as it is calculated, so the breakdown
  always adds up.
- Custom labels are charged per swatch cut (swatches per book × books).
- Price per book is the quote total, including shipping, divided by the number of books.
- Setup fees can be £0 (the standard cover has none). Every other price, rate and time in
  config must be above zero.
- The tables only give the number of colours for velvet, linen blend and faux leather, so
  their colour names are made up. Wool and cotton use the names from the UI sketch.
- The quote reference (`Q-YYYY-NNNN`) is numbered from 0001 each time the tool starts,
  because quotes are not saved. It is shown only once the order has a valid quote.
- The quote panel stays neutral until the order has a material with colours, a number of
  books, a swatch size and a date. Rule errors are shown only after that.
