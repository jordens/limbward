/* global map */
import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";
import { createHash } from "node:crypto";

test.beforeEach(async ({ context, baseURL }) => {
  await context.route(/^https?:/, (route) =>
    new URL(route.request().url()).origin === baseURL
      ? route.continue()
      : route.abort(),
  );
});

test("Scout shows progress while the event track is pending", async ({
  page,
}) => {
  await page.goto("/");
  const scout = page
    .getByRole("link", { name: "Scout observing sites", exact: true })
    .first();
  // Observe the outgoing page while the incoming document is still pending.
  const feedback = page.locator("output.progress").evaluate(
    (status) =>
      new Promise((resolve) => {
        new MutationObserver(() => {
          if (status.checkVisibility()) resolve(status.textContent);
        }).observe(status, { childList: true });
      }),
  );
  const pending = new Promise((resolve) => page.route("**/*?scout", resolve));
  const opening = scout.click();
  const route = await pending;
  try {
    await expect(feedback).resolves.toContain("regional graze limit");
  } finally {
    await route.continue();
  }
  await opening;
  await expect(
    page.getByRole("button", { name: "Place stations and predict contacts" }),
  ).toBeVisible();
  await page.goBack();
  await expect(page.locator("output.progress")).toBeEmpty();
});

test("leaving aerial coverage restores the street map", async ({ page }) => {
  await page.goto("/berlin?scout");
  const imagery = page.getByRole("radio", { name: "Aerial imagery" });
  await page.evaluate(() => map.setView([52, 5], 13, { animate: false }));
  await expect(imagery).toHaveCount(0);
  await page.evaluate(() => map.setView([52.3, 13.2], 13, { animate: false }));
  await imagery.check();
  await page.evaluate(() => map.setView([52, 5], 13, { animate: false }));
  await expect(imagery).toHaveCount(0);
  await expect(
    page.getByRole("radio", { name: "OpenStreetMap" }),
  ).toBeChecked();
});

test("target and ISO UTC open Scout without coordinates", async ({ page }) => {
  await page.goto("/new");
  await page
    .getByLabel("Target", { exact: true })
    .fill(await page.locator("#known option").first().textContent());
  const utc = page.getByLabel("Approximate graze time");
  await utc.fill("2026-02-30 02:15");
  await page
    .getByRole("button", { name: "Scout observing sites", exact: true })
    .click();
  await expect(page.getByRole("alert")).toContainText("valid UTC date");
  await utc.fill("2026-12-30 02:15");
  await page
    .getByRole("button", { name: "Scout observing sites", exact: true })
    .click();
  await expect(
    page.getByRole("button", { name: "Place stations and predict contacts" }),
  ).toBeVisible();
});

test("download-only workbenches return the project to its owner", async ({
  page,
}) => {
  test.skip(!process.env.LIMBWARD_DOWNLOAD_ONLY);
  await page.goto("/berlin?scout");
  await page.getByLabel("Stations", { exact: true }).fill("2");
  const dirty = page.getByText("Unsaved", { exact: true });
  await expect(dirty).toBeVisible();
  await page.getByLabel("Lunar terrain").selectOption("global");
  await page
    .getByRole("button", { name: "Place stations and predict contacts" })
    .click();
  await expect(page.locator("#coordinates tr")).toHaveCount(2, {
    timeout: 45_000,
  });
  await expect(dirty).toBeVisible();
  const saved = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download project" }).click();
  const download = await saved;
  expect(download.suggestedFilename()).toMatch(/\.project\.json$/);
  const project = JSON.parse(await readFile(await download.path(), "utf8"));
  await expect(dirty).toHaveCount(0);
  await page.goto("/");
  await page
    .getByLabel("Open a project or published prediction")
    .setInputFiles(await download.path());
  await expect(page.locator("#prediction-credit")).toContainText(
    project.prediction.provenance.computed_utc,
    { timeout: 45_000 },
  );
  await expect(
    page.getByRole("button", {
      name: "Download field sheet for station " + project.active_station,
    }),
  ).toBeEnabled();
  await expect(dirty).toHaveCount(0);
  const height = page.getByLabel(/Aperture height/);
  await height.fill(String(Number(await height.inputValue()) + 1));
  await page.getByRole("button", { name: "Apply", exact: true }).click();
  await expect(dirty).toBeVisible({ timeout: 45_000 });
  const leave = page.waitForEvent("dialog").then(async (dialog) => {
    expect(dialog.type()).toBe("beforeunload");
    await dialog.dismiss();
  });
  await Promise.all([
    leave,
    page.getByRole("link", { name: "Events", exact: true }).click(),
  ]);
  expect(project.array_reference.latitude).toBeDefined();
  expect(
    (
      await page.request.post("/save-project", {
        data: { event: project, binding: {} },
      })
    ).status(),
  ).toBe(404);
});

