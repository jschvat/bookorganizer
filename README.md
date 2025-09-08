# Book File Organizer

A Python GUI application for automatically organizing ebook collections across local and remote file systems. The application categorizes books into structured folders based on content analysis and maintains SHA checksums to prevent duplicates.

## Features

### File System Support
- **Local File System**: Direct access to local drives
- **SMB/CIFS**: Windows file shares and network drives
- **FTP**: File Transfer Protocol servers
- **SSH/SFTP**: Secure file transfer over SSH

### Book Organization
- **Enhanced Automatic Categorization**: Intelligently sorts books into detailed categories:
  - **Fiction**: Science Fiction, Fantasy, Mystery, Thriller, Horror, Romance, Historical Fiction, Literary Fiction, Young Adult, Children's Books, Adventure, Western, Drama
  - **Non-Fiction**: Biography, History, Science, Self-Help, Philosophy, Religion & Spirituality, Travel, True Crime, Politics, Social Issues, Health & Fitness, Parenting, Cooking, Nature
  - **Programming**: Python, Java, C++, JavaScript, Machine Learning, Web Development, Game Development, etc.
  - **Reference**: Dictionaries, Encyclopedias, Manuals, Textbooks
  - **Mathematics, Science, Business, Design** with detailed subcategories
- **Online Lookup Fallback**: When local categorization fails, automatically looks up books online using:
  - Google Books API
  - OpenLibrary API
- **Smart Folder Creation**: Automatically creates hierarchical folder structures
- **Enhanced Conflict Resolution**: Interactive prompts with book information and online suggestions

### Duplicate Detection
- **SHA256 Checksums**: Uses cryptographic hashes to identify duplicates
- **Persistent Lookup**: Maintains a sorted database of file checksums
- **Conflict Handling**: Options to skip, overwrite, or rename duplicate files

### Supported File Formats
- PDF, EPUB, MOBI, AZW, AZW3
- CHM (Compiled HTML Help)
- HTML, HTM
- TXT, RTF, DOC, DOCX
- DJVU, FB2

## Installation

### Prerequisites
- Python 3.7 or higher
- tkinter (usually included with Python)

### Required Dependencies
Install the required packages:

```bash
pip install -r requirements.txt
```

### Manual Installation of Dependencies
If you prefer to install manually:

```bash
pip install paramiko pysmb
```

Note: `tkinter` is typically included with Python installations. If missing, install it via your system package manager:

- **Ubuntu/Debian**: `sudo apt-get install python3-tk`
- **CentOS/RHEL**: `sudo yum install tkinter`
- **macOS**: Usually included with Python
- **Windows**: Included with official Python installer

## Usage

### GUI Application
```bash
python3 book_organizer.py
```

**New Remote Directory Browser:**
- When connected to SMB, FTP, or SSH, clicking "Browse" shows a custom directory browser
- Navigate through the remote file system with a familiar Windows Explorer-like interface
- Features include:
  - Double-click folders to navigate (or press Enter)
  - Parent directory navigation with ".." entries  
  - Quick shortcuts to root and home directories
  - File size display and type indicators
  - Keyboard shortcuts (Ctrl+G for "Go to Path", F5 to refresh, Esc to cancel)
  - Connection status display

### Command Line Interface
```bash
# Scan directory to preview ebook files:
python3 organize_cli.py /path/to/books --scan-only

# Test run (shows what would be done):
python3 organize_cli.py /path/to/books /path/to/organized --dry-run

# Actual organization with online lookup:
python3 organize_cli.py /path/to/books /path/to/organized

# Fast mode (no online lookup):  
python3 organize_cli.py /path/to/books /path/to/organized --no-online-lookup

# Move files instead of copy:
python3 organize_cli.py /path/to/books /path/to/organized --move

# Get help:
python3 organize_cli.py --help
```

### Basic Workflow

1. **Connect to File System**
   - Choose connection type (Local, SMB, FTP, or SSH)
   - Enter connection details if using remote systems
   - Test and establish connection

2. **Configure Organization**
   - Set source directory (where books are currently located)
   - Set destination directory (where organized books should go)
   - Choose options (recursive processing, move vs copy, etc.)

