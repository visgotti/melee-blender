import { fileURLToPath } from "node:url";
import path from "node:path";
import { promises as fs } from "node:fs";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const repoRoot = path.resolve(__dirname, "..", "..");
const publicPyDir = path.resolve(__dirname, "..", "public", "py");

const filesToCopy = [
  "dat_file_mappings.json",
  "cross-platform/iso_extractor.py",
  "cross-platform/hsd_exporter_11.py",
  "cross-platform/hsd_raw.py",
  "cross-platform/hsd_mesh_11.py",
  "cross-platform/gx_11.py",
  "cross-platform/gx_vertex_accessor.py",
  "cross-platform/triangle_converter.py",
  "cross-platform/gx_image_converter.py",
  "cross-platform/model_exporter_11.py",
  "cross-platform/ionet_11.py",
  "cross-platform/fighter_aj_manager.py",
  "cross-platform/sbm_fighter_data.py",
  "web/public/py/pyodide_entry.py",
];

async function ensureDir(dir) {
  await fs.mkdir(dir, { recursive: true });
}

async function copyFile(relPath) {
  const src = path.resolve(repoRoot, relPath);
  const fileName = path.basename(relPath);
  const dest = path.resolve(publicPyDir, fileName);
  await fs.copyFile(src, dest);
}

async function run() {
  await ensureDir(publicPyDir);
  await Promise.all(filesToCopy.map(copyFile));
  console.log(`Synced ${filesToCopy.length} Pyodide assets.`);
}

run().catch((err) => {
  console.error("Failed to sync Pyodide assets:", err);
  process.exit(1);
});
