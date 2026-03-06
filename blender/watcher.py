#!/usr/bin/env python3
"""
watcher.py — DarianVille hot-reload server.

Watches darianville.db for changes, triggers a Blender rebuild,
then broadcasts a "reload" message over WebSocket so the browser
viewer refreshes the model automatically.

Usage:
    python3 watcher.py

Open browser viewer at: http://localhost:8000
"""

import asyncio
import json
import os
import sqlite3
import subprocess
import sys
import time
import threading
import http.server
import socketserver
from pathlib import Path

# Try importing websockets; guide user if missing
try:
    import websockets
except ImportError:
    print("[watcher] Installing websockets ...")
    subprocess.run([sys.executable, "-m", "pip", "install", "websockets", "-q"])
    import websockets

# ── Config ────────────────────────────────────────────────────────────────────
BASE_DIR     = Path(__file__).parent
DB_PATH      = BASE_DIR / "db" / "darianville.db"
BLENDER_SCRIPT = BASE_DIR / "build_from_db.py"
HTTP_PORT    = 8000
WS_PORT      = 8765
POLL_INTERVAL = 1.5   # seconds between DB mtime checks

# ── Globals ───────────────────────────────────────────────────────────────────
connected_clients: set = set()
is_building = False


# ── HTTP Server (serves the blender/ directory) ───────────────────────────────

class SilentHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_): pass   # suppress access logs


def run_http_server():
    os.chdir(BASE_DIR)
    with socketserver.TCPServer(("", HTTP_PORT), SilentHandler) as httpd:
        httpd.allow_reuse_address = True
        print(f"[http]    Serving http://localhost:{HTTP_PORT}")
        httpd.serve_forever()


# ── WebSocket Server ──────────────────────────────────────────────────────────

async def ws_handler(websocket):
    connected_clients.add(websocket)
    print(f"[ws]      Client connected  ({len(connected_clients)} total)")
    try:
        await websocket.wait_closed()
    finally:
        connected_clients.discard(websocket)
        print(f"[ws]      Client disconnected ({len(connected_clients)} total)")


async def broadcast(message: dict):
    if not connected_clients:
        return
    payload = json.dumps(message)
    await asyncio.gather(
        *[ws.send(payload) for ws in list(connected_clients)],
        return_exceptions=True
    )


# ── Blender Rebuild ───────────────────────────────────────────────────────────

async def trigger_rebuild(loop: asyncio.AbstractEventLoop):
    global is_building
    if is_building:
        print("[build]   Rebuild already in progress — skipping.")
        return
    is_building = True

    await asyncio.gather(
        broadcast({"event": "building", "message": "Rebuilding city model..."})
    )

    print(f"[build]   Starting Blender rebuild ...")
    t0 = time.time()

    # Log attempt to DB
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO rebuild_log (triggered_at, status) VALUES (?, 'pending')",
        (t0,)
    )
    log_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.commit()
    conn.close()

    # Run Blender in a thread so we don't block the event loop
    def run_blender():
        result = subprocess.run(
            ["blender", "--background", "--python", str(BLENDER_SCRIPT)],
            capture_output=True, text=True,
            cwd=str(BASE_DIR)
        )
        return result

    result = await loop.run_in_executor(None, run_blender)
    elapsed = round(time.time() - t0, 1)

    ok = result.returncode == 0 and "[build_from_db] Exported" in result.stdout

    # Update log
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "UPDATE rebuild_log SET completed_at=?, status=?, message=? WHERE id=?",
        (time.time(), "success" if ok else "error",
         result.stdout[-300:] if ok else result.stderr[-300:], log_id)
    )
    conn.commit()
    conn.close()

    is_building = False

    if ok:
        print(f"[build]   ✓ Rebuild complete in {elapsed}s")
        await broadcast({"event": "reload", "elapsed": elapsed})
    else:
        err = result.stderr[-400:]
        print(f"[build]   ✗ Rebuild FAILED ({elapsed}s)\n{err}")
        await broadcast({"event": "error", "message": err})


# ── DB Watcher ────────────────────────────────────────────────────────────────

async def db_watcher(loop: asyncio.AbstractEventLoop):
    last_mtime = 0.0
    print(f"[watcher] Watching {DB_PATH}  (poll every {POLL_INTERVAL}s)")
    while True:
        if DB_PATH.exists():
            mtime = DB_PATH.stat().st_mtime
            if mtime != last_mtime and last_mtime != 0:
                print(f"[watcher] DB changed — triggering rebuild ...")
                await trigger_rebuild(loop)
            last_mtime = mtime
        await asyncio.sleep(POLL_INTERVAL)


# ── Entry Point ───────────────────────────────────────────────────────────────

async def main():
    loop = asyncio.get_event_loop()

    # Ensure DB exists
    if not DB_PATH.exists():
        print(f"[watcher] DB not found — running init_db.py first ...")
        subprocess.run([sys.executable, str(BASE_DIR / "db" / "init_db.py")])

    # HTTP server in a background thread
    http_thread = threading.Thread(target=run_http_server, daemon=True)
    http_thread.start()

    # WebSocket server
    print(f"[ws]      WebSocket server on ws://localhost:{WS_PORT}")
    ws_server = await websockets.serve(ws_handler, "localhost", WS_PORT)

    print(f"\n{'='*55}")
    print(f"  DarianVille Hot-Reload active")
    print(f"  Browser:   http://localhost:{HTTP_PORT}")
    print(f"  WebSocket: ws://localhost:{WS_PORT}")
    print(f"  DB:        {DB_PATH}")
    print(f"  Edit the DB → model reloads automatically in browser")
    print(f"{'='*55}\n")

    try:
        await asyncio.gather(
            db_watcher(loop),
            ws_server.wait_closed(),
        )
    except KeyboardInterrupt:
        print("\n[watcher] Shutting down.")
    finally:
        ws_server.close()


if __name__ == "__main__":
    asyncio.run(main())
