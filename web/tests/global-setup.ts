import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

export default async function globalSetup() {
  const __filename = fileURLToPath(import.meta.url);
  const __dirname = path.dirname(__filename);
  const scriptPath = path.resolve(__dirname, "..", "scripts", "prepare_e2e_glb.mjs");

  const result = spawnSync("node", [scriptPath], {
    stdio: "inherit",
    env: {
      ...process.env,
      E2E_CHARACTER: process.env.E2E_CHARACTER || "Bowser",
    },
  });

  if (result.status !== 0) {
    throw new Error(`E2E GLB preparation failed with status ${result.status}`);
  }
}