test("an uploaded annual table scouts across midnight and the date line", async ({
  page,
}) => {
  const table = `Grazing Occultations Jan. 01 - Dec. 31, 2019
# 1: DEC. 31, 2019  STAR:    MOON: 30% SUNLIT, WAXING
 SOUTHERN LIMIT GRAZE   SAO 138464, MAG. 5.6
EAST LONG.  NORTH LAT. UNIVERS.TIME
 179 30 0   -15 0 0   23 59 59   20 180 1.7 -11 170 12DA
-179 30 0   -15 0 0    0  0  3   40 181 1.8 -12 171 13DA`;
  await page.goto("/");
  const companion = table
    .slice(table.indexOf("# 1:"))
    .replace("# 1:", "# 2:")
    .replace("EAST LONG.", "STAR IS DOUBLE\nEAST LONG.");
  const gap = companion.replace("# 2:", "# 3:").replaceAll("179 30", "179 00");
  const bytes = Buffer.from(
    "\ufeff" + [table, companion, gap].join("\n").replaceAll("\n", "\r\n"),
  );
  await page
    .getByLabel("Open a project or published prediction")
    .setInputFiles({
      name: "archive.txt",
      mimeType: "text/plain",
      buffer: bytes,
    });
  await page.getByLabel("Min. Moon altitude").fill("35");
  await page.getByLabel("Min. Moon altitude").press("Tab");
  await expect(page.locator("#position")).toContainText(
    "2020-01-01 00:00:02 UTC · -15.000°, -179.750°",
  );
  await expect(page.locator("#catalogue option:checked")).toContainText(
    "Gaia DR3 3599492076508072704",
  );
  await page.locator("#events").selectOption({ index: 1 });
  await expect(page.locator("#catalogue")).toHaveValue("");
  await expect(page.locator("#companion")).toContainText("STAR IS DOUBLE");
  await page.evaluate(() => {
    // Both published endpoints lie outside this view, but the track crosses it.
    map.setView([-15, 180.35], 14, { animate: false });
  });
  await expect(page.locator("#events option")).toHaveCount(2);
  await expect(page.locator("#events")).toHaveJSProperty("selectedIndex", 1);
  await page.goto("/");
  await page
    .getByLabel("Open a project or published prediction")
    .setInputFiles({
      name: "renamed.txt",
      mimeType: "text/plain",
      buffer: bytes,
    });
  await expect(page.locator("#events")).toHaveJSProperty("selectedIndex", 1);
  await expect(page.getByLabel("Min. Moon altitude")).toHaveValue("35");
  expect(await page.evaluate(() => map.getZoom())).toBe(14);
  await page.evaluate(() => {
    map.panTo([-12, 180.35], { animate: false });
  });
  await expect(page.locator("#events option")).toHaveCount(0);
  await page.evaluate(() => {
    map.panTo([-15, 180.35], { animate: false });
  });
  await page.locator("#events").selectOption({ index: 0 });
  await page.route("**/plan", (route) =>
    route.fulfill({ contentType: "text/plain", body: "ok" }),
  );
  const submitted = page.waitForRequest(
    (r) => r.method() === "POST" && new URL(r.url()).pathname === "/plan",
  );
  await page.getByRole("button", { name: "Scout this stretch" }).click();
  const project = JSON.parse(
    new URLSearchParams((await submitted).postData()).get("plan"),
  );
  expect(project.published_path.sha256).toBe(
    createHash("sha256").update(bytes).digest("hex"),
  );
  expect(project.published_path.number).toBe(1);
});

