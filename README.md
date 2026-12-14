# Pike Textiles Quote Tool

A prototype of the Configure-Price-Quote part of Pike Textiles' decision support system.
A designer enters a customer's order for upholstery sample books, the tool checks it
against Pike's rules, and it shows a proposed quote with a full cost breakdown.

## Run it

1. Download `PikeQuote_Windows.zip` from the
   [latest release](https://github.com/Edehisaboi/pike-textiles-quote/releases/latest)
   and extract it. Double-click `PikeQuote.exe` inside. No Python or installation is
   needed. Keep it next to the `config` folder, which holds every price, rate and rule.
2. The quote screen opens in your browser at **http://localhost:8000**. If that port is in
   use, the tool picks the next free one and the console window shows which.
3. Close the console window to stop the tool.

The exe isn't signed, so Windows may show "Windows protected your PC". Click **More info**,
then **Run anyway**.

## How the quote is worked out

The figures below are my estimates for the prototype. The tool reads them all from the
`config` folder, not the code.

Everything is based on three counts. **Distinct swatches per book** is every material and
colour combination (wool in 12 colours and cotton in 5 is 17). **Books** is the number of
identical books ordered. **Total swatches** is the two multiplied, which is every piece of
fabric that gets cut.

| Step | How it's worked out |
|---|---|
| Materials | For each material, colours × swatch area in m² × books × price per m² |
| Machine time | 10 min setup per distinct swatch, plus 15 sec to cut each swatch, at £30 an hour |
| Labour | The same setup, plus 30 sec to finish each swatch, plus per book 6 min assembly, 1 min quality check and 1 min sorting for each material after the first, at £18 an hour |
| Cover and labels | Standard cover £1.80 per book, or printed cover £60 + £3 per book. Custom labels £25 + 5p per swatch |
| Base cost | All of the above added up |
| Rush surcharge | 15% of the base cost if needed in under 28 days (under 10 days is rejected) |
| Price | Total cost ÷ 0.65, a 35% margin on the selling price |
| Quote | Price plus flat shipping, £15 in the UK or £30 outside it |

Job complexity is charged through extra time, not a separate fee. Some fabrics are harder
to work with, so they take longer to cut and finish. Velvet takes 30% longer than a normal
fabric and faux leather 20% longer. Each extra material in a book also adds a minute of
sorting to every book.

Setup is paid once per distinct swatch, so the price per book drops as the order gets
bigger. Each line is rounded to the penny, so the breakdown always adds up.

**Example.** Wool in 12 colours and cotton in 5, 80 books, 20 × 20 cm, standard cover, UK
delivery, needed in 42 days. That's 17 distinct swatches and 1,360 swatches in total.

| Line | Working | £ |
|---|---|---|
| Materials | Wool 12 × 0.04 m² × 80 × £16, plus cotton 5 × 0.04 m² × 80 × £6.50 | 718.40 |
| Machine time | (17 × 10 min) + (1,360 × 15 sec) = 8.5 hours × £30 | 255.00 |
| Labour | 170 min setup + (1,360 × 30 sec) + 80 books × 8 min = 24.8 hours × £18 | 447.00 |
| Cover | 80 × £1.80 | 144.00 |
| **Base cost** | | **1,564.40** |
| Rush surcharge | Needed in 42 days, so none | 0.00 |
| Price | 1,564.40 ÷ 0.65 | 2,406.77 |
| Shipping | UK | 15.00 |
| **Quote** | £30.27 per book | **2,421.77** |

## Assumptions

- Prices are in pounds sterling, excluding VAT. The designer reviews the quote before
  sending it to the customer.
- Lead time is counted in calendar days from today.
- The colour names for velvet, linen blend and faux leather are made up. Wool and cotton
  use the names from the UI sketch.
- Quotes aren't saved, so the reference (`Q-YYYY-NNNN`) restarts at 0001 each time the
  tool starts.
- 