"""Run the bundled app with one process; the browser opens when ready."""
import os
import socket
import threading
import time
import urllib.request
import webbrowser

import uvicorn

def find_port():
    requested = int(os.environ.get("SUPPORTIQ_PORT", "8000"))
    for port in range(requested, requested + 20):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError("No available local port. Close unused local servers and retry.")

def open_when_ready(url):
    for _ in range(120):
        try:
            with urllib.request.urlopen(url+"/api/health", timeout=1) as response:
                if response.status == 200:
                    webbrowser.open(url)
                    return
        except OSError:
            time.sleep(0.5)

if __name__ == "__main__":
    port = find_port()
    url = f"http://127.0.0.1:{port}"
    print(f"SupportIQ is starting. Open {url} in your browser.", flush=True)
    if os.environ.get("SUPPORTIQ_NO_BROWSER") != "1":
        threading.Thread(target=open_when_ready,args=(url,),daemon=True).start()
    uvicorn.run("backend.main:app",host="127.0.0.1",port=port,workers=1)
