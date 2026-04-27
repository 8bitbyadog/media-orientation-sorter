import os
import subprocess
import sys
import webbrowser
import time
import threading

def run_backend():
    print("🚀 Starting Backend...")
    subprocess.run([sys.executable, "app.py"])

def run_frontend():
    print("🌐 Starting Frontend...")
    os.chdir("gui")
    subprocess.run(["npm", "run", "dev"])

if __name__ == "__main__":
    # Start backend in a thread
    backend_thread = threading.Thread(target=run_backend, daemon=True)
    backend_thread.start()

    # Wait a moment for backend
    time.sleep(2)

    # Open browser
    webbrowser.open("http://localhost:5173")

    # Start frontend (this will block)
    run_frontend()
