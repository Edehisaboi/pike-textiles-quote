// The screen only displays: every rule and price comes from the API.
const $ = (id) => document.getElementById(id);
let options = null;
let chosen = [];
let requestNumber = 0;
let timer = null;

function el(tag, attrs = {}, text = "") {
  const node = document.createElement(tag);
  Object.entries(attrs).forEach(([k, v]) => node.setAttribute(k, v));
  if (text) node.textContent = text;
  return node;
}

function money(value) {
  const [whole, pence = "00"] = String(value).split(".");
  return "£" + whole.replace(/\B(?=(\d{3})+(?!\d))/g, ",") + "." + pence.padEnd(2, "0");
}

function longDate(iso) {
  return new Date(iso + "T00:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
}

function radioGroup(container, name, values, labelFor, checkedValue) {
  values.forEach((value) => {
    const input = el("input", { type: "radio", name, value: String(value) });
    input.checked = value === checkedValue;
    const label = el("label");
    label.append(input, " " + labelFor(value));
    container.append(label);
  });
}

const radioValue = (name) => document.querySelector(`input[name="${name}"]:checked`)?.value ?? null;

async function loadOptions() {
  options = await (await fetch("/api/options")).json();
  radioGroup($("swatch-sizes"), "swatch-size", options.swatch_sizes_cm, (s) => `${s} x ${s} cm`, null);
  radioGroup($("covers"), "cover", options.covers, (c) => c, options.covers[0]);
  radioGroup($("delivery"), "delivery", options.delivery_regions, (r) => r, options.delivery_regions[0]);
  $("labels-name").textContent = options.labels;
  $("lead-time-hint").textContent = `Standard lead time: ${options.standard_lead_time_days} days`;
  renderMaterials();
  recalculate();
}

function renderMaterials() {
  // A material already added is left out of the dropdown.
  const select = $("material-select");
  const taken = new Set(chosen.map((m) => m.code));
  select.replaceChildren(el("option", { value: "" }, "Choose a material"));
  options.materials.filter((m) => !taken.has(m.code))
    .forEach((m) => select.append(el("option", { value: m.code }, m.name)));

  const cards = $("material-cards");
  cards.replaceChildren();
  chosen.forEach((m) => {
    const card = el("div", { class: "card", "data-material": m.code });
    const head = el("div", { class: "card-head" });
    head.append(el("strong", {}, m.name), el("span", { class: "muted" }, ` (${m.picked.size} of ${m.colours.length} colours)`));
    const remove = el("button", { type: "button", class: "link danger" }, "Remove");
    remove.onclick = () => { chosen = chosen.filter((c) => c !== m); renderMaterials(); recalculate(); };
    head.append(remove);

    const chips = el("div", { class: "chips" });
    m.colours.forEach((colour) => {
      const chip = el("button", { type: "button", class: "chip", "aria-pressed": String(m.picked.has(colour)) }, colour);
      chip.onclick = () => {
        m.picked.has(colour) ? m.picked.delete(colour) : m.picked.add(colour);
        renderMaterials();
        recalculate();
      };
      chips.append(chip);
    });
    card.append(head, chips);
    cards.append(card);
  });

  const count = chosen.reduce((n, m) => n + m.picked.size, 0);
  $("swatch-counter").textContent = `Swatches per book: ${count} / ${options.max_swatches_per_book}`;
  $("swatch-counter").classList.toggle("over", count > options.max_swatches_per_book);
}

function addMaterial() {
  const material = options.materials.find((m) => m.code === $("material-select").value);
  if (!material) return;
  chosen.push({ ...material, picked: new Set() });
  renderMaterials();
  recalculate();
}

function readOrder() {
  const books = $("books").value.trim();
  const size = radioValue("swatch-size");
  return {
    customer_name: $("customer-name").value,
    notes: $("notes").value,
    materials: chosen.map((m) => ({ code: m.code, colours: m.colours.filter((c) => m.picked.has(c)) })),
    books: /^\d+$/.test(books) ? Number(books) : null,
    swatch_size_cm: size === null ? null : Number(size),
    date_required: $("date-required").value || null,
    cover: radioValue("cover"),
    custom_labels: $("custom-labels").checked,
    delivery: radioValue("delivery"),
  };
}

function recalculate() {
  clearTimeout(timer);
  timer = setTimeout(sendOrder, 150);
}

// Until these are filled in, the order isn't ready to check, so no red errors yet.
function isComplete(order) {
  return order.materials.some((m) => m.colours.length) && order.books !== null
    && order.swatch_size_cm !== null && order.date_required !== null;
}

async function sendOrder() {
  const mine = ++requestNumber;
  const order = readOrder();
  if (!isComplete(order)) return showWaiting();
  try {
    const res = await fetch("/api/quote", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(order),
    });
    const body = await res.json();
    if (mine !== requestNumber) return; // a newer change has been sent since
    if (!res.ok) return showErrors([body.detail ?? "Something went wrong."]);
    body.ok ? showQuote(body.quote, order) : showErrors(body.errors);
  } catch {
    if (mine === requestNumber) showErrors(["Cannot reach the quote server. Is PikeQuote still running?"]);
  }
}

