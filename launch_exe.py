"""Entrypoint used by PyInstaller to launch the Streamlit dashboard."""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

from streamlit.web import cli as streamlit_cli

DASHBOARD_PORT: int | None = None


def launch_desktop_window(url: str) -> None:
    """Open the dashboard in an Edge app window, falling back to the browser."""
    edge_candidates = [
        Path(os.environ.get("PROGRAMFILES(X86)", "")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        Path(os.environ.get("PROGRAMFILES", "")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
    ]
    edge_exe = shutil.which("msedge") or next((str(path) for path in edge_candidates if path.is_file()), None)
    if edge_exe:
        subprocess.Popen([edge_exe, f"--app={url}", "--new-window"], close_fds=True)
    else:
        webbrowser.open(url)


def find_available_port() -> int:
    """Choose an unused local port for the bundled Streamlit server."""
    with socket.socket() as port_socket:
        port_socket.bind(("127.0.0.1", 0))
        return int(port_socket.getsockname()[1])


def open_browser_when_ready() -> None:
    """Open the dashboard after Streamlit has bound its local port."""
    if DASHBOARD_PORT is None:
        return
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", DASHBOARD_PORT), timeout=1):
                launch_desktop_window(f"http://127.0.0.1:{DASHBOARD_PORT}")
                return
        except OSError:
            time.sleep(0.5)


def main() -> None:
    """Start the bundled app from Streamlit's normal local web server."""
    global DASHBOARD_PORT
    bundle_root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    app_file = bundle_root / "dashboard" / "app.py"
    DASHBOARD_PORT = find_available_port()
    os.chdir(bundle_root)
    sys.path.insert(0, str(bundle_root))
    sys.argv = [
        "streamlit",
        "run",
        str(app_file),
        "--global.developmentMode=false",
        "--server.headless=true",
        "--server.address=127.0.0.1",
        f"--server.port={DASHBOARD_PORT}",
        "--browser.gatherUsageStats=false",
    ]
    threading.Thread(target=open_browser_when_ready, daemon=True).start()
    streamlit_cli.main()


if __name__ == "__main__":
    main()
