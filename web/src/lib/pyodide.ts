/* eslint-disable @typescript-eslint/no-explicit-any */

export type Pyodide = {
  FS: {
    mkdirTree: (path: string) => void;
    writeFile: (path: string, data: Uint8Array) => void;
    unlink: (path: string) => void;
  };
  runPythonAsync: (code: string) => Promise<any>;
  globals: {
    get: (name: string) => any;
  };
  loadPackage: (names: string[] | string) => Promise<void>;
};

export type ExtractOptions = {
  skipAnimations: boolean;
  skipModels: boolean;
  blendOnly: boolean;
  noBlender: boolean;
  force: boolean;
};

let pyodideInstance: Pyodide | null = null;
let loadingPromise: Promise<Pyodide> | null = null;
const logSubscribers = new Set<(line: string) => void>();

type LoadPyodideFn = (options: {
  indexURL: string;
  stdout?: (line: string) => void;
  stderr?: (line: string) => void;
}) => Promise<Pyodide>;

function loadPyodideScript(): Promise<LoadPyodideFn> {
  return new Promise((resolve, reject) => {
    if ((window as unknown as { loadPyodide?: LoadPyodideFn }).loadPyodide) {
      resolve((window as unknown as { loadPyodide: LoadPyodideFn }).loadPyodide);
      return;
    }

    const script = document.createElement("script");
    script.src = "https://cdn.jsdelivr.net/pyodide/v0.25.1/full/pyodide.js";
    script.async = true;
    script.onload = () => {
      const loader = (window as unknown as { loadPyodide?: LoadPyodideFn }).loadPyodide;
      if (!loader) {
        reject(new Error("loadPyodide not found after script load"));
        return;
      }
      resolve(loader);
    };
    script.onerror = () => reject(new Error("Failed to load Pyodide script"));
    document.head.appendChild(script);
  });
}

function emitLog(line: string) {
  if (!line) return;
  logSubscribers.forEach((cb) => cb(line));
}

export function setPyodideLogger(cb: (line: string) => void): () => void {
  logSubscribers.add(cb);
  return () => logSubscribers.delete(cb);
}

const PY_FILES = [
  "iso_extractor.py",
  "hsd_exporter_11.py",
  "hsd_raw.py",
  "hsd_mesh_11.py",
  "gx_11.py",
  "gx_vertex_accessor.py",
  "triangle_converter.py",
  "gx_image_converter.py",
  "model_exporter_11.py",
  "ionet_11.py",
  "fighter_aj_manager.py",
  "sbm_fighter_data.py",
  "pyodide_entry.py",
  "dat_file_mappings.json",
];

async function fetchText(path: string): Promise<string> {
  const res = await fetch(path);
  if (!res.ok) {
    throw new Error(`Failed to load ${path}: ${res.status}`);
  }
  return res.text();
}

async function fetchBytes(path: string): Promise<Uint8Array> {
  const res = await fetch(path);
  if (!res.ok) {
    throw new Error(`Failed to load ${path}: ${res.status}`);
  }
  const buf = await res.arrayBuffer();
  return new Uint8Array(buf);
}

export async function getPyodide(): Promise<Pyodide> {
  if (pyodideInstance) return pyodideInstance;
  if (loadingPromise) return loadingPromise;

  loadingPromise = (async () => {
    const loadPyodide = await loadPyodideScript();
    const pyodide: Pyodide = await loadPyodide({
      indexURL: "https://cdn.jsdelivr.net/pyodide/v0.25.1/full/",
      stdout: (line: string) => emitLog(line),
      stderr: (line: string) => emitLog(line),
    });

    // Packages needed for numpy + pillow
    await pyodide.loadPackage(["numpy", "pillow"]);

    // Mount python files
    pyodide.FS.mkdirTree("/py");

    for (const file of PY_FILES) {
      const path = `/py/${file}`;
      if (file.endsWith(".json")) {
        const bytes = await fetchBytes(`/py/${file}`);
        pyodide.FS.writeFile(path, bytes);
      } else {
        const text = await fetchText(`/py/${file}`);
        const data = new TextEncoder().encode(text);
        pyodide.FS.writeFile(path, data);
      }
    }

    // Add /py to sys.path
    await pyodide.runPythonAsync(`import sys\nif '/py' not in sys.path: sys.path.insert(0, '/py')`);

    pyodideInstance = pyodide;
    return pyodide;
  })();

  return loadingPromise;
}

export async function extractGLBFromIso(
  isoBytes: Uint8Array,
  character: string,
  options: ExtractOptions,
): Promise<Uint8Array> {
  const pyodide = await getPyodide();
  pyodide.FS.mkdirTree("/work");

  const isoPath = "/work/input.iso";
  pyodide.FS.writeFile(isoPath, isoBytes);

  // Run extraction and return bytes
  await pyodide.runPythonAsync(`
from pyodide_entry import extract_character
`);

  const extractFn = pyodide.globals.get("extract_character");
  const result = extractFn(isoPath, character, JSON.stringify(options));
  // Convert to JS Uint8Array
  const jsResult = result.toJs ? result.toJs() : result;

  try {
    pyodide.FS.unlink(isoPath);
  } catch {
    // ignore cleanup errors
  }

  return jsResult as Uint8Array;
}

export type DebugExtractResult = {
  glb: Uint8Array;
  smd: string;
  dae: string;
};

export async function extractWithDebug(
  isoBytes: Uint8Array,
  character: string,
  options: ExtractOptions,
): Promise<DebugExtractResult> {
  const pyodide = await getPyodide();
  pyodide.FS.mkdirTree("/work");

  const isoPath = "/work/input.iso";
  pyodide.FS.writeFile(isoPath, isoBytes);

  // Run extraction with debug info
  await pyodide.runPythonAsync(`
from pyodide_entry import extract_character_with_debug
`);

  const extractFn = pyodide.globals.get("extract_character_with_debug");
  const result = extractFn(isoPath, character, JSON.stringify(options));
  
  // Convert PyProxy to JS object
  const jsResult = result.toJs ? result.toJs() : result;
  
  // Extract glb bytes from the result
  const glbProxy = jsResult.get ? jsResult.get("glb") : jsResult["glb"];
  const glbBytes = glbProxy?.toJs ? glbProxy.toJs() : glbProxy;
  
  const smd = jsResult.get ? jsResult.get("smd") : jsResult["smd"];
  const dae = jsResult.get ? jsResult.get("dae") : jsResult["dae"];

  try {
    pyodide.FS.unlink(isoPath);
  } catch {
    // ignore cleanup errors
  }

  return {
    glb: glbBytes as Uint8Array,
    smd: smd as string,
    dae: dae as string,
  };
}