function row(label, value, cls = "") {
  const tr = el("tr", cls ? { class: cls } : {});
  tr.append(el("th", { scope: "row" }, label), el("td", {}, value));
  return tr;
}

function showQuote(q, order) {
  const panel = $("quote-panel");
  panel.replaceChildren(
    el("p", { class: "status ok" }, "This order can be made"),
    el("p", { class: "muted summary" },
      `${q.books.toLocaleString("en-GB")} books | ${q.swatches_per_book} swatches per book | ${q.total_swatches.toLocaleString("en-GB")} swatches`),
  );

  const costs = el("table", { class: "costs" });
  q.lines.forEach((line) => costs.append(row(line.label, money(line.amount))));
  costs.append(
    row("Base cost", money(q.base_cost), "gap"),
    row(`Rush surcharge (${q.rush_surcharge_percent}%)`, money(q.rush_surcharge)),
    row("Total cost", money(q.total_cost)),
    row(`Margin (${q.margin_percent}%)`, money(q.margin)),
    row(`Shipping (${q.delivery})`, money(q.shipping)),
  );

  const total = el("div", { class: "total" });
  total.append(
    el("p", {}, `Quote total: ${money(q.quote_total)}`),
    el("p", {}, `Price per book: ${money(q.price_per_book)}`),
  );
  panel.append(costs, total, el("p", { class: "muted" }, `Valid until ${longDate(q.valid_until)}`));
  showOrderDetails(order);
  setQuoteReady(true);
}

// Printed above the price breakdown; the form itself is hidden when printing.
function showOrderDetails(order) {
  const materials = chosen.map((m) => `${m.name}: ${m.colours.filter((c) => m.picked.has(c)).join(", ")}`);
  $("order-details").replaceChildren(
    el("p", {}, `Customer: ${order.customer_name || "-"}`),
    ...materials.map((line) => el("p", {}, line)),
    el("p", {}, `Books: ${order.books}`),
    el("p", {}, `Swatch size: ${order.swatch_size_cm} x ${order.swatch_size_cm} cm`),
    el("p", {}, `Date required: ${longDate(order.date_required)}`),
  );
}

function setQuoteReady(ready) {
  $("reference-line").hidden = !ready;
  $("print-quote").hidden = !ready;
}

function showWaiting() {
  $("quote-panel").replaceChildren(el("p", { class: "muted" }, "Fill in the order to see a quote."));
  setQuoteReady(false);
}

function showErrors(errors) {
  const list = el("ul", { class: "errors" });
  errors.forEach((e) => list.append(el("li", {}, e)));
  $("quote-panel").replaceChildren(
    el("p", { class: "status bad" }, "This order cannot be quoted yet"),
    list,
    el("p", { class: "muted" }, "No price is shown until these are fixed."),
  );
  setQuoteReady(false);
}

$("add-material").onclick = addMaterial;
$("order-form").addEventListener("input", (e) => { if (e.target.id !== "material-select") recalculate(); });
$("print-quote").onclick = () => window.print();
$("clear-form").onclick = () => location.reload();
loadOptions();
