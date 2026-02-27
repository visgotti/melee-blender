import React, { useCallback, useEffect, useMemo, useRef, useState, type DragEvent } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { ColladaLoader } from "three/examples/jsm/loaders/ColladaLoader.js";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { extractGLBFromIso, extractWithDebug, setPyodideLogger, type ExtractOptions, type DebugExtractResult } from "./lib/pyodide";
import {
  clearIso,
  loadGlb,
  loadIso,
  loadMeta,
  optionsKey as buildOptionsKey,
  saveGlb,
  saveIso,
  saveMeta,
} from "./lib/storage";
import "./App.css";

type CharacterEntry = {
  character: string;
  baseOutfit: string;
};

type NodeTree = {
  id: string;
  name: string;
  type: string;
  children: NodeTree[];
  object: THREE.Object3D;
};

type CliOptionConfig = {
  key: keyof ExtractOptions;
  label: string;
  defaultCli: boolean;
  defaultWeb: boolean;
  supportedInWeb: boolean;
  lockedValue?: boolean;
  help?: string;
};

const fallbackCliOptions: CliOptionConfig[] = [
  { key: "skipAnimations", label: "Skip animations", defaultCli: false, defaultWeb: false, supportedInWeb: true },
  { key: "skipModels", label: "Skip models", defaultCli: false, defaultWeb: false, supportedInWeb: false, lockedValue: false, help: "Browser mode requires models." },
  { key: "blendOnly", label: "Blend only", defaultCli: false, defaultWeb: false, supportedInWeb: false, lockedValue: false, help: "Browser mode does not support blend-only." },
  { key: "noBlender", label: "No Blender (pure Python)", defaultCli: false, defaultWeb: true, supportedInWeb: true, lockedValue: true, help: "Browser always runs without Blender." },
  { key: "force", label: "Force re-extract", defaultCli: false, defaultWeb: true, supportedInWeb: true },
];

type ViewerSource =
  | { type: "glb"; bytes: Uint8Array }
  | { type: "dae"; url: string };

function buildTree(root: THREE.Object3D): NodeTree {
  const rootNode: NodeTree = {
    id: root.uuid,
    name: root.name || root.type,
    type: root.type,
    object: root,
    children: [],
  };

  const queue: Array<{ obj: THREE.Object3D; node: NodeTree }> = [{ obj: root, node: rootNode }];

  while (queue.length > 0) {
    const current = queue.shift();
    if (!current) break;

    for (const child of current.obj.children) {
      const childNode: NodeTree = {
        id: child.uuid,
        name: child.name || child.type,
        type: child.type,
        object: child,
        children: [],
      };
      current.node.children.push(childNode);
      queue.push({ obj: child, node: childNode });
    }
  }

  return rootNode;
}

function TreeView({ node, selectedId, onSelect }: {
  node: NodeTree;
  selectedId?: string;
  onSelect: (node: NodeTree) => void;
}) {
  const isSelected = node.id === selectedId;
  return (
    <div className="tree-node">
      <button
        className={isSelected ? "tree-item selected" : "tree-item"}
        onClick={() => onSelect(node)}
        type="button"
      >
        <span className="tree-name">{node.name}</span>
        <span className="tree-type">{node.type}</span>
      </button>
      {node.children.length > 0 && (
        <div className="tree-children">
          {node.children.map((child) => (
            <TreeView key={child.id} node={child} selectedId={selectedId} onSelect={onSelect} />
          ))}
        </div>
      )}
    </div>
  );
}

