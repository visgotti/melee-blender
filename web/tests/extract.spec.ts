import { test, expect } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const defaultIso = "/Users/joeviscardi/source/repos/melee-blender/Super Smash Bros. Melee (USA) (En,Ja) (v1.02).iso";

function getIsoPath(): string {
  return process.env.MELEE_ISO_PATH || defaultIso;
}

test("extracts and renders a character", async ({ page }) => {
  const isoPath = getIsoPath();
  if (!fs.existsSync(isoPath)) {
    test.skip(true, `ISO not found at ${isoPath}`);
  }

  page.on("console", (msg) => {
    console.log(`[browser] ${msg.type()}: ${msg.text()}`);
  });

  await page.goto("/");

  const fileInput = page.locator('input[type="file"]');
  await expect(fileInput).toBeVisible();
  await fileInput.setInputFiles(isoPath);

  const extractButton = page.getByRole("button", { name: /extract/i });
  await extractButton.click();

  const logPanel = page.locator(".log-scroll");
  await expect(logPanel).toBeVisible();

  await expect(logPanel).toContainText("E2E mode: loaded fixture", {
    timeout: 10 * 60 * 1000,
  });

  // Wait for viewer to finish loading
  const viewerLoading = page.locator(".viewer-loading");
  await expect(viewerLoading).toBeHidden({ timeout: 10 * 60 * 1000 });

  // Confirm viewer ready log
  await expect(logPanel).toContainText("Viewer ready", { timeout: 2 * 60 * 1000 });
});
