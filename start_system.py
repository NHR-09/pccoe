#!/usr/bin/env python3
"""
Simple startup script for the Code Architecture Analyzer system.
Starts the API server and opens the UI in the browser.
"""

import subprocess
import time
import webbrowser
import sys
import os
from pathlib import Path

def check_dependencies():
    """Check if required dependencies are installed"""
    try:
        import flask
        import flask_cors
        import networkx
        print("✓ All dependencies found")
        return True
    except ImportError as e:
        print(f"✗ Missing dependency: {e}")
        print("Please run: pip install -r requirements.txt")
        return False

def start_api_server():
    """Start the Flask API server"""
    print("Starting API server...")
    return subprocess.Popen([
        sys.executable, "api_server.py"
    ], cwd=Path(__file__).parent)

def open_ui():
    """Open the UI in the default browser"""
    print("Opening UI in browser...")
    time.sleep(3)  # Wait for server to start
    webbrowser.open("http://localhost:5000/ui")

def main():
    print("🚀 Starting Code Architecture Analyzer System")
    print("=" * 50)
    
    # Check dependencies
    if not check_dependencies():
        return 1
    
    # Create required directories
    Path("temp_repos").mkdir(exist_ok=True)
    Path("output").mkdir(exist_ok=True)
    
    try:
        # Start API server
        server_process = start_api_server()
        
        # Open UI
        open_ui()
        
        print("\n✓ System started successfully!")
        print("📊 UI: http://localhost:5000/ui")
        print("🔧 API: http://localhost:5000/api/test")
        print("\nPress Ctrl+C to stop the system")
        
        # Wait for server process
        server_process.wait()
        
    except KeyboardInterrupt:
        print("\n\n🛑 Shutting down system...")
        if 'server_process' in locals():
            server_process.terminate()
        print("✓ System stopped")
        return 0
    except Exception as e:
        print(f"✗ Error starting system: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())