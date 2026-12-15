import { before, after, test } from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { setTimeout as delay } from "node:timers/promises";
import { chromium } from "playwright";

const port = Number(process.env.UI_TEST_PORT || 4187);
const origin = `http://127.0.0.1:${port}`;
let server, browser;

before(async () => {
  server = spawn(
    process.execPath,
    [
      "node_modules/vite/bin/vite.js",
      "preview",
      "--host",
      "127.0.0.1",
      "--port",
      String(port),
      "--strictPort",
    ],
    { cwd: process.cwd(), windowsHide: true, stdio: "ignore" },
  );
  let ready = false;
  for (let i = 0; i < 100; i++) {
    if (server.exitCode !== null)
      throw new Error(
        "Preview failed to start; check the port and run npm run build.",
      );
    try {
      if ((await fetch(origin)).ok) {
        ready = true;
        break;
      }
    } catch {}
    await delay(100);
  }
  assert(ready, "Preview did not become ready");
  browser = await chromium.launch({
    headless: true,
    ...(process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH
      ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH }
      : {}),
  });
});
after(async () => {
  await browser?.close();
  server?.kill();
});

async function fixture(role = "admin") {
  const context = await browser.newContext({
    viewport: { width: 1280, height: 900 },
  });
  const page = await context.newPage();
  const state = {
    uploads: 0,
    asks: [],
    deletes: 0,
    failNext: false,
    hold: null,
    docs: [
      {
        id: "cloud/cours.txt",
        name: "cours.txt",
        size: 42,
        date: "2026-12-15",
        status: "indexed",
        chunks: 1,
      },
    ],
  };
  await page.route("**/api/**", async (route) => {
    const endpoint = new URL(route.request().url()).pathname.slice(4);
    const method = route.request().method();
    let body = {};
    if (endpoint === "/me")
      body = { name: "ui-test", role, collections: ["cloud"] };
    else if (endpoint === "/collections")
      body = [{ id: "cloud", name: "Cloud computing" }];
    else if (endpoint === "/health/ready") body = { status: "ready" };
    else if (endpoint === "/documents" && method === "GET") body = state.docs;
    else if (endpoint === "/documents" && method === "POST") {
      state.uploads++;
      body = { id: "cloud/fixture.txt", status: "pending" };
    } else if (endpoint === "/documents" && method === "DELETE") {
      state.deletes++;
      return route.fulfill({ status: 204 });
    } else if (endpoint === "/ask") {
      state.asks.push(route.request().postDataJSON());
      if (state.failNext) {
        state.failNext = false;
        return route.fulfill({
          status: 503,
          json: { detail: "Moteur local indisponible" },
        });
      }
      if (state.hold) await state.hold;
      body = {
        answer: "Réponse de fixture [1].",
        refused: false,
        latency_ms: 1,
        model: "ui-fixture",
        sources: [
          {
            id: 1,
            document_id: "cloud/cours.txt",
            source: "cours.txt",
            page: null,
            date: "2026-12-15",
            score: 0.8,
            excerpt: "Passage de test.",
          },
        ],
      };
    } else if (endpoint === "/documents/content")
      return route.fulfill({
        contentType: "text/plain",
        body: "Original de test",
      });
    return route.fulfill({ json: body });
  });
  await page.goto(origin);
  await page.getByLabel("Jeton d’accès").fill("fixture-only");
  await page.getByRole("button", { name: "Accéder à CloudRAG" }).click();
  await page.getByRole("heading", { name: "Le cloud, plus clair." }).waitFor();
  return { page, state, close: () => context.close() };
}

test("file picker preflight validates the entire selection before uploading", async () => {
  const f = await fixture();
  try {
    await f.page.getByRole("button", { name: /Bibliothèque/ }).click();
    const input = f.page.locator("input[type=file]");
    await input.setInputFiles([
      {
        name: "cours.pdf",
        mimeType: "application/pdf",
        buffer: Buffer.from("fixture"),
      },
      {
        name: "interdit.exe",
        mimeType: "application/octet-stream",
        buffer: Buffer.from("fixture"),
      },
    ]);
    await f.page
      .getByRole("alert")
      .filter({ hasText: "interdit.exe" })
      .waitFor();
    assert.equal(f.state.uploads, 0);
    await input.setInputFiles({
      name: "vide.txt",
      mimeType: "text/plain",
      buffer: Buffer.alloc(0),
    });
    await f.page
      .getByRole("alert")
      .filter({ hasText: "le fichier est vide" })
      .waitFor();
    assert.equal(f.state.uploads, 0);
    for (const name of ["COURS.PDF", "cours.docx", "cours.txt"]) {
      const before = f.state.uploads;
      await input.setInputFiles({
        name,
        mimeType: "application/octet-stream",
        buffer: Buffer.from("fixture"),
      });
      await f.page.waitForFunction(
        () => document.querySelector("input[type=file]")?.value === "",
      );
      assert.equal(f.state.uploads, before + 1);
    }
  } finally {
    await f.close();
  }
});