function ModelViewer({
  source,
  onSceneReady,
  onError,
}: {
  source: ViewerSource;
  onSceneReady: (scene: THREE.Object3D) => void;
  onError: (message: string) => void;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!containerRef.current) return undefined;

    let cancelled = false;
    const container = containerRef.current;
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(window.devicePixelRatio);
    renderer.setSize(container.clientWidth, container.clientHeight);
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = null;

    const camera = new THREE.PerspectiveCamera(50, container.clientWidth / container.clientHeight, 0.1, 10000);
    camera.position.set(0, 3, 7);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;

    const ambient = new THREE.AmbientLight(0xffffff, 0.6);
    const directional = new THREE.DirectionalLight(0xffffff, 0.8);
    directional.position.set(5, 10, 5);
    scene.add(ambient, directional);

    if (source.type === "glb") {
      const loader = new GLTFLoader();
      const arrayBuffer = source.bytes.slice().buffer as ArrayBuffer;
      loader.parse(
        arrayBuffer,
        "",
        (gltf) => {
          if (cancelled) return;
          scene.add(gltf.scene);
          onSceneReady(gltf.scene);
        },
        (error) => {
          if (cancelled) return;
          const message = error instanceof Error ? error.message : "Failed to parse GLB";
          onError(message);
        }
      );
    } else {
      const loader = new ColladaLoader();
      loader.load(
        source.url,
        (collada) => {
          if (cancelled) return;
          scene.add(collada.scene);
          onSceneReady(collada.scene);
        },
        undefined,
        (error) => {
          if (cancelled) return;
          const message = error instanceof Error ? error.message : "Failed to load DAE";
          onError(message);
        }
      );
    }

    let frameId = 0;
    const render = () => {
      if (cancelled) return;
      try {
        controls.update();
        renderer.render(scene, camera);
      } catch (err) {
        const message = err instanceof Error && err.stack ? err.stack : String(err);
        onError(message);
        return;
      }
      frameId = requestAnimationFrame(render);
    };
    render();

    const handleResize = () => {
      if (!container) return;
      const width = container.clientWidth;
      const height = container.clientHeight;
      renderer.setSize(width, height);
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
    };
    window.addEventListener("resize", handleResize);

    return () => {
      cancelled = true;
      cancelAnimationFrame(frameId);
      window.removeEventListener("resize", handleResize);
      controls.dispose();
      renderer.dispose();
      if (renderer.domElement.parentElement) {
        renderer.domElement.parentElement.removeChild(renderer.domElement);
      }
    };
  }, [source, onSceneReady, onError]);

  return <div className="viewer-canvas" ref={containerRef} />;
}