test("a stale scout recovers the array size after the latest edit", async ({
  page,
  context,
  baseURL,
}) => {
  test.skip(Boolean(process.env.LIMBWARD_DOWNLOAD_ONLY));
  const event = JSON.parse(await readFile("events/berlin.json", "utf8"));
  const saved = await page.request.post("/save-project", {
    headers: { Origin: baseURL },
    data: { event, binding: {} },
  });
  const { key, path } = await saved.json();
  const url = "/projects/" + key;
  await page.goto(url);
  const second = await context.newPage();
  await second.goto(url);
  await page.getByLabel("Stations", { exact: true }).fill("2");
  await page.getByRole("button", { name: "Save project" }).click();
  await expect(page.getByText(/^Saved .*\.project\.json$/)).toBeVisible();
  await page.getByLabel("Stations", { exact: true }).fill("4");
  await expect(page.getByText("Unsaved · " + path)).toBeVisible();
  await expect(page.getByText("Saved " + path, { exact: true })).toHaveCount(0);
  await page.getByLabel("Stations", { exact: true }).fill("2");
  await expect(page.getByText("Unsaved · " + path)).toHaveCount(0);
  const save = second.getByRole("button", { name: "Save project" });
  const recover = second.getByRole("button", { name: "Download a copy" });
  await save.click();
  await expect(recover).toBeVisible();
  await second.getByLabel("Stations", { exact: true }).fill("3");
  await expect(recover).toHaveCount(0);
  await save.click();
  const download = second.waitForEvent("download");
  await recover.click();
  const copy = JSON.parse(
    await readFile(await (await download).path(), "utf8"),
  );
  expect(copy.station_count).toBe(3);
  expect(JSON.parse(await readFile(path, "utf8")).station_count).toBe(2);
});