test("drag and drop applies size and extension checks without any upload", async () => {
  const f = await fixture();
  try {
    await f.page.getByRole("button", { name: /Bibliothèque/ }).click();
    for (const [name, size, message] of [
      ["interdit.exe", 10, "format non accepté"],
      ["gros.pdf", 20 * 1024 * 1024 + 1, "20 Mio"],
    ]) {
      await f.page.locator(".dropzone").evaluate(
        (element, { name, size }) => {
          const transfer = new DataTransfer();
          transfer.items.add(new File([new Uint8Array(size)], name));
          element.dispatchEvent(
            new DragEvent("drop", { bubbles: true, dataTransfer: transfer }),
          );
        },
        { name, size },
      );
      await f.page.getByRole("alert").filter({ hasText: message }).waitFor();
      assert.equal(f.state.uploads, 0);
    }
  } finally {
    await f.close();
  }
});

test("retry preserves the question and prevents simultaneous submissions", async () => {
  const f = await fixture();
  let release;
  try {
    f.state.failNext = true;
    await f.page.getByLabel("Votre question").fill("Explique Kubernetes");
    await f.page.getByRole("button", { name: "Envoyer la question" }).click();
    const retry = f.page.getByRole("button", {
      name: "Réessayer",
      exact: true,
    });
    await retry.waitFor();
    assert.equal(await f.page.locator(".thinking").count(), 0);
    // Changing the composer settings must not rewrite the failed request.
    await f.page
      .getByRole("button", { name: "Paramètres", exact: true })
      .click();
    await f.page.locator("input[type=range]").fill("8");
    f.state.hold = new Promise((resolve) => {
      release = resolve;
    });
    await retry.evaluate((element) => {
      element.click();
      element.click();
    });
    await f.page.locator(".thinking").waitFor();
    assert.equal(f.state.asks.length, 2);
    release();
    await f.page.getByText("SOURCES CONSULTÉES").waitFor();
    assert.deepEqual(f.state.asks[0], f.state.asks[1]);
    assert.equal(await f.page.locator(".message.user").count(), 1);
    assert.equal(await f.page.locator(".message.error").count(), 0);
    await f.page.getByRole("button", { name: /\[1\].*cours.txt/ }).click();
    await f.page.getByRole("dialog").getByText("Passage de test.").waitFor();
  } finally {
    release?.();
    await f.close();
  }
});

test("student library hides write controls and mobile has no horizontal overflow", async () => {
  const f = await fixture("student");
  try {
    await f.page.getByRole("button", { name: /Bibliothèque/ }).click();
    assert.equal(
      await f.page
        .getByRole("button", { name: "Ajouter des documents", exact: true })
        .count(),
      0,
    );
    assert.equal(
      await f.page.getByRole("button", { name: /Supprimer/ }).count(),
      0,
    );
    await f.page.setViewportSize({ width: 390, height: 844 });
    await f.page
      .getByRole("button", { name: "Assistant", exact: true })
      .click();
    assert(
      await f.page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    );
  } finally {
    await f.close();
  }
});

test("search, original download and cancellation of deletion remain usable", async () => {
  const f = await fixture();
  try {
    await f.page.getByRole("button", { name: /Bibliothèque/ }).click();
    await f.page.getByLabel("Rechercher un document").fill("inexistant");
    assert.equal(await f.page.locator("tbody tr").count(), 0);
    await f.page.getByLabel("Rechercher un document").fill("cours");
    await f.page.locator("tbody tr").waitFor();
    const downloaded = f.page.waitForEvent("download");
    await f.page.getByLabel("Télécharger cours.txt").click();
    assert.equal((await downloaded).suggestedFilename(), "cours.txt");
    await f.page.getByLabel("Supprimer cours.txt").click();
    await f.page
      .getByRole("dialog")
      .getByRole("button", { name: "Annuler" })
      .click();
    assert.equal(f.state.deletes, 0);
    assert.equal(await f.page.getByRole("dialog").count(), 0);
  } finally {
    await f.close();
  }
});
