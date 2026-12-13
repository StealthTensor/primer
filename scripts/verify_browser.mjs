#!/usr/bin/env node
/**
 * Headless Chromium invariant verifier for primer.html.
 * Checks zero console/page errors, desktop+mobile horizontal overflow,
 * interactive pretest confidence gate, pass tabs, CFT filters, and FSRS cards.
 */
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

const require = createRequire(import.meta.url);

function findPlaywrightCore() {
  const candidates = [];
  if (process.env.PLAYWRIGHT_CORE_PATH) candidates.push(process.env.PLAYWRIGHT_CORE_PATH);
  const home = os.homedir();
  const npxDir = path.join(home, ".npm", "_npx");
  if (fs.existsSync(npxDir)) {
    for (const entry of fs.readdirSync(npxDir)) {
      candidates.push(path.join(npxDir, entry, "node_modules", "playwright-core"));
    }
  }
  candidates.push(
    path.join(home, ".dsh", "dsh-browser", "node_modules", "playwright-core"),
    "playwright-core",
    "playwright"
  );
  for (const c of candidates) {
    try {
      return require(c);
    } catch (_) {
      // try next
    }
  }
  return null;
}

function findChromiumExecutable() {
  if (process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH && fs.existsSync(process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH)) {
    return process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH;
  }
  const cacheDir = path.join(os.homedir(), ".cache", "ms-playwright");
  if (fs.existsSync(cacheDir)) {
    const dirs = fs.readdirSync(cacheDir).sort().reverse();
    for (const d of dirs) {
      for (const rel of [
        path.join(d, "chrome-headless-shell-linux64", "chrome-headless-shell"),
        path.join(d, "chrome-linux64", "chrome"),
        path.join(d, "chrome-linux", "chrome")
      ]) {
        const full = path.join(cacheDir, rel);
        if (fs.existsSync(full)) return full;
      }
    }
  }
  for (const sysBin of ["/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/google-chrome", "/usr/bin/brave-browser"]) {
    if (fs.existsSync(sysBin)) return sysBin;
  }
  return undefined;
}

async function main() {
  const targetHtml = process.argv[2];
  if (!targetHtml || !fs.existsSync(targetHtml)) {
    console.error("Usage: verify_browser.mjs <path/to/primer.html>");
    process.exit(2);
  }

  const pw = findPlaywrightCore();
  if (!pw) {
    console.error("error: playwright-core not found on machine");
    process.exit(2);
  }

  const execPath = findChromiumExecutable();
  const browser = await pw.chromium.launch({
    headless: true,
    executablePath: execPath,
    args: ["--no-sandbox", "--disable-setuid-sandbox"]
  });

  const errors = [];
  const fileUrl = pathToFileURL(path.resolve(targetHtml)).href;

  try {
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await context.newPage();

    page.on("pageerror", (err) => errors.push(`pageerror: ${err.message}`));
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(`console.error: ${msg.text()}`);
    });

    await page.goto(fileUrl, { waitUntil: "load" });

    // Check Pass 1 render + no external http script/link leaks
    const externalCount = await page.evaluate(() => {
      const scripts = [...document.querySelectorAll("script[src]")].filter(s => /^https?:/i.test(s.src));
      const links = [...document.querySelectorAll("link[href]")].filter(l => /^https?:/i.test(l.href));
      return scripts.length + links.length;
    });
    if (externalCount > 0) errors.push(`external CDN resources found: ${externalCount}`);

    // Desktop horizontal overflow check (Pass 1)
    const deskOverflow1 = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth);
    if (deskOverflow1) errors.push("desktop horizontal overflow on Pass 1");

    // Verify pretest confidence lock blocks before option+confidence selected
    const lockDisabledInitially = await page.locator("#sec-pretests button.btn.primary").first().isDisabled();
    if (!lockDisabledInitially) errors.push("pretest lock button should be disabled before option+confidence");

    await page.locator("#sec-pretests input[type='radio']").first().check();
    await page.locator("#sec-pretests .conf-btn").first().click();
    const lockDisabledAfter = await page.locator("#sec-pretests button.btn.primary").first().isDisabled();
    if (lockDisabledAfter) errors.push("pretest lock button stayed disabled after selecting option+confidence");
    await page.locator("#sec-pretests button.btn.primary").first().click();
    const feedbackCount = await page.locator("#sec-pretests .callout").count();
    if (feedbackCount < 1) errors.push("pretest feedback card did not render after lock");

    // Switch to Pass 2 and check SVGs + CFT matrix
    await page.locator('.tab-btn[data-pass="2"]').click();
    const cftCount = await page.locator("#sec-cft").count();
    if (cftCount !== 1) errors.push("Pass 2 CFT landscape missing");
    const svgCheck = await page.evaluate(() => {
      const svgs = [...document.querySelectorAll("svg")];
      return svgs.every(s => {
        const r = s.getBoundingClientRect();
        return r.width > 0 && r.height > 0;
      });
    });
    if (!svgCheck) errors.push("zero-sized SVG detected in Pass 2");

    // Switch to Pass 3 and test FSRS <inline-flashcard> Shadow DOM flip & schedule
    await page.locator('.tab-btn[data-pass="3"]').click();
    const fsrsCount = await page.locator("inline-flashcard").count();
    if (fsrsCount < 1) errors.push("Pass 3 inline-flashcard components missing");
    await page.locator("inline-flashcard").first().locator("#flip-btn").click();
    await page.locator("inline-flashcard").first().locator('button[data-r="3"]').click();
    const dueText = await page.locator("inline-flashcard").first().locator("#due-lbl").textContent();
    if (!dueText || !dueText.includes("Scheduled:")) errors.push(`FSRS rating failed to update label: ${dueText}`);

    // Switch to All Passes and check mobile 390px overflow
    await page.locator('.tab-btn[data-pass="all"]').click();
    await page.setViewportSize({ width: 390, height: 844 });
    const mobOverflow = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1);
    if (mobOverflow) errors.push("mobile (390px) horizontal overflow detected");

    if (errors.length > 0) {
      console.error("BROWSER VERIFY FAILED:");
      for (const e of errors) console.error(" - " + e);
      process.exit(1);
    }
    console.log("BROWSER VERIFY PASS: 0 errors, offline-clean, pretest lock + Pass 1/2/3 + CFT + FSRS + 390px/1440px OK.");
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