test("a saved scouting choice reopens and produces a reusable station project", async ({
  page,
}) => {
  let projectPath;
  async function saveAndOpen() {
    await page.getByRole("button", { name: "Save project" }).click();
    await expect(page.getByText(/^Saved .*\.project\.json$/)).toBeVisible();
    const path = new URL(page.url()).pathname;
    if (projectPath) expect(path).toBe(projectPath);
    projectPath = path;
    await page.goto("/");
    await page.locator(`a[href="${path}"]`).click();
  }

  await page.goto("/");
  await page.getByRole("link", { name: "New project" }).click();
  await page
    .getByLabel("Target")
    .fill(await page.locator("#known option").first().textContent());
  await page.getByLabel("Approximate graze time").fill("2026-12-30T02:15");
  await page.getByLabel("Latitude").fill("52.32");
  await page.getByLabel("Longitude").fill("13.16");
  await page.getByText("Scouting height", { exact: true }).click();
  await page.getByLabel("Height above WGS84 ellipsoid").fill("80");
  // Enter the scouting choices before the map script arrives, as on a slow connection.
  await page.route(
    "**/static/scout.js",
    async (route) => {
      try {
        await page.getByLabel("Stations", { exact: true }).fill("1");
        await page.getByLabel("Lunar terrain").selectOption("global");
      } finally {
        await route.continue();
      }
    },
    { times: 1 },
  );
  await page
    .getByRole("button", { name: "Scout observing sites", exact: true })
    .click();
  await saveAndOpen();
  await expect(page.getByLabel("Stations", { exact: true })).toHaveValue("1");
  await expect(page.getByLabel("Lunar terrain")).toHaveValue("global");
  // Observe the actual outgoing page while the server is calculating the array.
  const stages = new Set();
  await page.exposeFunction("recordStage", (message) => stages.add(message));
  await page.locator("output.progress").evaluate((status) => {
    new MutationObserver(() => {
      if (status.checkVisibility() && status.textContent)
        window.recordStage(status.textContent);
    }).observe(status, { childList: true });
  });
  await page
    .getByRole("button", { name: "Place stations and predict contacts" })
    .click();
  const stations = page.locator("#sites-table tbody tr");
  await expect(stations).toHaveCount(1, { timeout: 45_000 });
  expect(stages.size).toBeGreaterThan(1);
  const form = page.locator("#station-edit");
  const aperture = form.getByLabel(/Aperture height/);
  const longitude = form.getByLabel(/Longitude/);
  const initialLongitude = await longitude.inputValue();
  const editedLongitude = (Number(initialLongitude) + 0.0001).toFixed(5);
  await longitude.fill(editedLongitude);
  await expect(page.locator("#plan-exports")).toHaveJSProperty("inert", true);
  await form.getByRole("button", { name: "Cancel" }).click();
  await expect(longitude).toHaveValue(initialLongitude);
  await longitude.fill(editedLongitude);
  await aperture.fill("84.42");
  await expect(
    stations.first().locator('[data-coordinate="height"]'),
  ).toHaveText("84.42");
  await page.route(
    new URL(page.url()).pathname,
    (route) => route.fulfill({ status: 502, body: "Terrain unavailable" }),
    { times: 1 },
  );
  await form.getByRole("button", { name: "Apply" }).click();
  await expect(
    page.getByText(/Could not update prediction.*Terrain unavailable/),
  ).toBeVisible();
  await expect(longitude).toHaveValue(editedLongitude);
  await expect(page.locator("#plan-exports")).toHaveJSProperty("inert", true);
  await form.getByRole("button", { name: "Apply" }).click();
  await expect(page.locator("#sites-table")).not.toHaveAttribute("inert", "", {
    timeout: 45_000,
  });
  await saveAndOpen();
  await expect(longitude).toHaveValue(editedLongitude, { timeout: 45_000 });
  await expect(aperture).toHaveValue("84.42");
  await aperture.fill("85.42");
  await form.getByRole("button", { name: "Apply" }).click();
  await saveAndOpen();
  await expect(aperture).toHaveValue("85.42", { timeout: 45_000 });
});

test("map and keyboard placement share one recoverable station draft", async ({
  page,
}) => {
  const event = JSON.parse(await readFile("events/berlin.json", "utf8"));
  const site = { ...event.reference, name: "A" };
  await page.goto("/");
  await page.locator("#event-file").setInputFiles({
    name: "placement.project.json",
    mimeType: "application/json",
    buffer: Buffer.from(
      JSON.stringify({
        ...event,
        terrain: "ldem_16.lbl",
        stations: [site],
        active_station: "A",
      }),
    ),
  });
  const add = page.locator("#add-station");
  await add.click({ timeout: 45_000 });
  const form = page.locator("#station-edit");
  const proposed = page.locator('.station-pin[title="B"]');
  await page.locator("#map").click({ position: { x: 300, y: 240 } });
  await expect(proposed).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(proposed).toHaveCount(0);
  await add.press("Enter");
  await form.getByLabel(/Latitude/).fill("52.321");
  await form.getByLabel(/Longitude/).fill("13.16");
  const attempts = [];
  await page.route("/plan", async (route) => {
    attempts.push(route.request().postDataJSON().stations.at(-1));
    await route.fulfill({ status: 422, body: "Terrain unavailable" });
  });
  await form.getByLabel(/Longitude/).press("Enter");
  await expect(page.locator("#edit-status")).toContainText(
    "Terrain unavailable",
  );
  await expect(proposed).toBeVisible();
  await form.getByLabel(/Aperture height/).fill("83.25");
  await form.getByRole("button", { name: "Apply" }).click();
  await expect(page.locator("#edit-status")).toContainText(
    "Terrain unavailable",
  );
  const position = { name: "B", latitude: 52.321, longitude: 13.16 };
  expect(attempts).toEqual([
    position,
    { ...position, height: 83.25, height_source: "manual" },
  ]);
  await form.getByRole("button", { name: "Cancel" }).click();
  await expect(page.locator("#station-heading")).toHaveText("Station A");
});

