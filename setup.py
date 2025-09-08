#!/usr/bin/env python3
"""
Setup script for Book File Organizer

Installs required dependencies and sets up the application.
"""
import subprocess
import sys
import os

def install_requirements():
    """Install required Python packages."""
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", "requirements.txt"
        ])
        print("✓ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to install dependencies: {e}")
        return False

def check_tkinter():
    """Check if tkinter is available."""
    try:
        import tkinter
        print("✓ tkinter is available")
        return True
    except ImportError:
        print("✗ tkinter is not available")
        print("  On Ubuntu/Debian: sudo apt-get install python3-tk")
        print("  On CentOS/RHEL: sudo yum install tkinter") 
        print("  On macOS: tkinter should be included with Python")
        return False

def main():
    print("Book File Organizer Setup")
    print("========================")
    
    print("Checking tkinter availability...")
    if not check_tkinter():
        print("\nPlease install tkinter first, then run setup again.")
        sys.exit(1)
    
    if not os.path.exists("requirements.txt"):
        print("✗ requirements.txt not found")
        sys.exit(1)
    
    print("\nInstalling Python dependencies...")
    if not install_requirements():
        sys.exit(1)
    
    print("\n✓ Setup complete!")
    print("\nTo start the application, run:")
    print("  python3 run.py")
    print("or")
    print("  python3 book_organizer.py")

if __name__ == "__main__":
    main()