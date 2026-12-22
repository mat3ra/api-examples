"""IndexedDB-based OIDC token cache storage for Pyodide Web Workers."""

import json

from pyodide.code import run_js  # type: ignore

_idb = run_js(
    """
(function() {
    const open = () => new Promise(resolve => {
        const req = indexedDB.open("mat3ra", 2);
        req.onupgradeneeded = (event) => {
            const db = event.target.result;
            if (!db.objectStoreNames.contains("tokens")) {
                db.createObjectStore("tokens");
            }
            if (!db.objectStoreNames.contains("wheel_manifest")) {
                db.createObjectStore("wheel_manifest");
            }
            if (!db.objectStoreNames.contains("wheel_data")) {
                db.createObjectStore("wheel_data");
            }
        };
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => resolve(null);
    });
    return {
        get: async () => {
            const db = await open();
            if (!db) return null;
            return new Promise(resolve => {
                const g = db.transaction("tokens").objectStore("tokens").get("oidc_cache");
                g.onsuccess = () => { db.close(); resolve(g.result || null); };
                g.onerror = () => { db.close(); resolve(null); };
            });
        },
        set: async (data) => {
            const db = await open();
            if (!db) return;
            const tx = db.transaction("tokens", "readwrite");
            tx.objectStore("tokens").put(data, "oidc_cache");
            return new Promise(resolve => { tx.oncomplete = () => { db.close(); resolve(); }; });
        }
    };
})()
"""
)


async def read_token_cache() -> dict:
    result = await _idb.get()
    return json.loads(str(result)) if result else {}


async def write_token_cache(cache: dict) -> None:
    await _idb.set(json.dumps(cache))