test("cancel a failed station drag and restore the issued selection", async ({
  page,
}) => {
  const event = JSON.parse(await readFile("events/berlin.json", "utf8"));
  const stations = [
    { ...event.reference, name: "A" },
    {
      ...event.reference,
      name: "B",
      longitude: event.reference.longitude + 0.01,
    },
  ];
  await page.goto("/");
  await page
    .getByLabel("Open a project or published prediction")
    .setInputFiles({
      name: "drag.project.json",
      mimeType: "application/json",
      buffer: Buffer.from(
        JSON.stringify({
          ...event,
          terrain: "ldem_16.lbl",
          stations,
          active_station: "B",
        }),
      ),
    });
  const selectedPosition = page.locator('#coordinates tr[aria-current="true"]');
  const selectedContacts = page.locator('#contacts tbody[aria-current="true"]');
  await expect(selectedPosition).toHaveAttribute("data-station", "B", {
    timeout: 45_000,
  });
  await expect(selectedContacts).toHaveAttribute("data-station", "B");
  const pinA = page.locator('.station-pin[title="A"]');
  await pinA.scrollIntoViewIfNeeded();
  const position = await pinA.boundingBox();
  const pinX = async () => (await pinA.boundingBox()).x;
  const original = await pinX();
  const lonA = page.locator(
    '#coordinates [data-station="A"] [data-coordinate="longitude"]',
  );
  const originalLongitude = await lonA.textContent();
  let release;
  const held = new Promise((resolve) => {
    release = resolve;
  });
  await page.route(
    new URL(page.url()).pathname,
    async (route) => {
      await held;
      await route.fulfill({ status: 503, body: "Prediction unavailable" });
    },
    { times: 1 },
  );
  await page.mouse.move(position.x + 16, position.y + 16);
  await page.mouse.down();
  await page.mouse.move(position.x + 48, position.y + 16, { steps: 4 });
  const dropped = await pinX();
  await page.mouse.up();
  try {
    await expect(selectedContacts).toHaveAttribute("data-station", "A");
    await expect(selectedPosition).toHaveAttribute("data-station", "A");
    await expect(page.locator(".progress")).toHaveText(
      "Recalculating contact times for station A…",
    );
    expect(await pinX()).toBeCloseTo(dropped, 0);
    expect(dropped).not.toBe(original);
    expect(await lonA.textContent()).not.toBe(originalLongitude);
    const directions = new URL(
      await page.locator("#station-link").getAttribute("href"),
    );
    const [, longitude] = directions.searchParams.get("destination").split(",");
    expect(Number(longitude).toFixed(5)).toBe(await lonA.textContent());
    await expect(page.locator("#sightline")).toBeHidden();
  } finally {
    release();
  }
  await expect(page.locator("#edit-status")).toContainText("Apply to retry");
  expect(await pinX()).toBeCloseTo(dropped, 0);
  await page.getByRole("button", { name: "Cancel" }).click();
  await expect.poll(pinX).toBeCloseTo(original, 0);
  await expect(lonA).toHaveText(originalLongitude);
  await expect(page.locator("#station-link")).toContainText("Directions to B");
  await expect(page.locator("#sightline")).toBeVisible();
  await expect(selectedContacts).toHaveAttribute("data-station", "B");
  await expect(selectedPosition).toHaveAttribute("data-station", "B");

  // Reverting both fields after a failed drag must also restore the issued selection.
  await page.route(
    new URL(page.url()).pathname,
    (route) => route.fulfill({ status: 503, body: "Prediction unavailable" }),
    { times: 1 },
  );
  await pinA.scrollIntoViewIfNeeded();
  const pin = await pinA.boundingBox();
  await page.mouse.move(pin.x + 16, pin.y + 16);
  await page.mouse.down();
  await page.mouse.move(pin.x + 48, pin.y + 32, { steps: 4 });
  await page.mouse.up();
  await expect(page.locator("#edit-status")).toContainText("Apply to retry");
  await page
    .locator('#station-edit [name="latitude"]')
    .fill(String(stations[0].latitude));
  await page
    .locator('#station-edit [name="longitude"]')
    .fill(String(stations[0].longitude));
  await expect(selectedPosition).toHaveAttribute("data-station", "B");
  await expect(selectedContacts).toHaveAttribute("data-station", "B");
  await expect(page.locator("#field-sheet")).toHaveText(
    "Download field sheet for station B",
  );
  await expect(page.locator("#plan-exports")).toHaveJSProperty("inert", false);
});

