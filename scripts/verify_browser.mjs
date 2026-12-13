#!/usr/bin/env node
/**
 * Headless Chromium invariant verifier for primer.html.
 * Usage: verify_browser.mjs <path/to/primer.html> [--screenshot <out_dir>]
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
    } catch (_) {}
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

function parseArgs(argv) {
  let targetHtml = null;
  let screenshotDir = null;
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === "--screenshot" && i + 1 < argv.length) {
      screenshotDir = argv[++i];
    } else if (!argv[i].startsWith("--")) {
      targetHtml = argv[i];
    }
  }
  return { targetHtml, screenshotDir };
}

async function main() {
  const { targetHtml, screenshotDir } = parseArgs(process.argv);
  if (!targetHtml || !fs.existsSync(targetHtml)) {
    console.error("Usage: verify_browser.mjs <path/to/primer.html> [--screenshot <out_dir>]");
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

    // Check no external http script/link leaks
    const externalCount = await page.evaluate(() => {
      const scripts = [...document.querySelectorAll("script[src]")].filter(s => /^https?:/i.test(s.src));
      const links = [...document.querySelectorAll("link[href]")].filter(l => /^https?:/i.test(l.href));
      return scripts.length + links.length;
    });
    if (externalCount > 0) errors.push(`external CDN resources found: ${externalCount}`);

    // Desktop horizontal overflow check (Pass 1)
    if (await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth)) {
      errors.push("desktop horizontal overflow on Pass 1");
    }

    // Stage-0 first-step button interaction
    await page.locator("#sec-stage0 .conf-btn").first().click();
    if ((await page.locator("#sec-stage0 .callout").count()) < 1) {
      errors.push("Stage-0 calibration feedback failed to appear");
    }

    // Contrasting case diff reveal
    await page.locator("#sec-contrast button.btn.primary").first().click();
    if ((await page.locator("#sec-contrast .callout.ok").count()) < 1) {
      errors.push("Contrasting case synthesis bridge failed to reveal");
    }

    // Pretest confidence lock check
    const lockBtn = page.locator("#sec-pretests button.btn.primary").first();
    if (!(await lockBtn.isDisabled())) errors.push("pretest lock button must be disabled before option+confidence");
    await page.locator("#sec-pretests input[type='radio']").first().check();
    await page.locator("#sec-pretests .conf-btn").first().click();
    if (await lockBtn.isDisabled()) errors.push("pretest lock button stayed disabled after selecting option+confidence");
    await lockBtn.click();
    if ((await page.locator("#sec-pretests .callout").count()) < 1) errors.push("pretest feedback failed to render");

    if (screenshotDir) {
      fs.mkdirSync(screenshotDir, { recursive: true });
      await page.screenshot({ path: path.join(screenshotDir, "preview-light.png"), fullPage: false });
    }

    // Switch to Pass 2: Diagrams, CFT filter, Subgoal faded completion
    await page.locator('.tab-btn[data-pass="2"]').click();
    if ((await page.locator("#sec-cft").count()) !== 1) errors.push("Pass 2 CFT landscape missing");

    const svgOk = await page.evaluate(() =>
      [...document.querySelectorAll("svg")].every(s => {
        const r = s.getBoundingClientRect();
        return r.width > 0 && r.height > 0;
      })
    );
    if (!svgOk) errors.push("zero-sized SVG detected in Pass 2");

    // Click CFT theme tag on a mini-case and confirm visited counter increments
    await page.locator("#sec-cft .subgoal-box .conf-row button").first().click();
    const cftPill = await page.locator("#sec-cft h2 .pill").textContent();
    if (!cftPill || cftPill.startsWith("0/")) errors.push(`CFT visited counter did not increment: ${cftPill}`);

    // Solve faded subgoal step if present
    const subBtns = page.locator("#sec-subgoals .conf-row button.btn");
    if ((await subBtns.count()) > 0) {
      await subBtns.first().click();
      if ((await page.locator("#sec-subgoals .callout.ok").count()) < 1) {
        errors.push("Faded subgoal structured choice failed to reveal Expert Step");
      }
    }

    if (screenshotDir) {
      await page.locator("#theme-toggle").click();
      await page.screenshot({ path: path.join(screenshotDir, "preview-dark.png"), fullPage: false });
      await page.locator("#theme-toggle").click();
    }

    // Switch to Pass 3: FSRS & search filter
    await page.locator('.tab-btn[data-pass="3"]').click();
    if ((await page.locator("inline-flashcard").count()) < 1) errors.push("Pass 3 inline-flashcard components missing");
    await page.locator("inline-flashcard").first().locator("#flip-btn").click();
    await page.locator("inline-flashcard").first().locator('button[data-r="3"]').click();
    const dueText = await page.locator("inline-flashcard").first().locator("#due-lbl").textContent();
    if (!dueText || !dueText.includes("Scheduled:")) errors.push(`FSRS rating failed to update label: ${dueText}`);

    // Test Reset clears FSRS/Pretest cleanly
    await page.locator("#reset-progress-btn").click();
    const afterResetText = await page.locator("#mastery-pill").textContent();
    if (afterResetText !== "0% Active") errors.push(`Reset failed, mastery stayed: ${afterResetText}`);

    // All Passes + mobile 390px overflow check
    await page.locator('.tab-btn[data-pass="all"]').click();
    await page.setViewportSize({ width: 390, height: 844 });
    if (await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1)) {
      errors.push("mobile (390px) horizontal overflow detected");
    }

    if (errors.length > 0) {
      console.error("BROWSER VERIFY FAILED:");
      for (const e of errors) console.error(" - " + e);
      process.exit(1);
    }
    console.log("BROWSER VERIFY PASS: 0 errors, offline-clean, Stage0 + Contrast + Pretest + CFT + Subgoals + FSRS + Reset + 390px/1440px OK.");
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
