import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const repoRoot = path.resolve(__dirname, "..", "..");
const outDir = path.resolve(repoRoot, "web", "public", "e2e");
const character = process.env.E2E_CHARACTER || "Bowser";
const outPath = path.resolve(outDir, `${character}.glb`);

const candidatePaths = [
  path.resolve(repoRoot, "final-export", "exported", `${character}.glb`),
  path.resolve(repoRoot, "hsd-export", "exported", character, "models", `${character}.glb`),
];

function ensureDir(dir) {
  fs.mkdirSync(dir, { recursive: true });
}

function copyIfExists() {
  for (const p of candidatePaths) {
    if (fs.existsSync(p)) {
      fs.copyFileSync(p, outPath);
      return true;
    }
  }
  return false;
}

function buildGlbFromIso() {
  const isoPath = process.env.MELEE_ISO_PATH || path.resolve(repoRoot, "Super Smash Bros. Melee (USA) (En,Ja) (v1.02).iso");
  if (!fs.existsSync(isoPath)) {
    throw new Error(`ISO not found at ${isoPath}`);
  }

  const python = path.resolve(repoRoot, ".venv", "bin", "python");
  const pythonBin = fs.existsSync(python) ? python : "python3";
  const cmd = [
    path.resolve(repoRoot, "cross-platform", "melee_exporter.py"),
    isoPath,
    "--character",
    character,
    "--no-blender",
    "--skip-animations",
  ];

  const result = spawnSync(pythonBin, cmd, {
    cwd: repoRoot,
    stdio: "inherit",
  });

  if (result.status !== 0) {
    throw new Error(`melee_exporter failed with status ${result.status}`);
  }

  if (!copyIfExists()) {
    throw new Error(`GLB not found after export for ${character}`);
  }
}

ensureDir(outDir);

if (!fs.existsSync(outPath)) {
  const copied = copyIfExists();
  if (!copied) {
    buildGlbFromIso();
  }
}

console.log(`E2E GLB ready: ${outPath}`);