test("station revisits reuse the report until the array changes", async ({
  page,
}) => {
  const event = JSON.parse(await readFile("events/berlin.json", "utf8"));
  const project = {
    ...event,
    terrain: "ldem_16.lbl",
    stations: [
      { ...event.reference, name: "A" },
      {
        ...event.reference,
        name: "B",
        latitude: 52.321,
        height_source: "manual",
      },
    ],
    active_station: "A",
  };
  await page.goto("/");
  const picker = page.getByLabel("Open a project or published prediction");
  await picker.setInputFiles({
    name: "incomplete.json",
    mimeType: "application/json",
    buffer: Buffer.from("{}"),
  });
  await expect(page.getByRole("alert")).toContainText(
    "Missing Limbward project fields",
  );
  await picker.setInputFiles({
    name: "array.project.json",
    mimeType: "application/json",
    buffer: Buffer.from(JSON.stringify(project)),
  });
  const select = async (name) => {
    const row = page.locator(`#coordinates [data-station="${name}"]`);
    if (name === "A") await row.getByRole("link").press("Enter");
    else await row.locator('[data-coordinate="latitude"]').click();
    await expect(
      row.getByRole("button", { name: "Remove station " + name }),
    ).toBeVisible({ timeout: 45_000 });
    await expect(
      page.locator('#contacts tbody[aria-current="true"]'),
    ).toHaveAttribute("data-station", name);
  };
  await expect(
    page.getByRole("button", { name: "Remove station A" }),
  ).toBeVisible({
    timeout: 45_000,
  });
  await page.setViewportSize({ width: 390, height: 844 });
  const longitude = page.locator(
    '#coordinates [data-station="B"] [data-coordinate="longitude"]',
  );
  await longitude.scrollIntoViewIfNeeded();
  const cell = await longitude.boundingBox();
  await page.mouse.move(cell.x + 2, cell.y + cell.height / 2);
  await page.mouse.down();
  await page.mouse.move(cell.x + cell.width - 3, cell.y + cell.height / 2, {
    steps: 5,
  });
  await page.mouse.up();
  expect(await page.evaluate(() => getSelection().toString())).toContain(".");
  await expect(page.locator("#coordinates tr[aria-current]")).toHaveAttribute(
    "data-station",
    "A",
  );
  let posts = 0;
  let terrainRequests = 0;
  const endpoint = new URL("/plan", page.url()).href;
  page.on("request", (request) => {
    if (
      request.method() === "POST" &&
      [endpoint, endpoint + "?station"].includes(request.url())
    )
      posts++;
  });
  let release;
  const held = new Promise((resolve) => {
    release = resolve;
  });
  await page.route(endpoint + "?terrain-map", async (route) => {
    if (route.request().postDataJSON().active_station !== "B")
      return route.continue();
    terrainRequests++;
    if (terrainRequests > 1) return route.continue();
    await held;
    await route.fulfill({ status: 503, body: "Terrain unavailable" });
  });
  await select("B");
  const terrain = page.locator("#lunar-terrain");
  await terrain.scrollIntoViewIfNeeded();
  try {
    await expect(terrain.getByRole("status")).toContainText(
      "Drawing lunar terrain",
    );
    await select("A");
    await select("B");
    // A cached report rejoins its pending map even before scrolling back.
    await expect(terrain.getByRole("status")).toContainText(
      "Drawing lunar terrain",
    );
    expect(terrainRequests).toBe(1);
  } finally {
    release();
  }
  await expect(terrain.getByRole("status")).toContainText(
    "Terrain unavailable",
  );
  await terrain
    .getByRole("button", { name: "Show terrain for station B" })
    .click();
  await expect(terrain.getByRole("img").first()).toBeVisible({
    timeout: 45_000,
  });
  await select("A");
  await select("B");
  await terrain.scrollIntoViewIfNeeded();
  await expect(terrain.getByRole("img").first()).toBeVisible();
  expect(terrainRequests).toBe(2);
  expect(posts).toBe(1);
  await expect(page.getByText(/^Unsaved · /)).toHaveCount(0);
  const height = page.getByLabel(/Aperture height/);
  await height.fill("100.026");
  await height.press("Enter");
  await expect(page.locator("#sites-table")).toHaveJSProperty("inert", false, {
    timeout: 45_000,
  });
  await select("A");
  expect(posts).toBe(3);
  await expect(
    page.locator('#coordinates [data-station="B"] [data-coordinate="height"]'),
  ).toHaveText("100.03");
  await expect(page.getByText(/^Unsaved · /)).toBeVisible();
  await select("B");
  await height.fill(String(event.reference.height));
  await height.press("Enter");
  await expect(page.getByText(/^Unsaved · /)).toHaveCount(0, {
    timeout: 45_000,
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(
    page.getByRole("button", { name: "Download field sheet for station B" }),
  ).toBeVisible();
  await expect(page.locator("#coordinates input")).toHaveCount(0);
});

test("a failed recalculation keeps the selected station and original download", async ({
  page,
}) => {
  const bytes = await readFile("events/berlin.project.json");
  const project = JSON.parse(bytes);
  project.astronomy_sha256["finals2000A.all"] = "previous edition";
  project.terrain = "missing-survey.tif";
  await page.goto("/");
  await page
    .getByLabel("Open a project or published prediction")
    .setInputFiles({
      name: "issued.project.json",
      mimeType: "application/json",
      buffer: Buffer.from(JSON.stringify(project)),
    });
  const last = page.locator("#coordinates input").last();
  const site = project.stations[0];
  const row = page.getByRole("row").filter({
    has: page.getByRole("radio", { name: site.name, exact: true }),
  });
  await expect(row).toContainText(site.height.toFixed(2));
  await expect(row).toContainText("DGM1");
  await expect(page.locator("#elevation-data")).toContainText("BKG GCG2016");
  await expect(page.locator("#elevation-data")).toContainText("dl-de/by-2-0");
  await page.locator("#coordinates tr").last().locator("td").nth(1).click();
  await expect(last).toBeChecked();
  await page.getByRole("button", { name: "Recalculate" }).click();
  await expect(page.getByRole("alert")).toContainText("missing-survey.tif");
  await expect(
    page.getByRole("button", { name: "Recalculate with automatic terrain" }),
  ).toBeVisible();
  await expect(last).toBeChecked();
  await expect(
    page.locator('#contacts tbody[aria-current="true"]'),
  ).toHaveAttribute("data-station", await last.inputValue());
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download project" }).click();
  expect(
    JSON.parse(await readFile(await (await download).path(), "utf8")),
  ).toEqual(project);
});

test("a station project can update its astronomy and keep its array and campaign pressure", async ({
  page,
}) => {
  const event = JSON.parse(await readFile("events/berlin.json", "utf8"));
  const pressure = {
    hpa: 990,
    height: 80,
    latitude: 52.32,
    longitude: 13.16,
    utc: event.epoch,
  };
  const prediction = {
    ...event,
    terrain: "ldem_16.lbl",
    pressure_reading: pressure,
    astronomy_sha256: { "finals2000A.all": "previous edition" },
    iers_data_version: "archived",
    stations: [{ name: "North", ...event.reference }],
    active_station: "North",
  };
  await page.goto("/");
  await page
    .getByLabel("Open a project or published prediction")
    .setInputFiles({
      name: "prediction.json",
      mimeType: "application/json",
      buffer: Buffer.from(JSON.stringify(prediction)),
    });
  await expect(
    page.getByRole("heading", { name: "Astronomical inputs changed" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Recalculate" }).click();
  await expect(page.getByLabel(/Aperture height/)).toBeVisible({
    timeout: 45_000,
  });
  await expect(page.getByText(/^Unsaved · /)).toBeVisible();
  const saved = page.waitForResponse((response) =>
    response.url().endsWith("/save-project"),
  );
  await page.getByRole("button", { name: "Save project" }).click();
  const original = (await (await saved).json()).path;
  const project = JSON.parse(await readFile(original, "utf8"));
  expect(project.pressure_reading).toEqual(pressure);
  expect(project.astronomy_sha256["de440s.bsp"]).toMatch(/^[a-f0-9]{64}$/);
  expect(project.iers_data_version).not.toBe("archived");
  await expect(page.getByText(/^Unsaved · /)).toHaveCount(0);
  expect(project.stations.map((site) => site.name)).toEqual(["North"]);
  await expect(page).toHaveURL(/\/projects\//);
  const savedPath = new URL(page.url()).pathname;
  const terrain = page.locator("#lunar-terrain");
  await expect(terrain.locator("img")).toHaveCount(0);
  await page.route(
    "**/*?terrain-map",
    (route) =>
      route.fulfill({ status: 503, body: "Terrain temporarily unavailable" }),
    { times: 1 },
  );
  await page.getByRole("link", { name: "Lunar terrain", exact: true }).click();
  await expect(terrain.getByText(/Could not draw lunar terrain/)).toBeVisible();
  await terrain
    .getByRole("button", { name: "Show terrain for station North" })
    .click();
  await expect(terrain.getByRole("img")).toBeVisible({ timeout: 45_000 });
  const opening = page.context().waitForEvent("page");
  await page
    .getByRole("button", { name: /Scout other sites in a new project/ })
    .click();
  const scout = await opening;
  await expect(scout.getByLabel("Stations", { exact: true })).toHaveValue("1");
  await expect(page.locator("output.progress")).toBeEmpty();
  await scout.getByLabel("Stations", { exact: true }).fill("3");
  await expect(scout.getByText(/^Unsaved · /)).toBeVisible();
  const writing = scout.waitForResponse((r) =>
    r.url().endsWith("/save-project"),
  );
  await scout.getByRole("button", { name: "Save project" }).click();
  const copy = (await (await writing).json()).path;
  expect(copy).not.toBe(original);
  const choice = JSON.parse(await readFile(copy, "utf8"));
  expect(choice.station_count).toBe(3);
  expect(choice.stations).toBeUndefined();
  expect(JSON.parse(await readFile(original, "utf8"))).toEqual(project);
  await scout.close();
  await expect(page.getByLabel(/Aperture height/)).toBeVisible();
  await page.goto(savedPath);
  const aperture = page.getByLabel(/Aperture height/);
  await expect(aperture).toHaveValue(project.stations[0].height.toFixed(2));
  await expect(page.locator("#prediction-credit")).toContainText(
    project.prediction.provenance.computed_utc,
  );
  const saving = page.waitForResponse((r) => r.url().endsWith("/save-project"));
  await page.getByRole("button", { name: "Save a copy" }).click();
  const duplicate = (await (await saving).json()).path;
  expect(duplicate).not.toBe(original);
  await expect(page.getByText("Saved " + duplicate)).toBeVisible();
  await page.getByRole("button", { name: "Save project" }).click();
  await expect(page.getByText("Saved " + duplicate)).toBeVisible();
  expect(JSON.parse(await readFile(duplicate, "utf8"))).toEqual(project);
  expect(JSON.parse(await readFile(original, "utf8"))).toEqual(project);
});
