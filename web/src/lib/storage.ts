import { openDB, type IDBPDatabase } from "idb";

export type StoredIso = {
  name: string;
  bytes: Uint8Array;
};

export type StoredGlb = {
  character: string;
  optionsKey: string;
  bytes: Uint8Array;
};

type MeleeDb = {
  iso: {
    key: string;
    value: StoredIso;
  };
  glb: {
    key: string;
    value: StoredGlb;
  };
  meta: {
    key: string;
    value: string;
  };
};

let dbPromise: Promise<IDBPDatabase<MeleeDb>> | null = null;

function getDb(): Promise<IDBPDatabase<MeleeDb>> {
  if (!dbPromise) {
    dbPromise = openDB<MeleeDb>("melee-web", 1, {
      upgrade(db) {
        if (!db.objectStoreNames.contains("iso")) {
          db.createObjectStore("iso");
        }
        if (!db.objectStoreNames.contains("glb")) {
          db.createObjectStore("glb");
        }
        if (!db.objectStoreNames.contains("meta")) {
          db.createObjectStore("meta");
        }
      },
    });
  }
  return dbPromise;
}

export async function saveIso(iso: StoredIso): Promise<void> {
  const db = await getDb();
  await db.put("iso", iso, "current");
}

export async function loadIso(): Promise<StoredIso | null> {
  const db = await getDb();
  return (await db.get("iso", "current")) ?? null;
}

export async function clearIso(): Promise<void> {
  const db = await getDb();
  await db.delete("iso", "current");
}

export async function saveGlb(glb: StoredGlb): Promise<void> {
  const db = await getDb();
  await db.put("glb", glb, `${glb.character}::${glb.optionsKey}`);
}

export async function loadGlb(character: string, optionsKey: string): Promise<StoredGlb | null> {
  const db = await getDb();
  return (await db.get("glb", `${character}::${optionsKey}`)) ?? null;
}

export async function saveMeta(key: string, value: string): Promise<void> {
  const db = await getDb();
  await db.put("meta", value, key);
}

export async function loadMeta(key: string): Promise<string | null> {
  const db = await getDb();
  return (await db.get("meta", key)) ?? null;
}

const EXPORT_VERSION = "2026-02-03-v6";

export function optionsKey(options: Record<string, unknown>): string {
  const entries = Object.entries(options).sort(([a], [b]) => a.localeCompare(b));
  return JSON.stringify({ exportVersion: EXPORT_VERSION, ...Object.fromEntries(entries) });
}
