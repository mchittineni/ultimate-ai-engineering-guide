// Run with the same playwright-core setup as graph_touch.cjs:
// node --test tests/graph_keyboard.cjs
const { test } = require("node:test");
const assert = require("node:assert/strict");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright-core");

test("question focus follows keyboard navigation", async (t) => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH });
  t.after(() => browser.close());
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 }, offline: true });
  page.setDefaultTimeout(3000);
  await page.goto(pathToFileURL("docs/index.html").href);
  const press = (key) => page.keyboard.press(key);
  const focused = (locator) => locator.evaluate((el) => el === document.activeElement);
  const search = page.locator("#search");
  const heading = page.locator("#detail h2");

  await press("/");
  await page.keyboard.type("rag");
  assert.ok(await focused(search));
  const result = page.locator("#results button").first();
  for (let i = 0; i < 30 && !(await focused(result)); i++) await press("Tab");
  assert.ok(await focused(result));
  const title = (await result.textContent()).replace(/^#\d+\s+/, "");
  await press("Enter");
  assert.equal(await heading.textContent(), title);
  assert.ok(await focused(heading));

  await press("Tab");
  const related = page.locator(".conn button").first();
  assert.ok(await focused(related));
  const nextTitle = await related.textContent();
  await press("Enter");
  assert.equal(await heading.textContent(), nextTitle);
  assert.ok(await focused(heading));

  // Clearing the query re-renders the selected question while typing.
  await press("/");
  await press("ControlOrMeta+a");
  await press("Backspace");
  assert.equal(await search.inputValue(), "");
  assert.ok(await focused(search));

  const dots = page.locator(".node");
  await dots.first().focus();
  await press("ArrowRight");
  assert.ok(await focused(dots.nth(1)));
  await press("Enter");
  assert.ok(await focused(dots.nth(1)));
  await press("ArrowLeft");
  assert.ok(await focused(dots.first()));
});