3. **Run Organization**
   - Click "Start Organization" to begin processing
   - Resolve any conflicts through interactive dialogs
   - Monitor progress in the log area

### Connection Configuration

#### Local File System
No additional configuration needed.

#### SMB/CIFS (Windows Shares)
- **Host**: IP address or hostname of the server
- **Port**: Usually 445 (default)
- **Username**: Domain user account
- **Password**: Account password
- **Share**: Share name (e.g., "Documents", "Books")

#### FTP
- **Host**: FTP server address
- **Port**: Usually 21 (default)
- **Username**: FTP account username
- **Password**: FTP account password

#### SSH/SFTP
- **Host**: SSH server address
- **Port**: Usually 22 (default)
- **Username**: SSH account username
- **Password**: SSH account password

### Category System

The application uses a hierarchical categorization system:

```
Fiction/
├── Science Fiction/
├── Fantasy/
├── Mystery/
├── Thriller/
├── Horror/
├── Romance/
└── ...

Non-Fiction/
├── Biography/
├── History/
├── Science/
├── Self-Help/
├── Philosophy/
├── True Crime/
└── ...

Programming/
├── Python/
├── JavaScript/
├── Java/
├── C++/
├── Machine Learning & AI/
├── Web Development/
└── ...

Reference/
├── Dictionaries/
├── Encyclopedias/
├── Manuals/
└── Textbooks/
```

Categories are automatically assigned based on filename analysis and keyword matching. You can customize categories through the Settings tab.

### Duplicate Detection

The application maintains a checksum database (`file_checksums.json`) that stores:
- SHA256 hash of each processed file
- File path and metadata
- Processing timestamp

When a duplicate is detected, you can choose to:
- Skip the duplicate file
- Process it anyway (useful for different editions)
- Cancel the entire operation

## File Structure

```
BookOrganizer/
├── book_organizer.py      # Main GUI application
├── file_handlers.py       # File system abstraction layer
├── categorizer.py         # Book categorization logic
├── duplicate_detector.py  # SHA checksum duplicate detection
├── config.py              # Configuration management
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── categories.json        # Category definitions (auto-generated)
├── file_checksums.json   # Checksum database (auto-generated)
├── config.json           # User settings (auto-generated)
└── book_organizer.log    # Application log file
```

## Configuration Files

### categories.json
Contains the category hierarchy and keyword mappings. You can edit this file to add custom categories or modify keyword associations.

### file_checksums.json
Database of file checksums for duplicate detection. This file grows as you process more books and helps prevent duplicate organization.

### config.json
Stores user preferences, connection settings, and application state. Automatically managed by the application.

## Advanced Features

### Custom Categories
You can add custom categories by editing the `categories.json` file or through the GUI settings panel (future feature).

### Batch Processing
The application can process thousands of files in a single operation, with progress tracking and the ability to pause/resume operations.

### Network Reliability
For remote connections, the application includes retry logic and connection validation to handle network interruptions gracefully.

## Troubleshooting

### Common Issues

1. **Connection Failures**
   - Verify network connectivity
   - Check firewall settings
   - Validate credentials
   - Ensure required ports are open

2. **Permission Errors**
   - Run with appropriate user permissions
   - Check file/directory access rights
   - Verify write permissions on destination

3. **Missing Dependencies**
   - Install required packages: `pip install -r requirements.txt`
   - For SMB: Ensure `pysmb` is properly installed
   - For SSH: Ensure `paramiko` is properly installed

### Log Files
Check `book_organizer.log` for detailed error messages and processing information.

## Contributing

Feel free to contribute improvements:
1. Add new file format support
2. Improve categorization algorithms
3. Add new file system handlers
4. Enhance the GUI interface
5. Add internationalization support

## License

This project is released under the MIT License - see the LICENSE file for details.

## Safety Notes

- **Always backup your files** before running organization operations
- **Test with a small subset** of files before processing large collections
- **Use copy mode** instead of move mode when first testing
- The application creates checksums and logs to help track changes and prevent data loss