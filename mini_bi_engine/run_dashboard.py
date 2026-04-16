#!/usr/bin/env python3
"""
Mini BI Engine Dashboard Launcher
Run this script to start the Streamlit dashboard
"""

import subprocess
import sys
import os

def main():
    print("🚀 Starting Mini BI Engine Dashboard...")
    print("=" * 50)

    # Check if streamlit is installed
    try:
        import streamlit
        print("✅ Streamlit is installed")
    except ImportError:
        print("❌ Streamlit not found. Installing...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "streamlit"])
        print("✅ Streamlit installed")

    # Check if other dependencies are available
    required_packages = ['pandas', 'matplotlib', 'openpyxl', 'pulp']
    missing_packages = []

    for package in required_packages:
        try:
            __import__(package)
            print(f"✅ {package} is available")
        except ImportError:
            missing_packages.append(package)
            print(f"❌ {package} not found")

    if missing_packages:
        print(f"\n📦 Installing missing packages: {', '.join(missing_packages)}")
        for package in missing_packages:
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        print("✅ All packages installed")

    print("\n🎯 Launching dashboard...")
    print("📱 Open your browser to: http://localhost:8501")
    print("❌ Press Ctrl+C to stop the server")
    print("=" * 50)

    # Launch streamlit
    app_path = os.path.join(os.path.dirname(__file__), "app.py")
    subprocess.run([sys.executable, "-m", "streamlit", "run", app_path])

if __name__ == "__main__":
    main()