class ViewerErrorBoundary extends React.Component<{ onError: (message: string) => void; children: React.ReactNode }, { hasError: boolean }> {
  constructor(props: { onError: (message: string) => void; children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  componentDidCatch(error: Error) {
    const details = error.stack ? `${error.message}\n${error.stack}` : error.message;
    this.props.onError(details);
  }

  render() {
    if (this.state.hasError) {
      return <div className="empty">Model failed to load</div>;
    }
    return this.props.children;
  }
}

function App() {
  const [isoFile, setIsoFile] = useState<File | null>(null);
  const [characters, setCharacters] = useState<CharacterEntry[]>([]);
  const [character, setCharacter] = useState<string>("");
  const [glbUrl, setGlbUrl] = useState<string | null>(null);
  const [glbBytes, setGlbBytes] = useState<Uint8Array | null>(null);
  const [loading, setLoading] = useState(false);
  const [log, setLog] = useState<string[]>([]);
  const [sceneRoot, setSceneRoot] = useState<THREE.Object3D | null>(null);
  const [selectedNode, setSelectedNode] = useState<NodeTree | null>(null);
  const [isoBytes, setIsoBytes] = useState<Uint8Array | null>(null);
  const [loadingIso, setLoadingIso] = useState(() => {
    try {
      return localStorage.getItem("melee:hasIso") === "1";
    } catch {
      return false;
    }
  });
  const isoLoadCancelledRef = useRef(false);
  const [options, setOptions] = useState<ExtractOptions>({
    skipAnimations: false,
    skipModels: false,
    blendOnly: false,
    noBlender: true,
    force: true,
  });
  const [cliOptions, setCliOptions] = useState<CliOptionConfig[]>(fallbackCliOptions);
  const cliOptionsInitializedRef = useRef(false);
  
  // Debug state for SMD/DAE text viewing
  const [debugMode, setDebugMode] = useState(false);
  const [smdText, setSmdText] = useState<string>("");
  const [daeText, setDaeText] = useState<string>("");
  const [smdUrl, setSmdUrl] = useState<string | null>(null);
  const [daeUrl, setDaeUrl] = useState<string | null>(null);
  const [debugTab, setDebugTab] = useState<"glb" | "smd" | "dae">("glb");

  useEffect(() => {
    fetch("/py/dat_file_mappings.json")
      .then((res) => res.json())
      .then((data: CharacterEntry[]) => {
        const sorted = [...data].sort((a, b) => a.character.localeCompare(b.character));
        setCharacters(sorted);
        if (sorted.length > 0) setCharacter(sorted[0].character);
      })
      .catch(() => setCharacters([]));
  }, []);

  useEffect(() => {
    fetch("/cli_options.json")
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data?.options && Array.isArray(data.options)) {
          setCliOptions(data.options as CliOptionConfig[]);
        }
      })
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    if (cliOptionsInitializedRef.current) return;
    cliOptionsInitializedRef.current = true;
    setOptions((prev) => {
      const next = { ...prev };
      for (const opt of cliOptions) {
        const value = opt.lockedValue ?? opt.defaultWeb;
        next[opt.key] = value;
      }
      return next;
    });
  }, [cliOptions]);

  useEffect(() => {
    return setPyodideLogger((line) => {
      setLog((prev) => [...prev, line]);
    });
  }, []);

  useEffect(() => {
    const handleError = (event: ErrorEvent) => {
      const message = event.error?.stack || event.message || "Unknown error";
      setLog((prev) => [...prev, `App error: ${message}`]);
    };
    const handleRejection = (event: PromiseRejectionEvent) => {
      const message = event.reason?.stack || String(event.reason || "Unhandled rejection");
      setLog((prev) => [...prev, `App error: ${message}`]);
    };
    window.addEventListener("error", handleError);
    window.addEventListener("unhandledrejection", handleRejection);
    return () => {
      window.removeEventListener("error", handleError);
      window.removeEventListener("unhandledrejection", handleRejection);
    };
  }, []);

  useEffect(() => {
    let isMounted = true;
    isoLoadCancelledRef.current = false;
    setLoadingIso(true);
    (async () => {
      const [savedIso, savedCharacter] = await Promise.all([
        loadIso(),
        loadMeta("lastCharacter"),
      ]);
      if (!isMounted) return;

      if (savedIso && !isoLoadCancelledRef.current) {
        const file = new File([savedIso.bytes], savedIso.name, { type: "application/octet-stream" });
        setIsoFile(file);
        setIsoBytes(savedIso.bytes);
        setLog((prev) => [...prev, `Loaded cached ISO: ${savedIso.name}`]);
        try {
          localStorage.setItem("melee:hasIso", "1");
        } catch {
          // ignore
        }
      }
      if (!savedIso) {
        try {
          localStorage.removeItem("melee:hasIso");
        } catch {
          // ignore
        }
      }

      if (savedCharacter) {
        setCharacter(savedCharacter);
      }
      setLoadingIso(false);
    })();

    return () => {
      isMounted = false;
    };
  }, []);

  useEffect(() => {
    if (character) {
      saveMeta("lastCharacter", character).catch(() => undefined);
    }
  }, [character]);

  useEffect(() => {
    if (glbBytes || daeUrl) {
      setSceneRoot(null);
    }
  }, [glbBytes, daeUrl]);

  useEffect(() => {
    return () => {
      if (glbUrl) URL.revokeObjectURL(glbUrl);
    };
  }, [glbUrl]);

  const tree = useMemo(() => (sceneRoot ? buildTree(sceneRoot) : null), [sceneRoot]);
  const isE2E = import.meta.env.VITE_E2E === "1";

  const handleSceneReady = useCallback((scene: THREE.Object3D) => {
    setSceneRoot(scene);
    setLog((prev) => [...prev, `Viewer ready: ${scene.children.length} root nodes`]);
  }, []);

  const handleViewerError = useCallback((message: string) => {
    console.error(message);
    const lines = message.split("\n").filter(Boolean);
    setLog((prev) => [...prev, ...lines.map((line) => `Viewer error: ${line}`)]);
  }, []);

  async function handleExtract() {
    if (!isoFile || !character) return;
    setLoading(true);
    setSmdText("");
    setDaeText("");
    setSmdUrl((prev) => {
      if (prev) URL.revokeObjectURL(prev);
      return null;
    });
    setDaeUrl((prev) => {
      if (prev) URL.revokeObjectURL(prev);
      return null;
    });
    setLog((prev) => [
      ...prev,
      `Starting extraction for ${character}...`,
      `Settings: animations=${options.skipAnimations ? "off" : "on"}, force re-extract=${options.force ? "on" : "off"}, debug=${debugMode ? "on" : "off"}`,
    ]);
    try {
      if (isE2E) {
        const res = await fetch(`/e2e/${character}.glb`);
        if (!res.ok) {
          throw new Error(`E2E fixture not found for ${character}`);
        }
        const bytes = new Uint8Array(await res.arrayBuffer());
        const blob = new Blob([bytes], { type: "model/gltf-binary" });
        const url = URL.createObjectURL(blob);
        setGlbBytes(bytes);
        setGlbUrl((prev) => {
          if (prev) URL.revokeObjectURL(prev);
          return url;
        });
        setLog((prev) => [...prev, `E2E mode: loaded fixture (${bytes.byteLength.toLocaleString()} bytes)`]);
        return;
      }
      
      // Skip cache in debug mode
      if (!debugMode) {
        const key = buildOptionsKey(options);
        const cached = await loadGlb(character, key);
        if (cached) {
          const blob = new Blob([cached.bytes], { type: "model/gltf-binary" });
          const url = URL.createObjectURL(blob);
          setGlbBytes(cached.bytes);
          setGlbUrl((prev) => {
            if (prev) URL.revokeObjectURL(prev);
            return url;
          });
          setLog((prev) => [...prev, `Loaded cached extraction. (${cached.bytes.byteLength.toLocaleString()} bytes)`]);
          return;
        }
      }

      const bytes = isoBytes ?? new Uint8Array(await isoFile.arrayBuffer());
      
      if (debugMode) {
        // Use debug extraction to also get SMD/DAE text
        const result = await extractWithDebug(bytes, character, options);
        const blob = new Blob([result.glb], { type: "model/gltf-binary" });
        const url = URL.createObjectURL(blob);
        setGlbBytes(result.glb);
        setGlbUrl((prev) => {
          if (prev) URL.revokeObjectURL(prev);
          return url;
        });
        setSmdText(result.smd);
        setDaeText(result.dae);
        setSmdUrl((prev) => {
          if (prev) URL.revokeObjectURL(prev);
          if (!result.smd) return null;
          return URL.createObjectURL(new Blob([result.smd], { type: "text/plain" }));
        });
        setDaeUrl((prev) => {
          if (prev) URL.revokeObjectURL(prev);
          if (!result.dae) return null;
          return URL.createObjectURL(new Blob([result.dae], { type: "model/vnd.collada+xml" }));
        });
        setLog((prev) => [...prev, 
          `Extraction complete (debug mode).`,
          `  GLB: ${result.glb.byteLength.toLocaleString()} bytes`,
          `  SMD: ${result.smd.length.toLocaleString()} chars`,
          `  DAE: ${result.dae.length.toLocaleString()} chars`,
        ]);
      } else {
        const glbBytes = await extractGLBFromIso(bytes, character, options);
        const blob = new Blob([glbBytes], { type: "model/gltf-binary" });
        const url = URL.createObjectURL(blob);
        setGlbBytes(glbBytes);
        setGlbUrl((prev) => {
          if (prev) URL.revokeObjectURL(prev);
          return url;
        });
        setSmdText("");
        setDaeText("");
        setSmdUrl((prev) => {
          if (prev) URL.revokeObjectURL(prev);
          return null;
        });
        setDaeUrl((prev) => {
          if (prev) URL.revokeObjectURL(prev);
          return null;
        });
        const key = buildOptionsKey(options);
        await saveGlb({ character, optionsKey: key, bytes: glbBytes });
        setLog((prev) => [...prev, `Extraction complete. (${glbBytes.byteLength.toLocaleString()} bytes)`]);
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : "Extraction failed";
      setLog((prev) => [...prev, message]);
    } finally {
      setLoading(false);
    }
  }

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    const file = event.dataTransfer.files?.[0];
    if (file) {
      isoLoadCancelledRef.current = true;
      setLoadingIso(false);
      setIsoFile(file);
      file.arrayBuffer().then((buf) => {
        const bytes = new Uint8Array(buf);
        setIsoBytes(bytes);
        saveIso({ name: file.name, bytes });
        try {
          localStorage.setItem("melee:hasIso", "1");
        } catch {
          // ignore
        }
      });
    }
  }

  function handleCancelIsoLoad() {
    isoLoadCancelledRef.current = true;
    setLoadingIso(false);
    setIsoFile(null);
    setIsoBytes(null);
    clearIso().catch(() => undefined);
    try {
      localStorage.removeItem("melee:hasIso");
    } catch {
      // ignore
    }
    setLog((prev) => [...prev, "Canceled cached ISO load. Please upload a new ISO."]);
  }

  return (
    <div className="app">
      <header className="header">
        <div className="title">
          <h1>Melee Web Extractor</h1>
          <p>Drag an ISO, extract a character, and preview the GLB in-browser.</p>
        </div>
      </header>

      <main className="main">
        <section className="panel left">
          <div
            className="dropzone"
            onDragOver={(e) => e.preventDefault()}
            onDrop={handleDrop}
          >
            <input
              type="file"
              accept=".iso"
              onChange={(e) => {
                const file = e.target.files?.[0] ?? null;
                isoLoadCancelledRef.current = true;
                setLoadingIso(false);
                setIsoFile(file);
                if (file) {
                  file.arrayBuffer().then((buf) => {
                    const bytes = new Uint8Array(buf);
                    setIsoBytes(bytes);
                    saveIso({ name: file.name, bytes });
                    try {
                      localStorage.setItem("melee:hasIso", "1");
                    } catch {
                      // ignore
                    }
                  });
                }
              }}
            />
            <div className="dropzone-content">
              {loadingIso && !isoFile ? (
                <>
                  <strong>Loading previous ISO...</strong>
                  <span>Reading from browser storage</span>
                  <button type="button" className="secondary" onClick={handleCancelIsoLoad}>
                    Cancel and upload new
                  </button>
                </>
              ) : (
                <>
                  <strong>{isoFile ? isoFile.name : "Drop ISO here"}</strong>
                  <span>{isoFile ? `${(isoFile.size / 1024 / 1024).toFixed(2)} MB` : "GameCube ISO (.iso)"}</span>
                </>
              )}
            </div>
          </div>

          <label className="field">
            <span>Character</span>
            <select value={character} onChange={(e) => setCharacter(e.target.value)}>
              {characters.map((c) => (
                <option key={c.character} value={c.character}>
                  {c.character}
                </option>
              ))}
            </select>
          </label>

          <div className="options">
            <h3>Extraction settings</h3>
            {cliOptions.map((opt) => {
              const disabled = opt.lockedValue !== undefined || !opt.supportedInWeb;
              const checked = opt.lockedValue ?? options[opt.key];
              return (
                <label className="check" key={opt.key}>
                  <input
                    type="checkbox"
                    checked={checked}
                    disabled={disabled}
                    onChange={(e) => setOptions((prev) => ({ ...prev, [opt.key]: e.target.checked }))}
                  />
                  <span>{opt.label}</span>
                </label>
              );
            })}
            <label className="check">
              <input
                type="checkbox"
                checked={debugMode}
                onChange={(e) => setDebugMode(e.target.checked)}
              />
              <span>Debug mode (show GLB/SMD/DAE tabs)</span>
            </label>
            {cliOptions.some((opt) => opt.help) && (
              <p className="hint">
                {cliOptions.filter((opt) => opt.help).map((opt) => opt.help).join(" ")}
              </p>
            )}
          </div>

          <button className="primary" onClick={handleExtract} disabled={!isoFile || loading}>
            {loading ? "Extracting..." : "Extract"}
          </button>

          <div className="log">
            <h3>Log</h3>
            <div className="log-scroll">
              {log.map((line, i) => (
                <div key={`${line}-${i}`} className="log-line">
                  {line}
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="panel center">
          {(() => {
            const viewerSource: ViewerSource | null = debugMode && debugTab === "dae" && daeUrl
              ? { type: "dae", url: daeUrl }
              : glbBytes
                ? { type: "glb", bytes: glbBytes }
                : null;

            if (!viewerSource) return <div className="empty">No model loaded</div>;

            const viewerKey = viewerSource.type === "glb" ? `glb-${glbUrl ?? "bytes"}` : `dae-${daeUrl}`;

            return (
              <ViewerErrorBoundary onError={handleViewerError}>
                <div className="viewer">
                  <ModelViewer
                    key={viewerKey}
                    source={viewerSource}
                    onSceneReady={handleSceneReady}
                    onError={handleViewerError}
                  />
                  {!sceneRoot && <div className="viewer-loading">Loading model...</div>}
                </div>
              </ViewerErrorBoundary>
            );
          })()}
        </section>

        <section className="panel right">
          <h3>Scene Graph</h3>
          <div className="tree">
            {tree ? (
              <TreeView node={tree} selectedId={selectedNode?.id} onSelect={setSelectedNode} />
            ) : (
              <div className="empty">Load a model to inspect</div>
            )}
          </div>

          <div className="details">
            <h3>Selection</h3>
            {selectedNode ? (
              <div className="details-grid">
                <div>
                  <span>Name</span>
                  <strong>{selectedNode.name}</strong>
                </div>
                <div>
                  <span>Type</span>
                  <strong>{selectedNode.type}</strong>
                </div>
                <div>
                  <span>Position</span>
                  <strong>
                    {selectedNode.object.position.toArray().map((v) => v.toFixed(3)).join(", ")}
                  </strong>
                </div>
                <div>
                  <span>Rotation</span>
                  <strong>
                    {selectedNode.object.rotation.toArray().slice(0, 3).map((v) => v.toFixed(3)).join(", ")}
                  </strong>
                </div>
                <div>
                  <span>Scale</span>
                  <strong>
                    {selectedNode.object.scale.toArray().map((v) => v.toFixed(3)).join(", ")}
                  </strong>
                </div>
              </div>
            ) : (
              <div className="empty">Select a node to inspect</div>
            )}
          </div>

          {/* Debug GLB/SMD/DAE Viewer */}
          {debugMode && (
            <div className="debug-viewer">
              <h3>Debug Output</h3>
              <div className="debug-tabs">
                <button
                  className={debugTab === "glb" ? "active" : ""}
                  onClick={() => setDebugTab("glb")}
                  type="button"
                >
                  GLB (3D View)
                </button>
                <button
                  className={debugTab === "smd" ? "active" : ""}
                  onClick={() => setDebugTab("smd")}
                  type="button"
                >
                  SMD ({smdText.length.toLocaleString()} chars)
                </button>
                <button
                  className={debugTab === "dae" ? "active" : ""}
                  onClick={() => setDebugTab("dae")}
                  type="button"
                >
                  DAE ({daeText.length.toLocaleString()} chars)
                </button>
              </div>
              <div className="debug-content">
                {debugTab === "glb" ? (
                  <div className="debug-glb-info">
                    <p>GLB exported successfully. View in the 3D viewer above.</p>
                    {glbUrl && (
                      <a href={glbUrl} download={`${character || 'model'}.glb`} className="download-btn">
                        Download GLB
                      </a>
                    )}
                  </div>
                ) : (
                  <div className="debug-text-view">
                    <div className="debug-downloads">
                      {debugTab === "smd" && smdUrl && (
                        <a href={smdUrl} download={`${character || 'model'}.smd`} className="download-btn">
                          Download SMD
                        </a>
                      )}
                      {debugTab === "dae" && daeUrl && (
                        <a href={daeUrl} download={`${character || 'model'}.dae`} className="download-btn">
                          Download DAE
                        </a>
                      )}
                    </div>
                    <pre>
                      {debugTab === "smd" ? smdText.slice(0, 50000) : daeText.slice(0, 50000)}
                      {(debugTab === "smd" ? smdText.length > 50000 : daeText.length > 50000) && "\n\n... (truncated)"}
                    </pre>
                  </div>
                )}
              </div>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

export default App;
