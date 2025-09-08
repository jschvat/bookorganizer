# Installation Guide

## Prerequisites

### 1. Install tkinter (Required for GUI)

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install python3-tk
```

**CentOS/RHEL/Fedora:**
```bash
sudo yum install tkinter
# or on newer versions:
sudo dnf install python3-tkinter
```

**macOS:**
tkinter should be included with Python. If not:
```bash
brew install python-tk
```

**Windows:**
tkinter is included with the official Python installer from python.org.

### 2. Install Python Dependencies

After tkinter is installed, run:
```bash
python3 setup.py
```

Or manually:
```bash
pip install -r requirements.txt
```

## Alternative: Manual Installation

If you prefer to install dependencies manually:

```bash
# Required for SSH/SFTP support
pip install paramiko

# Required for SMB/CIFS support  
pip install pysmb
```

## Running the Application

### Method 1: Using the launcher (recommended)
```bash
python3 run.py
```

### Method 2: Direct execution
```bash
python3 book_organizer.py
```

### Method 3: Testing basic functionality
```bash
python3 test_basic.py
```

## Troubleshooting

### tkinter not found
- **Linux**: Install `python3-tk` package using your distribution's package manager
- **macOS**: Use Homebrew or install Python from python.org
- **Windows**: Reinstall Python from python.org with "tcl/tk and IDLE" option checked

### Permission errors
- Make sure you have write permissions in the directory
- Run with appropriate user permissions

### Network connection issues
- Check firewall settings for FTP (port 21), SSH (port 22), SMB (port 445)
- Verify credentials and network connectivity
- Test connections using the "Test Connection" button in the GUI

### Missing SMB/SSH support
These are optional. The application will work with local files even without these dependencies.

## Feature Availability

| Feature | Requires |
|---------|----------|
| Basic file organization | Python 3.7+ |
| GUI Interface | tkinter |
| SSH/SFTP support | paramiko |
| SMB/CIFS support | pysmb |
| Local file system | Built-in (always available) |

## Quick Start (Local Files Only)

If you just want to test with local files:

1. Install tkinter (see above)
2. Run: `python3 book_organizer.py`
3. Choose "Local" connection type
4. Select source and destination folders
5. Click "Start Organization"

The application will work perfectly for organizing local ebook collections without any additional dependencies.