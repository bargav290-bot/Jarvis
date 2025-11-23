#!/usr/bin/env python3
"""Run Jarvis web server"""

from src.api.server import run_server

if __name__ == "__main__":
    run_server(host="0.0.0.0", port=8000)

