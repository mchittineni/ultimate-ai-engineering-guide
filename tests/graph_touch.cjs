// From the repository root: npm install --no-save --package-lock=false playwright-core
// npx playwright-core install chromium && node --test tests/graph_touch.cjs
const { test } = require("node:test");
const assert = require("node:assert/strict");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright-core");

test("phone graph", async (t) => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH });
  t.after(() => browser.close());
  const page = await browser.newPage({
    viewport: { width: 375, height: 667 },
    hasTouch: true,
    isMobile: true,
    reducedMotion: "reduce",
  });
  page.setDefaultTimeout(2000);
  await page.goto(pathToFileURL("docs/index.html").href);
  const graph = await page.locator("#graph").boundingBox();
  const panel = page.locator("#detail");
  const open = async () => {
    await page.locator(".node").last().tap();
    assert.ok(await panel.isVisible());
  };

  await t.test("dismiss with the close button or a tap on the map", async () => {
    await open();
    await panel.getByRole("button", { name: "Close details" }).tap();
    assert.ok(await panel.isHidden());
    await open();
    await page.touchscreen.tap(graph.x + 12, graph.y + 12);
    assert.ok(await panel.isHidden());
  });

  await t.test("use filters, zoom and reset with details open", async () => {
    await page.goto(pathToFileURL("docs/index.html").href);
    await open();
    const chip = page.locator("#difficulty-chips button").first();
    await chip.tap();
    assert.equal(await chip.getAttribute("aria-pressed"), "false");
    for (const id of ["zoom-in", "zoom-out", "zoom-reset", "reset"]) {
      assert.ok(await panel.isVisible());
      await page.locator("#" + id).tap();
    }
    assert.ok(await panel.isHidden());
    assert.equal(await chip.getAttribute("aria-pressed"), "true");
  });

  await t.test("cancelling a drag leaves the next tap usable", async () => {
    await page.reload();
    const session = await page.context().newCDPSession(page);
    const y = Math.round(graph.y + graph.height / 2);
    const send = (type, x) =>
      session.send("Input.dispatchTouchEvent", {
        type,
        touchPoints: x ? [{ x, y, id: 1 }] : [],
      });
    await send("touchStart", 120);
    await send("touchMove", 155);
    assert.equal(await page.locator("#scene.dragging").count(), 1);
    await send("touchCancel");
    assert.equal(await page.locator("#scene.dragging").count(), 0);
    await page.locator("#zoom-reset").tap();
    await open();
    await panel.getByRole("button", { name: "Close details" }).tap();
  });

  await t.test("spreading two fingers zooms about their midpoint", async () => {
    await page.goto(pathToFileURL("docs/index.html").href);
    const session = await page.context().newCDPSession(page);
    const x = 150,
      y = Math.round(graph.y + graph.height / 2);
    const touch = (type, radius) =>
      session.send("Input.dispatchTouchEvent", {
        type,
        touchPoints: radius
          ? [
              { x: x - radius, y, id: 1 },
              { x: x + radius, y, id: 2 },
            ]
          : [],
      });
    const point = () =>
      page.locator("#scene").evaluate(
        (scene, [x, y]) => {
          const matrix = scene.getScreenCTM();
          const p = new DOMPoint(x, y).matrixTransform(matrix.inverse());
          return { x: p.x, y: p.y, scale: matrix.a };
        },
        [x, y],
      );
    const before = await point();
    await touch("touchStart", 35);
    await touch("touchMove", 70);
    await touch("touchEnd");
    const after = await point();
    assert.ok(Math.abs(after.scale / before.scale - 2) < 0.05);
    assert.ok(Math.hypot(after.x - before.x, after.y - before.y) < 2);
  });
});
