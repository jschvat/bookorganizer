# Book File Organizer - Changelog

## Version 2.0 - Enhanced Categorization & Online Lookup

### 🎯 **Major New Features**

#### Enhanced Fiction & Non-Fiction Categorization
- **Fiction Categories**: Science Fiction, Fantasy, Mystery, Thriller, Horror, Romance, Historical Fiction, Literary Fiction, Young Adult, Children's Books, Adventure, Western, Drama
- **Non-Fiction Categories**: Biography, History, Science, Self-Help, Philosophy, Religion & Spirituality, Travel, True Crime, Politics, Social Issues, Health & Fitness, Parenting, Cooking, Nature
- **Reference Categories**: Dictionaries, Encyclopedias, Manuals, Textbooks

#### Online Lookup System
- **Automatic Fallback**: When local categorization fails, automatically searches online
- **Multiple APIs**: 
  - Google Books API for comprehensive book information
  - OpenLibrary API as backup source
- **Smart Rate Limiting**: Respects API limits with built-in delays
- **Rich Book Information**: Title, authors, publisher, ISBN, description, categories

#### Enhanced GUI Experience
- **Enhanced Category Dialog**: Shows book information from online sources
- **Tabbed Interface**: Separate tabs for categories and detailed book information
- **Online Lookup Button**: Manual trigger for additional searches
- **Confidence Indicators**: Shows accuracy of online matches

#### CLI Improvements
- **Online Lookup Support**: `--no-online-lookup` flag to disable for faster processing
- **Enhanced Output**: Shows online book information when found
- **Better Performance**: Configurable online lookup for batch processing

### 🔧 **Technical Improvements**

#### Improved Categorization Algorithm
- **Word Boundary Matching**: Prevents false positives (e.g., "r" in "Herbert" no longer matches R programming)
- **Multi-word Phrase Scoring**: Better recognition of complex phrases
- **Weighted Scoring**: Higher scores for more specific matches

#### Better Error Handling
- **Graceful Degradation**: System works even if online services are unavailable
- **Optional Dependencies**: Continues functioning with missing libraries
- **Connection Timeouts**: Proper handling of slow network conditions

#### Enhanced Configuration
- **Online Lookup Settings**: Enable/disable online features
- **API Rate Limiting**: Configurable request intervals
- **Caching**: Future-ready for local book database caching

### 📁 **New File Structure**
```
BookOrganizer/
├── book_organizer.py          # Main GUI application
├── organize_cli.py            # CLI version
├── online_lookup.py           # NEW: Online book lookup system
├── file_handlers.py           # Multi-protocol file handlers
├── categorizer.py             # Enhanced categorization engine
├── duplicate_detector.py      # SHA checksum system
├── config.py                 # Configuration management
├── requirements.txt          # Updated with requests library
├── CHANGELOG.md              # NEW: This file
└── ...
```

### 🎨 **Example Organization Results**

**Before (v1.0):**
```
Books/
├── Programming/
│   └── Python/
└── Literature/
    └── Fiction/
```

**After (v2.0):**
```
Books/
├── Fiction/
│   ├── Science Fiction/
│   ├── Fantasy/
│   ├── Mystery/
│   └── Horror/
├── Non-Fiction/
│   ├── Biography/
│   ├── History/
│   └── True Crime/
├── Programming/
│   ├── Python/
│   ├── Machine Learning & AI/
│   └── Web Development/
└── Reference/
    ├── Manuals/
    └── Textbooks/
```

### 🚀 **Usage Examples**

**CLI with Online Lookup:**
```bash
# Organize with online lookup (default)
python3 organize_cli.py ~/Downloads/Books ~/Organized/Books

# Fast local-only mode
python3 organize_cli.py ~/Downloads/Books ~/Organized/Books --no-online-lookup

# Test what would happen
python3 organize_cli.py ~/Downloads/Books ~/Organized/Books --dry-run
```

**Enhanced GUI Features:**
- Select unknown books → Enhanced category dialog appears
- View book information from Google Books/OpenLibrary
- Manual online lookup for difficult categorizations
- See confidence scores for online matches

### 📊 **Performance Impact**

**Local Categorization**: Same speed as v1.0
**With Online Lookup**: 1-2 seconds per unknown book (respects API limits)
**Batch Processing**: Processes known books at full speed, only queries unknown books online

### ⚙️ **Requirements**

**New Dependencies:**
- `requests>=2.25.0` - For online API calls

**Existing Dependencies:**
- `paramiko>=2.9.0` - SSH/SFTP support (optional)
- `pysmb>=1.2.7` - SMB/CIFS support (optional)

### 🔄 **Migration from v1.0**

1. Install new requirements: `python3 setup.py`
2. Existing configuration files are automatically compatible
3. Existing checksum databases work unchanged
4. Category files are automatically enhanced

### 🐛 **Bug Fixes**

- Fixed R programming language false positives
- Improved word boundary detection
- Better handling of special characters in filenames
- Enhanced error messages for network issues

### 🔮 **Future Roadmap**

- **Metadata Extraction**: Direct PDF/EPUB metadata reading
- **Local Book Database**: Cache online results for offline use
- **Custom Category Rules**: User-defined categorization patterns
- **Batch Online Processing**: Efficient bulk lookup operations

---

## Version 1.0 - Initial Release

### Core Features
- Multi-protocol file system support (Local, SMB, FTP, SSH)
- Basic categorization system
- SHA256 duplicate detection
- GUI and CLI interfaces
- Configuration persistence