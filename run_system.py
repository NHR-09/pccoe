#!/usr/bin/env python3
"""
Code Architecture Analyzer - Complete System Startup
Implements all MVP requirements from the task list
"""

import sys
import os
import subprocess
import threading
import time
from pathlib import Path

def check_dependencies():
    """Check if all required dependencies are installed"""
    try:
        import flask
        import groq
        import networkx
        import tree_sitter
        print("✅ All dependencies found")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Run: pip install -r requirements.txt")
        return False

def start_web_server():
    """Start the Flask web server"""
    print("🌐 Starting web server on http://localhost:5000")
    from api_server import app
    app.run(host='0.0.0.0', port=5000, debug=False)

def run_cli_analysis():
    """Run CLI analysis"""
    print("🔧 Starting CLI analysis mode")
    from orchestrator import CodeAnalysisOrchestrator, clone_repo
    
    try:
        github_url = input("Enter GitHub repository URL: ").strip()
        
        if github_url:
            print(f"Cloning {github_url}...")
            clone_result = clone_repo(github_url)
            print(f"Repository cloned successfully:")
            print(f"  - Commit: {clone_result['commit_sha'][:8]}")
            print(f"  - Files: {clone_result['files_count']}")
            print(f"  - Size: {clone_result['total_size_mb']}MB")
            repo_path = clone_result["cloned_path"]
        else:
            repo_path = "./repo"
            print("Using existing ./repo directory")
        
        print("\\nStarting code analysis...")
        orchestrator = CodeAnalysisOrchestrator(repo_path)
        result = orchestrator.orchestrate()
        
        if result.get("status") == "success":
            print("\\n✅ Analysis completed successfully!")
            print(f"📊 Results: {result['metadata']['processed_files']} files processed")
            print(f"🏗️  Architecture: {len(result.get('macro', []))} macro insights")
            print(f"📁 Output saved to: output/")
            print(f"🌐 View report: output/report.html")
        else:
            print(f"\\n❌ Analysis failed: {result.get('error')}")
            
    except Exception as e:
        print(f"\\n💥 Fatal error: {str(e)}")
        print("Check your API key and repository URL")

def main():
    """Main startup function"""
    print("🚀 Code Architecture Analyzer - Complete System")
    print("=" * 50)
    
    # Load environment variables from .env file
    from dotenv import load_dotenv
    load_dotenv()
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Check API key
    if not os.environ.get('GROQ_API_KEY'):
        print("❌ GROQ_API_KEY not found in environment variables")
        print("Make sure your .env file contains: GROQ_API_KEY=your-key-here")
        sys.exit(1)
    
    print("✅ API key loaded from .env file")
    
    # Create necessary directories
    Path("temp_repos").mkdir(exist_ok=True)
    Path("output").mkdir(exist_ok=True)
    Path("logs").mkdir(exist_ok=True)
    
    print("\\n📋 Available modes:")
    print("1. Web Interface (Full UI with interactive graph)")
    print("2. CLI Analysis (Command line interface)")
    print("3. Both (Web server + CLI)")
    
    choice = input("\\nSelect mode (1/2/3): ").strip()
    
    if choice == "1":
        start_web_server()
    elif choice == "2":
        run_cli_analysis()
    elif choice == "3":
        # Start web server in background thread
        web_thread = threading.Thread(target=start_web_server, daemon=True)
        web_thread.start()
        
        print("🌐 Web server started at http://localhost:5000")
        print("🔧 CLI mode also available below\\n")
        time.sleep(2)
        
        run_cli_analysis()
    else:
        print("Invalid choice. Exiting.")
        sys.exit(1)

if __name__ == "__main__":
    main()