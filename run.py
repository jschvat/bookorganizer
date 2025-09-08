#!/usr/bin/env python3
"""
Book File Organizer Launcher

Simple launcher script that checks dependencies and starts the application.
"""
import sys
import importlib
import subprocess

def check_dependencies():
    """Check if required dependencies are installed."""
    dependencies = [
        ('tkinter', 'tkinter', 'GUI framework (usually included with Python)'),
        ('paramiko', 'paramiko', 'SSH/SFTP support'),
        ('smb', 'smb.SMBConnection', 'SMB/CIFS support')
    ]
    
    missing = []
    optional_missing = []
    
    for name, module_path, description in dependencies:
        try:
            importlib.import_module(module_path)
            print(f"✓ {name} is available - {description}")
        except ImportError:
            if name == 'tkinter':
                missing.append((name, description))
                print(f"✗ {name} is missing - {description}")
            else:
                optional_missing.append((name, description))
                print(f"⚠ {name} is missing - {description} (optional)")
    
    if missing:
        print(f"\nCritical dependencies missing:")
        for name, desc in missing:
            print(f"  - {name}: {desc}")
        if 'tkinter' in [name for name, _ in missing]:
            print("  To install tkinter:")
            print("    Ubuntu/Debian: sudo apt-get install python3-tk")
            print("    CentOS/RHEL: sudo yum install tkinter")
        return False
    
    if optional_missing:
        print(f"\nOptional dependencies missing (some features may not work):")
        for name, desc in optional_missing:
            print(f"  - {name}: {desc}")
        print("  Install with: pip install -r requirements.txt")
        print("  Note: You can still use local file system without these.")
    
    print("\n✓ Core dependencies are available")
    return True

def main():
    print("Book File Organizer")
    print("==================")
    
    if not check_dependencies():
        sys.exit(1)
    
    print("\nStarting application...")
    
    try:
        from book_organizer import main as app_main
        app_main()
    except Exception as e:
        print(f"Error starting application: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()