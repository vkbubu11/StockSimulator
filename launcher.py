"""Indító (StockSimulator.exe): elindítja az alkalmazást és megnyitja a böngészőben.
Az ablak bezárása leállítja az alkalmazást. A gépen telepített Pythont és csomagokat használja."""
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser

HERE = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
PORT = 8501
URL = f"http://localhost:{PORT}"


def running():
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", PORT)) == 0


def open_when_ready():
    for _ in range(120):  # Streamlit needs a few seconds on first start
        if running():
            webbrowser.open(URL)
            return
        time.sleep(0.5)


if __name__ == "__main__":
    if running():  # already started (e.g. from an earlier window): just show it
        webbrowser.open(URL)
        sys.exit(0)
    python = shutil.which("python") or shutil.which("py")
    if not python:
        input("Nem találom a Pythont a gépen (python vagy py parancs). Enter a kilépéshez...")
        sys.exit(1)
    print("Részvény-célár szimulátor indul... A böngésző magától megnyílik.")
    print("Ezt az ablakot hagyd nyitva; a bezárása leállítja a programot.\n")
    threading.Thread(target=open_when_ready, daemon=True).start()
    code = subprocess.call([python, "-m", "streamlit", "run", os.path.join(HERE, "app.py"),
                            "--server.headless", "true", "--server.port", str(PORT)], cwd=HERE)
    if code:
        input(f"A program hibával állt le (kód: {code}). Enter a kilépéshez...")
