#!/usr/bin/env python3
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext, simpledialog
import os
import threading
from pathlib import Path
import logging
from datetime import datetime
import json

from file_handlers import LocalFileHandler, SMBFileHandler, FTPFileHandler, SSHFileHandler
from categorizer import BookCategorizer
from duplicate_detector import DuplicateDetector
from config import ConfigManager


class BookOrganizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Book File Organizer")
        
        self.config = ConfigManager()
        window_size = self.config.get('ui.window_size', '900x700')
        self.root.geometry(window_size)
        
        self.file_handler = None
        # Initialize with source directory if available
        initial_source = self.config.get('paths.last_source', '')
        self.categorizer = BookCategorizer(source_directory=initial_source)
        self.duplicate_detector = DuplicateDetector(source_directory=initial_source)
        
        self.setup_logging()
        self.load_settings()
        self.create_menu()
        self.create_widgets()
        
        
    def setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('book_organizer.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def create_menu(self):
        """Create the application menu bar."""
        self.menubar = tk.Menu(self.root)
        self.root.config(menu=self.menubar)
        
        # File menu
        file_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="New Organization Session", command=self.new_session)
        file_menu.add_separator()
        file_menu.add_command(label="Import Categories...", command=self.import_categories)
        file_menu.add_command(label="Export Categories...", command=self.export_categories)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        # Tools menu
        tools_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label="Tools", menu=tools_menu)
        tools_menu.add_command(label="Clear Learning Data", command=self.clear_learning_data)
        tools_menu.add_command(label="Reset Categories to Default", command=self.reset_categories)
        tools_menu.add_separator()
        tools_menu.add_command(label="View Log File", command=self.view_log_file)
        
        # Help menu
        help_menu = tk.Menu(self.menubar, tearoff=0)
        self.menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="User Guide", command=self.show_user_guide)
        help_menu.add_command(label="Categorization Algorithm", command=self.show_algorithm_info)
        help_menu.add_separator()
        help_menu.add_command(label="About", command=self.show_about)
    
    def new_session(self):
        """Start a new organization session."""
        self.source_path.set("")
        self.dest_path.set("")
        self.log_message("Started new organization session")
    
    def import_categories(self):
        """Import categories from a file."""
        filename = filedialog.askopenfilename(
            title="Import Categories",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    imported_categories = json.load(f)
                
                # Validate format
                if not isinstance(imported_categories, dict):
                    raise ValueError("Invalid categories format")
                
                # Merge with existing categories
                current_categories = self.categorizer.get_categories()
                for main_cat, subcats in imported_categories.items():
                    if main_cat not in current_categories:
                        current_categories[main_cat] = {}
                    for sub_cat, keywords in subcats.items():
                        current_categories[main_cat][sub_cat] = keywords
                
                self.categorizer.save_categories()
                messagebox.showinfo("Success", f"Categories imported from {filename}")
                self.log_message(f"Categories imported from {filename}")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to import categories: {str(e)}")
    
    def export_categories(self):
        """Export categories to a file."""
        filename = filedialog.asksaveasfilename(
            title="Export Categories",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            try:
                categories = self.categorizer.get_categories()
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(categories, f, indent=2, ensure_ascii=False)
                messagebox.showinfo("Success", f"Categories exported to {filename}")
                self.log_message(f"Categories exported to {filename}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export categories: {str(e)}")
    
    def clear_learning_data(self):
        """Clear all learning data."""
        result = messagebox.askyesno(
            "Confirm Clear Learning Data",
            "This will clear all user corrections and learned keywords.\n\n"
            "The system will revert to default categorization behavior.\n\n"
            "Continue?"
        )
        if result:
            try:
                # Clear user corrections
                self.categorizer.user_corrections.clear()
                self.categorizer._save_user_corrections()
                
                messagebox.showinfo("Success", "Learning data cleared successfully")
                self.log_message("Learning data cleared")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to clear learning data: {str(e)}")
    
    def reset_categories(self):
        """Reset categories to default."""
        result = messagebox.askyesno(
            "Confirm Reset Categories",
            "This will reset all categories to the default set.\n\n"
            "Any custom categories you've created will be lost.\n\n"
            "Continue?"
        )
        if result:
            try:
                # Reset to default categories
                self.categorizer.categories = self.categorizer._get_default_categories()
                self.categorizer.save_categories()
                
                messagebox.showinfo("Success", "Categories reset to default")
                self.log_message("Categories reset to default")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to reset categories: {str(e)}")
    
    def view_log_file(self):
        """Open the log file in system default viewer."""
        import subprocess
        import sys
        
        log_file = "book_organizer.log"
        if os.path.exists(log_file):
            try:
                if sys.platform == "win32":
                    os.startfile(log_file)
                elif sys.platform == "darwin":
                    subprocess.call(["open", log_file])
                else:
                    subprocess.call(["xdg-open", log_file])
            except Exception as e:
                messagebox.showerror("Error", f"Could not open log file: {str(e)}")
        else:
            messagebox.showwarning("Not Found", "Log file not found")
    
    def show_user_guide(self):
        """Show user guide dialog."""
        guide_dialog = tk.Toplevel(self.root)
        guide_dialog.title("User Guide")
        guide_dialog.geometry("700x500")
        guide_dialog.transient(self.root)
        
        # Create scrolled text widget
        text_frame = ttk.Frame(guide_dialog)
        text_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        text_widget = scrolledtext.ScrolledText(text_frame, wrap=tk.WORD, font=('TkDefaultFont', 10))
        text_widget.pack(fill='both', expand=True)
        
        guide_text = """BOOK ORGANIZER USER GUIDE

GETTING STARTED:
1. Select connection type (Local, SMB, FTP, or SSH)
2. Configure connection settings if using remote systems
3. Set source directory (where your books are currently)
4. Set destination directory (where organized books should go)

ORGANIZATION MODES:
• Start Organization: Automatic organization with current settings
• Review & Organize: Preview and edit categorizations before organizing
• Scan: Preview files without organizing

REVIEW & ORGANIZE FEATURES:
• Sort by clicking column headers (Filename, Category, Confidence)
• Edit categories using the dropdown
• Create new categories with the "New Category" button
• System learns from your corrections automatically

KEYBOARD SHORTCUTS (Review Dialog):
• F1: Sort by filename
• F2: Sort by category
• F3: Sort by confidence
• Ctrl+Enter: Apply category change (in New Category dialog)
• Escape: Cancel dialog

ADVANCED FEATURES:
• Reset Files: Move all files back to source directory
• Hidden config files stored in source directory
• SHA checksum duplicate detection
• Online lookup fallback for unknown books
• Machine learning from user corrections

TIPS:
• Use "Review & Organize" for better control
• Create custom categories for your collection
• System improves accuracy over time
• Always test with a small subset first
"""
        
        text_widget.insert('1.0', guide_text)
        text_widget.config(state='disabled')
        
        ttk.Button(guide_dialog, text="Close", command=guide_dialog.destroy).pack(pady=10)
    
    def show_algorithm_info(self):
        """Show detailed information about the categorization algorithm."""
        algo_dialog = tk.Toplevel(self.root)
        algo_dialog.title("Categorization Learning Algorithm")
        algo_dialog.geometry("800x600")
        algo_dialog.transient(self.root)
        
        # Create scrolled text widget
        text_frame = ttk.Frame(algo_dialog)
        text_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        text_widget = scrolledtext.ScrolledText(text_frame, wrap=tk.WORD, font=('TkDefaultFont', 10))
        text_widget.pack(fill='both', expand=True)
        
        algorithm_text = """CATEGORIZATION LEARNING ALGORITHM

OVERVIEW:
The Book Organizer uses a multi-layered intelligent categorization system that learns from user corrections to improve accuracy over time.

ALGORITHM COMPONENTS:

1. USER CORRECTION PRIORITY (Highest Priority)
   • Exact filename matches from user corrections
   • Stored in hidden .categories_corrections.json file
   • 100% accuracy for previously corrected files
   • Takes precedence over all other classification methods

2. NEGATIVE KEYWORD FILTERING
   • Prevents common misclassification patterns
   • Medical/veterinary books won't be classified as programming
   • Configurable exclusion rules for specific categories
   • Applied before scoring to avoid false positives

3. ENHANCED KEYWORD MATCHING
   • Multi-word phrase matching (higher weight)
   • Single word matching with word boundaries
   • Partial phrase matching with 70% threshold
   • Context-aware scoring system

4. SCORING ALGORITHM:
   a) Exact multi-word phrase: +5 points per word
   b) Single word exact match: +3 to N points (based on word length)
   c) Partial phrase match: +2 points per matching word (if ≥70% match)
   d) Minimum threshold: 3 points required for classification

5. MACHINE LEARNING FEATURES:
   • Keyword extraction from user corrections
   • Automatic category expansion based on corrections
   • Pattern recognition from filename structures
   • Continuous improvement through usage

6. ONLINE LOOKUP FALLBACK:
   • Google Books API integration
   • OpenLibrary API integration
   • Metadata-based categorization for unknown files
   • Rate limiting and error handling

LEARNING PROCESS:
1. User corrects a categorization
2. System stores exact filename → category mapping
3. System extracts meaningful keywords from filename
4. Keywords are added to the target category
5. Improved matching for similar files in future

KEYWORD EXTRACTION RULES:
• Extracts words ≥3 characters
• Filters common words (the, and, for, with, pdf, epub, etc.)
• Focuses on meaningful descriptive terms
• Avoids over-fitting to file extensions

CONFIDENCE CALCULATION:
• Based on matching score vs. threshold
• Higher scores = higher confidence
• Displayed as percentage in Review dialog
• Helps identify uncertain classifications

CONTINUOUS IMPROVEMENT:
The system becomes more accurate over time as it learns from your corrections, building a personalized classification model for your specific book collection.

TECHNICAL IMPLEMENTATION:
• Written in Python with pattern matching
• JSON-based persistent storage
• Thread-safe operations
• Error handling and fallback mechanisms
• Compatible with multiple file systems (Local, SMB, FTP, SSH)
"""
        
        text_widget.insert('1.0', algorithm_text)
        text_widget.config(state='disabled')
        
        ttk.Button(algo_dialog, text="Close", command=algo_dialog.destroy).pack(pady=10)
    
    def show_about(self):
        """Show about dialog."""
        about_dialog = tk.Toplevel(self.root)
        about_dialog.title("About Book Organizer")
        about_dialog.geometry("500x400")
        about_dialog.transient(self.root)
        about_dialog.resizable(False, False)
        
        # Center the dialog
        about_dialog.geometry("+%d+%d" % (
            self.root.winfo_rootx() + (self.root.winfo_width() // 2) - 250,
            self.root.winfo_rooty() + (self.root.winfo_height() // 2) - 200
        ))
        
        main_frame = ttk.Frame(about_dialog)
        main_frame.pack(fill='both', expand=True, padx=30, pady=30)
        
        # Application name and version
        title_label = ttk.Label(main_frame, text="Book File Organizer", 
                               font=('TkDefaultFont', 16, 'bold'))
        title_label.pack(pady=(0, 5))
        
        version_label = ttk.Label(main_frame, text="Version 2.0", 
                                 font=('TkDefaultFont', 12))
        version_label.pack(pady=(0, 20))
        
        # Description
        description = """A Python GUI application for automatically organizing ebook collections across local and remote file systems.

Features:
• Multi-protocol support (Local, SMB, FTP, SSH)
• Intelligent categorization with machine learning
• Semi-automatic review and correction system
• SHA256-based duplicate detection
• Custom category creation
• Hidden config files in source directory
• Reset functionality for easy reorganization

The application learns from your corrections to improve categorization accuracy over time, making it a truly personalized book organization solution."""
        
        desc_label = ttk.Label(main_frame, text=description, 
                              font=('TkDefaultFont', 10), 
                              justify='left', wraplength=440)
        desc_label.pack(pady=(0, 20))
        
        # Copyright and credits
        copyright_label = ttk.Label(main_frame, text="© 2024 Book Organizer Project", 
                                   font=('TkDefaultFont', 9))
        copyright_label.pack(pady=(0, 5))
        
        credits_label = ttk.Label(main_frame, text="Built with Python, Tkinter, and AI assistance", 
                                 font=('TkDefaultFont', 9), foreground='gray')
        credits_label.pack(pady=(0, 20))
        
        # Close button
        ttk.Button(main_frame, text="Close", command=about_dialog.destroy).pack()
        
    def load_settings(self):
        org_settings = self.config.get_organization_settings()
        
        last_paths = self.config.get('paths', {})
        self.last_source = last_paths.get('last_source', '')
        self.last_destination = last_paths.get('last_destination', '')
        
        self.default_recursive = org_settings.get('recursive', True)
        self.default_move_files = org_settings.get('move_files', True)
        self.default_create_structure = org_settings.get('create_structure', True)
        
    def save_settings(self):
        settings = {
            'recursive': self.recursive_var.get(),
            'move_files': self.move_files_var.get(),
            'create_structure': self.create_structure_var.get()
        }
        self.config.update_organization_settings(settings)
        
        if hasattr(self, 'source_path') and hasattr(self, 'dest_path'):
            self.config.update_paths(
                source=self.source_path.get(),
                destination=self.dest_path.get()
            )
        
    def create_widgets(self):
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        self.create_connection_tab(notebook)
        self.create_organizer_tab(notebook)
        self.create_settings_tab(notebook)
        self.create_log_tab(notebook)
        
        # Initialize local file handler for default local mode
        if self.conn_type.get() == "local":
            self.file_handler = LocalFileHandler()
        
    def create_connection_tab(self, notebook):
        conn_frame = ttk.Frame(notebook)
        notebook.add(conn_frame, text="Connection")
        
        ttk.Label(conn_frame, text="Connection Type:").grid(row=0, column=0, sticky='w', padx=5, pady=5)
        
        self.conn_type = tk.StringVar(value="local")
        conn_types = [("Local", "local"), ("SMB/CIFS", "smb"), ("FTP", "ftp"), ("SSH/SFTP", "ssh")]
        
        for i, (text, value) in enumerate(conn_types):
            ttk.Radiobutton(conn_frame, text=text, variable=self.conn_type, 
                          value=value, command=self.on_connection_type_change).grid(
                          row=0, column=i+1, padx=5, pady=5)
        
        self.conn_frame = ttk.LabelFrame(conn_frame, text="Connection Settings")
        self.conn_frame.grid(row=1, column=0, columnspan=5, sticky='ew', padx=5, pady=5)
        conn_frame.columnconfigure(0, weight=1)
        
        self.create_connection_fields()
        
        ttk.Button(conn_frame, text="Test Connection", 
                  command=self.test_connection).grid(row=2, column=0, pady=10)
        ttk.Button(conn_frame, text="Connect", 
                  command=self.connect).grid(row=2, column=1, pady=10)
        
    def create_connection_fields(self):
        for widget in self.conn_frame.winfo_children():
            widget.destroy()
            
        conn_type = self.conn_type.get()
        
        if conn_type == "local":
            ttk.Label(self.conn_frame, text="Local file system - no additional configuration needed").pack(pady=10)
        else:
            row = 0
            
            ttk.Label(self.conn_frame, text="Host:").grid(row=row, column=0, sticky='w', padx=5, pady=2)
            self.host_entry = ttk.Entry(self.conn_frame, width=30)
            self.host_entry.grid(row=row, column=1, padx=5, pady=2)
            
            row += 1
            ttk.Label(self.conn_frame, text="Port:").grid(row=row, column=0, sticky='w', padx=5, pady=2)
            self.port_entry = ttk.Entry(self.conn_frame, width=10)
            self.port_entry.grid(row=row, column=1, sticky='w', padx=5, pady=2)
            
            if conn_type == "ftp":
                self.port_entry.insert(0, "21")
            elif conn_type == "ssh":
                self.port_entry.insert(0, "22")
            elif conn_type == "smb":
                self.port_entry.insert(0, "445")
            
            row += 1
            ttk.Label(self.conn_frame, text="Username:").grid(row=row, column=0, sticky='w', padx=5, pady=2)
            self.username_entry = ttk.Entry(self.conn_frame, width=30)
            self.username_entry.grid(row=row, column=1, padx=5, pady=2)
            
            row += 1
            ttk.Label(self.conn_frame, text="Password:").grid(row=row, column=0, sticky='w', padx=5, pady=2)
            self.password_entry = ttk.Entry(self.conn_frame, show="*", width=30)
            self.password_entry.grid(row=row, column=1, padx=5, pady=2)
            
            if conn_type == "smb":
                row += 1
                ttk.Label(self.conn_frame, text="Share:").grid(row=row, column=0, sticky='w', padx=5, pady=2)
                self.share_entry = ttk.Entry(self.conn_frame, width=30)
                self.share_entry.grid(row=row, column=1, padx=5, pady=2)
                
    def create_organizer_tab(self, notebook):
        org_frame = ttk.Frame(notebook)
        notebook.add(org_frame, text="Organizer")
        
        source_frame = ttk.LabelFrame(org_frame, text="Source Directory")
        source_frame.pack(fill='x', padx=5, pady=5)
        
        self.source_path = tk.StringVar(value=self.last_source)
        self.source_path.trace('w', self._on_source_path_changed)
        source_entry = ttk.Entry(source_frame, textvariable=self.source_path, width=50)
        source_entry.pack(side='left', padx=5, pady=5, fill='x', expand=True)
        
        source_buttons = ttk.Frame(source_frame)
        source_buttons.pack(side='right', padx=5, pady=5)
        
        ttk.Button(source_buttons, text="Browse", command=self.browse_source).pack(side='left', padx=2)
        ttk.Button(source_buttons, text="Scan", command=self.scan_source_directory).pack(side='left', padx=2)
        
        dest_frame = ttk.LabelFrame(org_frame, text="Destination Directory")
        dest_frame.pack(fill='x', padx=5, pady=5)
        
        self.dest_path = tk.StringVar(value=self.last_destination)
        ttk.Entry(dest_frame, textvariable=self.dest_path, width=60).pack(side='left', padx=5, pady=5)
        ttk.Button(dest_frame, text="Browse", command=self.browse_dest).pack(side='right', padx=5, pady=5)
        
        options_frame = ttk.LabelFrame(org_frame, text="Options")
        options_frame.pack(fill='x', padx=5, pady=5)
        
        self.recursive_var = tk.BooleanVar(value=self.default_recursive)
        ttk.Checkbutton(options_frame, text="Process subdirectories recursively", 
                       variable=self.recursive_var, command=self.save_settings).pack(anchor='w', padx=5, pady=2)
        
        self.move_files_var = tk.BooleanVar(value=self.default_move_files)
        ttk.Checkbutton(options_frame, text="Move files (uncheck to copy)", 
                       variable=self.move_files_var, command=self.save_settings).pack(anchor='w', padx=5, pady=2)
        
        self.create_structure_var = tk.BooleanVar(value=self.default_create_structure)
        ttk.Checkbutton(options_frame, text="Auto-create folder structure", 
                       variable=self.create_structure_var, command=self.save_settings).pack(anchor='w', padx=5, pady=2)
        
        control_frame = ttk.Frame(org_frame)
        control_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Button(control_frame, text="Start Organization", 
                  command=self.start_organization).pack(side='left', padx=5)
        ttk.Button(control_frame, text="Review & Organize", 
                  command=self.review_and_organize).pack(side='left', padx=5)
        ttk.Button(control_frame, text="Stop", 
                  command=self.stop_organization).pack(side='left', padx=5)
        ttk.Button(control_frame, text="Reset Files", 
                  command=self.reset_organization).pack(side='left', padx=5)
        
        self.progress_frame = ttk.LabelFrame(org_frame, text="Progress")
        self.progress_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(self.progress_frame, variable=self.progress_var)
        self.progress_bar.pack(fill='x', padx=5, pady=5)
        
        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(self.progress_frame, textvariable=self.status_var).pack(pady=2)
        
        self.file_list = scrolledtext.ScrolledText(self.progress_frame, height=10)
        self.file_list.pack(fill='both', expand=True, padx=5, pady=5)
        
    def create_settings_tab(self, notebook):
        """Create the settings tab with configuration options."""
        
        # Settings tab frame
        settings_frame = ttk.Frame(notebook)
        notebook.add(settings_frame, text="Settings")
        
        # Categories tab
        categories_frame = ttk.Frame(notebook)
        notebook.add(categories_frame, text="Categories")
        self.create_categories_tab(categories_frame)
        
        # Create main scrollable frame for settings
        main_canvas = tk.Canvas(settings_frame)
        scrollbar = ttk.Scrollbar(settings_frame, orient="vertical", command=main_canvas.yview)
        scrollable_frame = ttk.Frame(main_canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: main_canvas.configure(scrollregion=main_canvas.bbox("all"))
        )
        
        main_canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        main_canvas.configure(yscrollcommand=scrollbar.set)
        
        main_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Title
        title_frame = ttk.Frame(scrollable_frame)
        title_frame.pack(fill='x', padx=20, pady=20)
        ttk.Label(title_frame, text="Application Settings", 
                 font=('TkDefaultFont', 16, 'bold')).pack(anchor='w')
        
        # File Handling Settings
        self.create_file_handling_settings(scrollable_frame)
        
        # Duplicate Detection Settings  
        self.create_duplicate_detection_settings(scrollable_frame)
        
        # Configuration Settings
        self.create_config_settings(scrollable_frame)
        
        # Performance Settings
        self.create_performance_settings(scrollable_frame)
        
        # Apply/Save buttons
        self.create_settings_buttons(scrollable_frame)
    
    def create_categories_tab(self, parent_frame):
        """Create the categories management tab."""
        
        # Title and instructions
        title_frame = ttk.Frame(parent_frame)
        title_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Label(title_frame, text="Category Management", 
                 font=('TkDefaultFont', 14, 'bold')).pack()
        ttk.Label(title_frame, text="Manage categories and keywords for automatic book classification", 
                 font=('TkDefaultFont', 10)).pack(pady=(5, 0))
        
        # Main content frame
        content_frame = ttk.Frame(parent_frame)
        content_frame.pack(fill='both', expand=True, padx=10, pady=(0, 10))
        
        # Left side - Category tree
        tree_frame = ttk.LabelFrame(content_frame, text="Categories and Keywords")
        tree_frame.pack(side='left', fill='both', expand=True, padx=(0, 5))
        
        # Create treeview with scrollbar
        tree_container = ttk.Frame(tree_frame)
        tree_container.pack(fill='both', expand=True, padx=5, pady=5)
        
        self.category_tree = ttk.Treeview(tree_container, columns=('keywords',), height=20)
        self.category_tree.heading('#0', text='Category')
        self.category_tree.heading('keywords', text='Keywords (click to view)')
        self.category_tree.column('#0', width=250)
        self.category_tree.column('keywords', width=400)
        
        tree_scrollbar = ttk.Scrollbar(tree_container, orient='vertical', command=self.category_tree.yview)
        self.category_tree.configure(yscrollcommand=tree_scrollbar.set)
        
        self.category_tree.pack(side='left', fill='both', expand=True)
        tree_scrollbar.pack(side='right', fill='y')
        
        # Right side - Category editing
        edit_frame = ttk.LabelFrame(content_frame, text="Category Editor")
        edit_frame.pack(side='right', fill='y', padx=(5, 0))
        edit_frame.config(width=350)
        
        # Selected category info
        info_frame = ttk.Frame(edit_frame)
        info_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Label(info_frame, text="Selected Category:").pack(anchor='w')
        self.selected_category_var = tk.StringVar(value="Select a category from the tree")
        ttk.Label(info_frame, textvariable=self.selected_category_var, 
                 font=('TkDefaultFont', 10, 'bold')).pack(anchor='w', pady=(0, 10))
        
        # Keywords editing
        ttk.Label(info_frame, text="Keywords:").pack(anchor='w')
        keywords_container = ttk.Frame(info_frame)
        keywords_container.pack(fill='both', expand=True, pady=(5, 0))
        
        self.keywords_text = tk.Text(keywords_container, height=12, width=35, wrap=tk.WORD)
        keywords_scrollbar = ttk.Scrollbar(keywords_container, orient='vertical', command=self.keywords_text.yview)
        self.keywords_text.configure(yscrollcommand=keywords_scrollbar.set)
        
        self.keywords_text.pack(side='left', fill='both', expand=True)
        keywords_scrollbar.pack(side='right', fill='y')
        
        # Buttons
        button_frame = ttk.Frame(edit_frame)
        button_frame.pack(fill='x', padx=5, pady=10)
        
        ttk.Button(button_frame, text="Save Changes", 
                  command=self.save_category_changes).pack(fill='x', pady=(0, 5))
        ttk.Button(button_frame, text="Add New Category", 
                  command=self.add_new_category_dialog).pack(fill='x', pady=(0, 5))
        ttk.Button(button_frame, text="Delete Category", 
                  command=self.delete_selected_category).pack(fill='x', pady=(0, 5))
        
        ttk.Separator(button_frame, orient='horizontal').pack(fill='x', pady=10)
        
        ttk.Button(button_frame, text="Import Categories", 
                  command=self.import_categories).pack(fill='x', pady=(0, 5))
        ttk.Button(button_frame, text="Export Categories", 
                  command=self.export_categories).pack(fill='x', pady=(0, 5))
        
        ttk.Separator(button_frame, orient='horizontal').pack(fill='x', pady=10)
        
        ttk.Button(button_frame, text="Reset to Defaults", 
                  command=self.reset_categories).pack(fill='x')
        
        # Bind tree selection
        self.category_tree.bind('<<TreeviewSelect>>', self.on_category_select)
        
        # Populate the tree
        self.populate_category_tree()
    
    def create_file_handling_settings(self, parent):
        """Create file handling settings section."""
        section_frame = ttk.LabelFrame(parent, text="File Handling", padding=15)
        section_frame.pack(fill='x', padx=20, pady=10)
        
        # Non-English filename handling
        ttk.Label(section_frame, text="Non-English Filenames:", 
                 font=('TkDefaultFont', 10, 'bold')).grid(row=0, column=0, sticky='w', pady=(0, 10))
        
        self.non_english_action = tk.StringVar(value=self.config.get('file_handling.non_english_action', 'process'))
        
        ttk.Radiobutton(section_frame, text="Process normally (recommended)", 
                       variable=self.non_english_action, value='process').grid(row=1, column=0, sticky='w', padx=20)
        ttk.Radiobutton(section_frame, text="Move to isolation folder", 
                       variable=self.non_english_action, value='isolate').grid(row=2, column=0, sticky='w', padx=20)
        ttk.Radiobutton(section_frame, text="Delete files (PERMANENT!)", 
                       variable=self.non_english_action, value='delete').grid(row=3, column=0, sticky='w', padx=20)
        
        # Isolation folder path
        isolation_frame = ttk.Frame(section_frame)
        isolation_frame.grid(row=4, column=0, columnspan=2, sticky='ew', pady=(10, 0))
        section_frame.columnconfigure(0, weight=1)
        
        ttk.Label(isolation_frame, text="Isolation Folder:").grid(row=0, column=0, sticky='w')
        self.isolation_path = tk.StringVar(value=self.config.get('file_handling.isolation_folder', 'non_english_files'))
        ttk.Entry(isolation_frame, textvariable=self.isolation_path, width=40).grid(row=0, column=1, padx=(10, 5))
        ttk.Button(isolation_frame, text="Browse", command=self.browse_isolation_folder).grid(row=0, column=2)
        
        # Character detection settings
        ttk.Label(section_frame, text="Character Detection:", 
                 font=('TkDefaultFont', 10, 'bold')).grid(row=5, column=0, sticky='w', pady=(15, 10))
        
        self.detect_cyrillic = tk.BooleanVar(value=self.config.get('file_handling.detect_cyrillic', True))
        ttk.Checkbutton(section_frame, text="Detect Cyrillic characters", 
                       variable=self.detect_cyrillic).grid(row=6, column=0, sticky='w', padx=20)
        
        self.detect_asian = tk.BooleanVar(value=self.config.get('file_handling.detect_asian', True))
        ttk.Checkbutton(section_frame, text="Detect Asian characters (CJK)", 
                       variable=self.detect_asian).grid(row=7, column=0, sticky='w', padx=20)
        
        self.detect_arabic = tk.BooleanVar(value=self.config.get('file_handling.detect_arabic', True))
        ttk.Checkbutton(section_frame, text="Detect Arabic/Hebrew characters", 
                       variable=self.detect_arabic).grid(row=8, column=0, sticky='w', padx=20)
        
        # Test area
        test_frame = ttk.Frame(section_frame)
        test_frame.grid(row=9, column=0, columnspan=2, sticky='ew', pady=(15, 0))
        
        ttk.Label(test_frame, text="Test filename:").grid(row=0, column=0, sticky='w')
        self.test_filename = tk.StringVar()
        test_entry = ttk.Entry(test_frame, textvariable=self.test_filename, width=30)
        test_entry.grid(row=0, column=1, padx=(10, 5))
        ttk.Button(test_frame, text="Test", command=self.test_filename_detection).grid(row=0, column=2)
        
        self.test_result = tk.StringVar()
        ttk.Label(test_frame, textvariable=self.test_result, foreground='blue').grid(row=1, column=0, columnspan=3, sticky='w', pady=(5, 0))
    
    def create_duplicate_detection_settings(self, parent):
        """Create duplicate detection settings section."""
        section_frame = ttk.LabelFrame(parent, text="Duplicate Detection", padding=15)
        section_frame.pack(fill='x', padx=20, pady=10)
        
        # Duplicate detection method
        ttk.Label(section_frame, text="Verification Method:", 
                 font=('TkDefaultFont', 10, 'bold')).grid(row=0, column=0, sticky='w', pady=(0, 10))
        
        self.duplicate_method = tk.StringVar(value=self.config.get('duplicate_detection.method', 'sha256'))
        
        methods_frame = ttk.Frame(section_frame)
        methods_frame.grid(row=1, column=0, columnspan=2, sticky='w', pady=(0, 10))
        
        ttk.Radiobutton(methods_frame, text="SHA256 hash (most accurate, slower)", 
                       variable=self.duplicate_method, value='sha256').grid(row=0, column=0, sticky='w', padx=20)
        ttk.Radiobutton(methods_frame, text="MD5 hash (faster, less secure)", 
                       variable=self.duplicate_method, value='md5').grid(row=1, column=0, sticky='w', padx=20)
        ttk.Radiobutton(methods_frame, text="File size only (fastest, least accurate)", 
                       variable=self.duplicate_method, value='size').grid(row=2, column=0, sticky='w', padx=20)
        ttk.Radiobutton(methods_frame, text="Size + filename (balanced)", 
                       variable=self.duplicate_method, value='size_name').grid(row=3, column=0, sticky='w', padx=20)
        
        # Cache settings
        ttk.Label(section_frame, text="Cache Settings:", 
                 font=('TkDefaultFont', 10, 'bold')).grid(row=2, column=0, sticky='w', pady=(15, 10))
        
        self.cache_hashes = tk.BooleanVar(value=self.config.get('duplicate_detection.cache_hashes', True))
        ttk.Checkbutton(section_frame, text="Cache file hashes for faster re-scanning", 
                       variable=self.cache_hashes).grid(row=3, column=0, sticky='w', padx=20)
        
        self.verify_on_startup = tk.BooleanVar(value=self.config.get('duplicate_detection.verify_on_startup', False))
        ttk.Checkbutton(section_frame, text="Verify cached hashes on startup (slower startup)", 
                       variable=self.verify_on_startup).grid(row=4, column=0, sticky='w', padx=20)
        
        # Cache management
        cache_frame = ttk.Frame(section_frame)
        cache_frame.grid(row=5, column=0, columnspan=2, sticky='ew', pady=(10, 0))
        section_frame.columnconfigure(0, weight=1)
        
        ttk.Button(cache_frame, text="Clear Hash Cache", 
                  command=self.clear_hash_cache).grid(row=0, column=0, padx=(20, 10))
        ttk.Button(cache_frame, text="View Cache Statistics", 
                  command=self.show_cache_stats).grid(row=0, column=1)
    
    def create_config_settings(self, parent):
        """Create configuration file settings section."""
        section_frame = ttk.LabelFrame(parent, text="Configuration", padding=15)
        section_frame.pack(fill='x', padx=20, pady=10)
        
        # Config file location
        ttk.Label(section_frame, text="Configuration File Location:", 
                 font=('TkDefaultFont', 10, 'bold')).grid(row=0, column=0, sticky='w', pady=(0, 10))
        
        self.config_location = tk.StringVar(value=self.config.get('config.location_preference', 'source'))
        
        location_frame = ttk.Frame(section_frame)
        location_frame.grid(row=1, column=0, columnspan=2, sticky='w', pady=(0, 10))
        
        ttk.Radiobutton(location_frame, text="Application directory (global settings)", 
                       variable=self.config_location, value='app').grid(row=0, column=0, sticky='w', padx=20)
        ttk.Radiobutton(location_frame, text="Source directory (portable settings)", 
                       variable=self.config_location, value='source').grid(row=1, column=0, sticky='w', padx=20)
        ttk.Radiobutton(location_frame, text="Custom location", 
                       variable=self.config_location, value='custom').grid(row=2, column=0, sticky='w', padx=20)
        
        # Custom config path
        custom_frame = ttk.Frame(section_frame)
        custom_frame.grid(row=2, column=0, columnspan=2, sticky='ew', pady=(10, 0))
        section_frame.columnconfigure(0, weight=1)
        
        ttk.Label(custom_frame, text="Custom Config Path:").grid(row=0, column=0, sticky='w')
        self.custom_config_path = tk.StringVar(value=self.config.get('config.custom_path', ''))
        ttk.Entry(custom_frame, textvariable=self.custom_config_path, width=50).grid(row=0, column=1, padx=(10, 5))
        ttk.Button(custom_frame, text="Browse", command=self.browse_config_file).grid(row=0, column=2)
        
        # Current config info
        info_frame = ttk.Frame(section_frame)
        info_frame.grid(row=3, column=0, columnspan=2, sticky='ew', pady=(15, 0))
        
        ttk.Label(info_frame, text="Current config file:", 
                 font=('TkDefaultFont', 10, 'bold')).grid(row=0, column=0, sticky='w')
        current_config = getattr(self.config, 'config_file', 'config.json')
        ttk.Label(info_frame, text=current_config, foreground='blue').grid(row=1, column=0, sticky='w', padx=20)
        
        # Backup and restore
        backup_frame = ttk.Frame(section_frame)
        backup_frame.grid(row=4, column=0, columnspan=2, sticky='ew', pady=(15, 0))
        
        ttk.Button(backup_frame, text="Backup Settings", 
                  command=self.backup_settings).grid(row=0, column=0, padx=(0, 10))
        ttk.Button(backup_frame, text="Restore Settings", 
                  command=self.restore_settings).grid(row=0, column=1, padx=(0, 10))
        ttk.Button(backup_frame, text="Reset to Defaults", 
                  command=self.reset_settings_to_defaults).grid(row=0, column=2)
    
    def create_performance_settings(self, parent):
        """Create performance settings section."""
        section_frame = ttk.LabelFrame(parent, text="Performance", padding=15)
        section_frame.pack(fill='x', padx=20, pady=10)
        
        # Threading settings
        ttk.Label(section_frame, text="Threading:", 
                 font=('TkDefaultFont', 10, 'bold')).grid(row=0, column=0, sticky='w', pady=(0, 10))
        
        thread_frame = ttk.Frame(section_frame)
        thread_frame.grid(row=1, column=0, columnspan=2, sticky='ew', pady=(0, 10))
        section_frame.columnconfigure(0, weight=1)
        
        ttk.Label(thread_frame, text="Max concurrent operations:").grid(row=0, column=0, sticky='w')
        self.max_threads = tk.IntVar(value=self.config.get('performance.max_threads', 4))
        thread_spin = ttk.Spinbox(thread_frame, from_=1, to=16, textvariable=self.max_threads, width=5)
        thread_spin.grid(row=0, column=1, padx=(10, 0))
        
        # Memory settings
        ttk.Label(section_frame, text="Memory:", 
                 font=('TkDefaultFont', 10, 'bold')).grid(row=2, column=0, sticky='w', pady=(15, 10))
        
        self.preload_categories = tk.BooleanVar(value=self.config.get('performance.preload_categories', True))
        ttk.Checkbutton(section_frame, text="Preload category data (uses more memory, faster processing)", 
                       variable=self.preload_categories).grid(row=3, column=0, sticky='w', padx=20)
        
        self.cache_file_info = tk.BooleanVar(value=self.config.get('performance.cache_file_info', True))
        ttk.Checkbutton(section_frame, text="Cache file information during scanning", 
                       variable=self.cache_file_info).grid(row=4, column=0, sticky='w', padx=20)
        
        # Network settings (for remote connections)
        ttk.Label(section_frame, text="Network (Remote Connections):", 
                 font=('TkDefaultFont', 10, 'bold')).grid(row=5, column=0, sticky='w', pady=(15, 10))
        
        network_frame = ttk.Frame(section_frame)
        network_frame.grid(row=6, column=0, columnspan=2, sticky='ew', pady=(0, 10))
        
        ttk.Label(network_frame, text="Connection timeout (seconds):").grid(row=0, column=0, sticky='w')
        self.network_timeout = tk.IntVar(value=self.config.get('performance.network_timeout', 30))
        timeout_spin = ttk.Spinbox(network_frame, from_=5, to=300, textvariable=self.network_timeout, width=5)
        timeout_spin.grid(row=0, column=1, padx=(10, 0))
        
        ttk.Label(network_frame, text="Retry attempts:").grid(row=1, column=0, sticky='w')
        self.retry_attempts = tk.IntVar(value=self.config.get('performance.retry_attempts', 3))
        retry_spin = ttk.Spinbox(network_frame, from_=0, to=10, textvariable=self.retry_attempts, width=5)
        retry_spin.grid(row=1, column=1, padx=(10, 0))
    
    def create_settings_buttons(self, parent):
        """Create apply/save buttons for settings."""
        button_frame = ttk.Frame(parent)
        button_frame.pack(fill='x', padx=20, pady=20)
        
        ttk.Button(button_frame, text="Apply Settings", 
                  command=self.apply_settings).pack(side='right', padx=(10, 0))
        ttk.Button(button_frame, text="Save & Apply", 
                  command=self.save_and_apply_settings).pack(side='right', padx=(10, 0))
        ttk.Button(button_frame, text="Restore Defaults", 
                  command=self.restore_default_settings).pack(side='right', padx=(10, 0))
        
        # Status label
        self.settings_status = tk.StringVar()
        ttk.Label(button_frame, textvariable=self.settings_status, 
                 foreground='green').pack(side='left')
        
    def create_log_tab(self, notebook):
        log_frame = ttk.Frame(notebook)
        notebook.add(log_frame, text="Logs")
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=25)
        self.log_text.pack(fill='both', expand=True, padx=5, pady=5)
    
    def on_category_select(self, event):
        """Handle category tree selection."""
        selection = self.category_tree.selection()
        if not selection:
            return
            
        item = self.category_tree.item(selection[0])
        if not item['values']:  # Main category selected
            main_category = item['text']
            self.selected_category_var.set(f"{main_category} (Main Category)")
            self.keywords_text.delete('1.0', tk.END)
            self.keywords_text.insert('1.0', f"Main category: {main_category}\n\nSelect a subcategory to edit keywords.")
            self.keywords_text.config(state='disabled')
        else:  # Subcategory selected
            subcategory = item['text']
            parent_item = self.category_tree.parent(selection[0])
            main_category = self.category_tree.item(parent_item)['text']
            
            full_category = f"{main_category}/{subcategory}"
            self.selected_category_var.set(full_category)
            
            # Load keywords
            categories = self.categorizer.get_categories()
            keywords = categories.get(main_category, {}).get(subcategory, [])
            
            self.keywords_text.config(state='normal')
            self.keywords_text.delete('1.0', tk.END)
            self.keywords_text.insert('1.0', '\n'.join(keywords))
    
    def save_category_changes(self):
        """Save changes to the selected category."""
        selection = self.category_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a subcategory to edit")
            return
            
        item = self.category_tree.item(selection[0])
        if not item['values']:  # Main category selected
            messagebox.showwarning("Invalid Selection", "Please select a subcategory to edit keywords")
            return
            
        subcategory = item['text']
        parent_item = self.category_tree.parent(selection[0])
        main_category = self.category_tree.item(parent_item)['text']
        
        # Get keywords from text area
        keywords_content = self.keywords_text.get('1.0', tk.END).strip()
        keywords = [kw.strip() for kw in keywords_content.split('\n') if kw.strip()]
        
        try:
            # Update categorizer
            categories = self.categorizer.get_categories()
            if main_category not in categories:
                categories[main_category] = {}
            categories[main_category][subcategory] = keywords
            
            # Save categories
            self.categorizer.save_categories()
            
            # Update tree display
            keywords_display = ', '.join(keywords[:3])
            if len(keywords) > 3:
                keywords_display += f" (+{len(keywords)-3} more)"
            self.category_tree.item(selection[0], values=(keywords_display,))
            
            self.log_message(f"Updated keywords for {main_category}/{subcategory}")
            messagebox.showinfo("Success", f"Keywords updated for {main_category}/{subcategory}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save changes: {str(e)}")
    
    def add_new_category_dialog(self):
        """Show dialog to add new category - reuse existing dialog from review."""
        # This will reuse the create_new_category logic from the review dialog
        self.create_new_category_standalone()
    
    def create_new_category_standalone(self):
        """Standalone new category dialog for Categories tab."""
        new_cat_dialog = tk.Toplevel(self.root)
        new_cat_dialog.title("Create New Category")
        new_cat_dialog.geometry("500x400")
        new_cat_dialog.transient(self.root)
        new_cat_dialog.grab_set()
        new_cat_dialog.resizable(True, True)
        new_cat_dialog.minsize(450, 350)
        
        # Center the dialog
        new_cat_dialog.geometry("+%d+%d" % (
            self.root.winfo_rootx() + (self.root.winfo_width() // 2) - 225,
            self.root.winfo_rooty() + (self.root.winfo_height() // 2) - 175
        ))
        
        main_cat_frame = ttk.Frame(new_cat_dialog)
        main_cat_frame.pack(fill='x', padx=20, pady=20)
        
        ttk.Label(main_cat_frame, text="Main Category:").pack(anchor='w')
        
        # Get existing main categories
        existing_main_cats = list(self.categorizer.get_categories().keys())
        main_cat_var = tk.StringVar()
        main_cat_combo = ttk.Combobox(main_cat_frame, textvariable=main_cat_var, 
                                    values=existing_main_cats, width=40)
        main_cat_combo.pack(fill='x', pady=(5, 0))
        
        # Subcategory frame
        sub_cat_frame = ttk.Frame(new_cat_dialog)
        sub_cat_frame.pack(fill='x', padx=20, pady=(0, 20))
        
        ttk.Label(sub_cat_frame, text="Subcategory:").pack(anchor='w')
        sub_cat_var = tk.StringVar()
        sub_cat_entry = ttk.Entry(sub_cat_frame, textvariable=sub_cat_var, width=43)
        sub_cat_entry.pack(fill='x', pady=(5, 0))
        
        # Keywords frame
        keywords_frame = ttk.Frame(new_cat_dialog)
        keywords_frame.pack(fill='both', expand=True, padx=20, pady=(0, 20))
        
        ttk.Label(keywords_frame, text="Keywords (one per line):").pack(anchor='w')
        keywords_text = tk.Text(keywords_frame, height=8, width=50)
        keywords_text.pack(fill='both', expand=True, pady=(5, 0))
        
        # Buttons
        button_frame = ttk.Frame(new_cat_dialog)
        button_frame.pack(fill='x', padx=20, pady=(0, 20))
        
        def create_category():
            main_cat = main_cat_var.get().strip()
            sub_cat = sub_cat_var.get().strip()
            keywords_content = keywords_text.get('1.0', tk.END).strip()
            
            if not main_cat or not sub_cat:
                messagebox.showerror("Error", "Both main category and subcategory are required")
                return
            
            if '/' in main_cat or '/' in sub_cat:
                messagebox.showerror("Error", "Category names cannot contain '/' character")
                return
            
            # Parse keywords
            keywords = [kw.strip() for kw in keywords_content.split('\n') if kw.strip()]
            
            try:
                # Add to categorizer
                categories = self.categorizer.get_categories()
                
                if main_cat not in categories:
                    categories[main_cat] = {}
                
                if sub_cat in categories[main_cat]:
                    result = messagebox.askyesno("Category Exists", 
                                               f"Subcategory '{sub_cat}' already exists in '{main_cat}'.\n\n"
                                               "Do you want to add the keywords to the existing category?")
                    if not result:
                        return
                    
                    # Add keywords to existing category
                    existing_keywords = categories[main_cat][sub_cat]
                    for keyword in keywords:
                        if keyword not in existing_keywords:
                            existing_keywords.append(keyword)
                else:
                    # Create new subcategory
                    categories[main_cat][sub_cat] = keywords if keywords else [sub_cat.lower()]
                
                # Save categories
                self.categorizer.save_categories()
                
                # Refresh the tree
                self.populate_category_tree()
                
                # Release grab and destroy dialog first
                new_cat_dialog.grab_release()
                new_cat_dialog.destroy()
                
                # Show success message after dialog is closed
                messagebox.showinfo("Success", f"Category '{main_cat}/{sub_cat}' created successfully!")
                self.log_message(f"Created new category: {main_cat}/{sub_cat}")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to create category: {str(e)}")
        
        ttk.Button(button_frame, text="Create Category", command=create_category).pack(side='right', padx=(5, 0))
        ttk.Button(button_frame, text="Cancel", command=new_cat_dialog.destroy).pack(side='right')
        
        # Add keyboard shortcuts
        def on_key_press(event):
            if event.keysym == 'Return' and event.state & 4:  # Ctrl+Enter
                create_category()
            elif event.keysym == 'Escape':
                new_cat_dialog.destroy()
        
        new_cat_dialog.bind('<Key>', on_key_press)
        
        # Focus on main category combo
        main_cat_combo.focus()
    
    def delete_selected_category(self):
        """Delete the selected category."""
        selection = self.category_tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a category to delete")
            return
            
        item = self.category_tree.item(selection[0])
        
        if not item['values']:  # Main category selected
            main_category = item['text']
            result = messagebox.askyesno("Confirm Delete", 
                                       f"Delete entire main category '{main_category}' and all its subcategories?\n\n"
                                       "This cannot be undone.")
        else:  # Subcategory selected
            subcategory = item['text']
            parent_item = self.category_tree.parent(selection[0])
            main_category = self.category_tree.item(parent_item)['text']
            result = messagebox.askyesno("Confirm Delete", 
                                       f"Delete subcategory '{main_category}/{subcategory}'?\n\n"
                                       "This cannot be undone.")
        
        if result:
            try:
                categories = self.categorizer.get_categories()
                
                if not item['values']:  # Main category
                    del categories[main_category]
                    self.log_message(f"Deleted main category: {main_category}")
                else:  # Subcategory
                    del categories[main_category][subcategory]
                    self.log_message(f"Deleted subcategory: {main_category}/{subcategory}")
                
                # Save changes
                self.categorizer.save_categories()
                
                # Refresh tree
                self.populate_category_tree()
                
                # Clear editor
                self.selected_category_var.set("Select a category from the tree")
                self.keywords_text.delete('1.0', tk.END)
                self.keywords_text.config(state='disabled')
                
                messagebox.showinfo("Success", "Category deleted successfully")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete category: {str(e)}")
        
    def populate_category_tree(self):
        """Populate the category tree with current categories."""
        # Clear existing items
        for item in self.category_tree.get_children():
            self.category_tree.delete(item)
        
        categories = self.categorizer.get_categories()
        for main_cat, subcats in categories.items():
            main_node = self.category_tree.insert('', 'end', text=main_cat, 
                                                 values=('',), open=True)
            
            for sub_cat, keywords in subcats.items():
                # Create display text for keywords
                if keywords:
                    keywords_display = ', '.join(keywords[:3])
                    if len(keywords) > 3:
                        keywords_display += f" (+{len(keywords)-3} more)"
                else:
                    keywords_display = "No keywords"
                
                self.category_tree.insert(main_node, 'end', text=sub_cat, 
                                        values=(keywords_display,))
    
    def on_connection_type_change(self):
        self.create_connection_fields()
        
        # For local mode, automatically set up the file handler
        if self.conn_type.get() == "local":
            self.file_handler = LocalFileHandler()
        else:
            self.file_handler = None
        
    def test_connection(self):
        try:
            handler = self.create_file_handler()
            if handler.test_connection():
                messagebox.showinfo("Success", "Connection successful!")
            else:
                messagebox.showerror("Error", "Connection failed!")
        except Exception as e:
            messagebox.showerror("Error", f"Connection failed: {str(e)}")
    
    def _on_source_path_changed(self, *args):
        """Called when source path changes to update config instances."""
        source_path = self.source_path.get().strip()
        if source_path and os.path.exists(source_path):
            # Update config manager
            self.config.update_source_directory(source_path)
            # Update categorizer
            self.categorizer.update_source_directory(source_path)
            # Update duplicate detector
            self.duplicate_detector.update_source_directory(source_path)
            
    def connect(self):
        try:
            self.file_handler = self.create_file_handler()
            if self.file_handler.connect():
                messagebox.showinfo("Success", "Connected successfully!")
            else:
                messagebox.showerror("Error", "Connection failed!")
        except Exception as e:
            messagebox.showerror("Error", f"Connection failed: {str(e)}")
            
    def create_file_handler(self):
        conn_type = self.conn_type.get()
        
        if conn_type == "local":
            return LocalFileHandler()
        elif conn_type == "smb":
            return SMBFileHandler(
                host=self.host_entry.get(),
                port=int(self.port_entry.get()),
                username=self.username_entry.get(),
                password=self.password_entry.get(),
                share=self.share_entry.get()
            )
        elif conn_type == "ftp":
            return FTPFileHandler(
                host=self.host_entry.get(),
                port=int(self.port_entry.get()),
                username=self.username_entry.get(),
                password=self.password_entry.get()
            )
        elif conn_type == "ssh":
            return SSHFileHandler(
                host=self.host_entry.get(),
                port=int(self.port_entry.get()),
                username=self.username_entry.get(),
                password=self.password_entry.get()
            )
            
    def browse_source(self):
        if self.conn_type.get() == "local":
            # Use last path if available
            initial_dir = self.source_path.get() or self.config.get('paths.last_source', '')
            path = filedialog.askdirectory(initialdir=initial_dir)
            if path:
                self.source_path.set(path)
                self.config.set('paths.last_source', path)
        else:
            # Use remote file browser for connected file systems
            if not self.file_handler:
                response = messagebox.askyesnocancel(
                    "Not Connected", 
                    "You are not connected to a remote file system. Would you like to:\n\n"
                    "Yes - Connect first\n"
                    "No - Enter path manually\n" 
                    "Cancel - Go back",
                    default=messagebox.YES
                )
                if response is True:  # Yes - connect first
                    return
                elif response is False:  # No - manual entry
                    path = simpledialog.askstring("Source Path", "Enter remote source path:")
                    if path:
                        self.source_path.set(path)
                    return
                else:  # Cancel
                    return
                    
            start_path = self.source_path.get() or "/"
            path = self.show_remote_directory_dialog("Select Source Directory", start_path)
            if path:
                self.source_path.set(path)
                
    def browse_dest(self):
        if self.conn_type.get() == "local":
            # Use last path if available
            initial_dir = self.dest_path.get() or self.config.get('paths.last_destination', '')
            path = filedialog.askdirectory(initialdir=initial_dir)
            if path:
                self.dest_path.set(path)
                self.config.set('paths.last_destination', path)
        else:
            # Use remote file browser for connected file systems
            if not self.file_handler:
                response = messagebox.askyesnocancel(
                    "Not Connected", 
                    "You are not connected to a remote file system. Would you like to:\n\n"
                    "Yes - Connect first\n"
                    "No - Enter path manually\n"
                    "Cancel - Go back",
                    default=messagebox.YES
                )
                if response is True:  # Yes - connect first
                    return
                elif response is False:  # No - manual entry
                    path = simpledialog.askstring("Destination Path", "Enter remote destination path:")
                    if path:
                        self.dest_path.set(path)
                    return
                else:  # Cancel
                    return
                    
            start_path = self.dest_path.get() or "/"
            path = self.show_remote_directory_dialog("Select Destination Directory", start_path)
            if path:
                self.dest_path.set(path)
                
    def show_remote_directory_dialog(self, title: str, start_path: str = "/") -> str:
        """Show a custom directory browser for remote file systems."""
        if not self.file_handler:
            messagebox.showerror("Error", "Please connect to the file system first!")
            return ""
            
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("600x500")
        dialog.transient(self.root)
        dialog.grab_set()
        
        result = tk.StringVar()
        current_path = tk.StringVar(value=start_path)
        
        main_frame = ttk.Frame(dialog)
        main_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Current path display and shortcuts
        path_frame = ttk.Frame(main_frame)
        path_frame.pack(fill='x', pady=(0, 10))
        
        ttk.Label(path_frame, text="Current Path:").pack(side='left')
        path_entry = ttk.Entry(path_frame, textvariable=current_path, state='readonly', width=40)
        path_entry.pack(side='left', fill='x', expand=True, padx=(5, 0))
        
        # Quick navigation shortcuts
        shortcuts_frame = ttk.Frame(path_frame)
        shortcuts_frame.pack(side='right', padx=(5, 0))
        
        def go_to_root():
            current_path.set("/")
            refresh_directory()
            
        def go_to_home():
            home_path = "/home" if self.conn_type.get() == "ssh" else "/"
            current_path.set(home_path)
            refresh_directory()
        
        ttk.Button(shortcuts_frame, text="Root", width=6, command=go_to_root).pack(side='left', padx=1)
        if self.conn_type.get() == "ssh":
            ttk.Button(shortcuts_frame, text="Home", width=6, command=go_to_home).pack(side='left', padx=1)
        
        # Directory listing
        list_frame = ttk.Frame(main_frame)
        list_frame.pack(fill='both', expand=True)
        
        # Create Treeview for directory listing
        columns = ('name', 'type', 'size')
        tree = ttk.Treeview(list_frame, columns=columns, show='tree headings')
        tree.heading('#0', text='', anchor='w')
        tree.heading('name', text='Name')
        tree.heading('type', text='Type') 
        tree.heading('size', text='Size')
        
        tree.column('#0', width=20, minwidth=20)
        tree.column('name', width=300, minwidth=200)
        tree.column('type', width=80, minwidth=80)
        tree.column('size', width=100, minwidth=80)
        
        # Scrollbars
        v_scroll = ttk.Scrollbar(list_frame, orient='vertical', command=tree.yview)
        h_scroll = ttk.Scrollbar(list_frame, orient='horizontal', command=tree.xview)
        tree.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)
        
        tree.grid(row=0, column=0, sticky='nsew')
        v_scroll.grid(row=0, column=1, sticky='ns')
        h_scroll.grid(row=1, column=0, sticky='ew')
        
        list_frame.grid_rowconfigure(0, weight=1)
        list_frame.grid_columnconfigure(0, weight=1)
        
        def refresh_directory():
            """Refresh the directory listing."""
            tree.delete(*tree.get_children())
            path = current_path.get()
            
            try:
                dialog.config(cursor="wait")
                dialog.update()
                
                # Get directory listing from file handler
                try:
                    items = self.get_remote_directory_contents(path)
                except Exception as list_error:
                    # If we can't list the directory, try going to parent or root
                    self.logger.error(f"Failed to list {path}: {list_error}")
                    if path != "/" and path != "":
                        parent_path = "/".join(path.rstrip("/").split("/")[:-1]) or "/"
                        current_path.set(parent_path)
                        try:
                            items = self.get_remote_directory_contents(parent_path)
                            messagebox.showwarning("Directory Access", 
                                                 f"Could not access {path}.\nNavigated to parent directory: {parent_path}")
                        except Exception:
                            current_path.set("/")
                            items = self.get_remote_directory_contents("/")
                            messagebox.showwarning("Directory Access", 
                                                 f"Could not access {path}.\nNavigated to root directory.")
                    else:
                        raise list_error
                
                # Add parent directory option if not at root
                if path != "/" and path != "":
                    parent_path = "/".join(path.rstrip("/").split("/")[:-1]) or "/"
                    tree.insert('', 'end', values=('..', 'Directory', ''), 
                              tags=('parent',), text='📁')
                    
                # Add directories first, then files
                directories = []
                files = []
                
                for item in items:
                    if item.get('is_directory', False):
                        directories.append(item)
                    else:
                        files.append(item)
                
                # Sort directories and files separately
                directories.sort(key=lambda x: x['name'].lower())
                files.sort(key=lambda x: x['name'].lower())
                
                # Add directories
                for item in directories:
                    size_str = ""
                    tree.insert('', 'end', values=(item['name'], 'Directory', size_str),
                              tags=('directory',), text='📁')
                
                # Add files  
                for item in files:
                    size_str = self.format_file_size(item.get('size', 0))
                    tree.insert('', 'end', values=(item['name'], 'File', size_str),
                              tags=('file',), text='📄')
                              
            except Exception as e:
                messagebox.showerror("Error", f"Failed to list directory: {str(e)}")
            finally:
                dialog.config(cursor="")
        
        def on_double_click(event):
            """Handle double-click on tree item."""
            selection = tree.selection()
            if not selection:
                return
                
            item = tree.item(selection[0])
            name = item['values'][0]
            item_type = item['values'][1]
            
            if item_type == 'Directory' or 'directory' in item['tags']:
                if name == '..':
                    # Go to parent directory
                    current = current_path.get().rstrip("/")
                    if current and current != "/":
                        parent = "/".join(current.split("/")[:-1]) or "/"
                        current_path.set(parent)
                else:
                    # Enter directory
                    current = current_path.get().rstrip("/")
                    if current == "/":
                        new_path = f"/{name}"
                    else:
                        new_path = f"{current}/{name}"
                    current_path.set(new_path)
                refresh_directory()
        
        def on_select():
            """Select the current directory."""
            result.set(current_path.get())
            dialog.destroy()
            
        def go_to_path():
            """Navigate to the path entered in the text box."""
            path = simpledialog.askstring("Go to Path", "Enter directory path:", 
                                        initialvalue=current_path.get())
            if path:
                current_path.set(path)
                refresh_directory()
        
        tree.bind('<Double-1>', on_double_click)
        tree.bind('<Return>', on_double_click)  # Enter key also navigates
        
        # Status bar
        status_frame = ttk.Frame(main_frame)
        status_frame.pack(fill='x', pady=(10, 0))
        
        status_label = ttk.Label(status_frame, text="Double-click folders to navigate, or use Enter key")
        status_label.pack(side='left')
        
        # Connection info
        conn_info = f"Connected via {self.conn_type.get().upper()}"
        if hasattr(self.file_handler, 'host'):
            conn_info += f" to {self.file_handler.host}"
        ttk.Label(status_frame, text=conn_info, font=('TkDefaultFont', 8)).pack(side='right')
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill='x', pady=(5, 0))
        
        ttk.Button(button_frame, text="Go to Path... (Ctrl+G)", command=go_to_path).pack(side='left', padx=(0, 5))
        ttk.Button(button_frame, text="Refresh (F5)", command=refresh_directory).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Select (Enter)", command=on_select).pack(side='right', padx=(5, 0))
        ttk.Button(button_frame, text="Cancel (Esc)", command=dialog.destroy).pack(side='right')
        
        # Keyboard shortcuts
        dialog.bind('<Control-g>', lambda e: go_to_path())
        dialog.bind('<F5>', lambda e: refresh_directory())
        dialog.bind('<Return>', lambda e: on_select())
        dialog.bind('<Escape>', lambda e: dialog.destroy())
        
        # Initial directory load
        refresh_directory()
        
        dialog.wait_window()
        return result.get()
        
    def get_remote_directory_contents(self, path: str) -> list:
        """Get directory contents from the connected file handler."""
        if not self.file_handler:
            return []
            
        try:
            # Different file handlers may have different methods
            conn_type = self.conn_type.get()
            
            if conn_type == "smb":
                return self.get_smb_directory_contents(path)
            elif conn_type == "ftp":
                return self.get_ftp_directory_contents(path)
            elif conn_type == "ssh":
                return self.get_ssh_directory_contents(path)
            else:
                return []
                
        except Exception as e:
            self.logger.error(f"Error getting directory contents: {e}")
            raise
            
    def get_smb_directory_contents(self, path: str) -> list:
        """Get SMB directory contents."""
        items = []
        try:
            file_items = self.file_handler.connection.listPath(self.file_handler.share, path)
            for item in file_items:
                if item.filename not in ['.', '..']:
                    items.append({
                        'name': item.filename,
                        'is_directory': item.isDirectory,
                        'size': item.file_size if not item.isDirectory else 0
                    })
        except Exception as e:
            self.logger.error(f"SMB directory listing error: {e}")
            raise
        return items
        
    def get_ftp_directory_contents(self, path: str) -> list:
        """Get FTP directory contents."""
        items = []
        try:
            original_path = self.file_handler.connection.pwd()
            self.file_handler.connection.cwd(path)
            
            listing = []
            self.file_handler.connection.retrlines('LIST', listing.append)
            
            for line in listing:
                parts = line.split()
                if len(parts) >= 9:
                    filename = ' '.join(parts[8:])
                    if filename not in ['.', '..']:
                        is_dir = line.startswith('d')
                        size = 0 if is_dir else int(parts[4]) if parts[4].isdigit() else 0
                        items.append({
                            'name': filename,
                            'is_directory': is_dir,
                            'size': size
                        })
                        
            self.file_handler.connection.cwd(original_path)
        except Exception as e:
            self.logger.error(f"FTP directory listing error: {e}")
            raise
        return items
        
    def get_ssh_directory_contents(self, path: str) -> list:
        """Get SSH directory contents."""
        items = []
        try:
            file_attrs = self.file_handler.sftp_client.listdir_attr(path)
            for attr in file_attrs:
                if attr.filename not in ['.', '..']:
                    import stat
                    is_dir = stat.S_ISDIR(attr.st_mode)
                    items.append({
                        'name': attr.filename,
                        'is_directory': is_dir,
                        'size': attr.st_size if not is_dir else 0
                    })
        except Exception as e:
            self.logger.error(f"SSH directory listing error: {e}")
            raise
        return items
        
    def format_file_size(self, size: int) -> str:
        """Format file size in human readable format."""
        if size == 0:
            return ""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024.0:
                if unit == 'B':
                    return f"{size:.0f} {unit}"
                else:
                    return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} PB"
        
    def scan_source_directory(self):
        """Scan the source directory and show a preview of ebook files."""
        source_path = self.source_path.get().strip()
        if not source_path:
            messagebox.showwarning("No Source", "Please specify a source directory first.")
            return
            
        # Check connection for remote paths
        if self.conn_type.get() != "local" and not self.file_handler:
            messagebox.showerror("Not Connected", "Please connect to the remote file system first.")
            return
            
        # Start scanning in a separate thread to avoid UI blocking
        scan_thread = threading.Thread(target=self._perform_scan, args=(source_path,), daemon=True)
        scan_thread.start()
        
    def _perform_scan(self, source_path: str):
        """Perform the actual scanning in a background thread."""
        try:
            self.root.after(0, lambda: self.status_var.set("Scanning directory..."))
            self.root.after(0, lambda: self.progress_var.set(0))
            
            # Get file handler or use local
            if self.conn_type.get() == "local":
                file_handler = LocalFileHandler()
            else:
                file_handler = self.file_handler
                
            if not file_handler:
                self.root.after(0, lambda: messagebox.showerror("Error", "No file handler available."))
                return
                
            # Get all files
            all_files = file_handler.list_files(source_path, recursive=self.recursive_var.get())
            
            # Filter for ebook files
            ebook_files = []
            ebook_extensions = {'.pdf', '.epub', '.mobi', '.azw', '.azw3', '.chm', '.djvu', 
                               '.fb2', '.html', '.htm', '.txt', '.rtf', '.doc', '.docx'}
            
            for file_path in all_files:
                if Path(file_path).suffix.lower() in ebook_extensions:
                    ebook_files.append(file_path)
                    
            # Update UI on main thread
            self.root.after(0, lambda: self._show_scan_results(ebook_files, source_path))
            
        except Exception as e:
            error_msg = f"Error scanning directory: {str(e)}"
            self.root.after(0, lambda: messagebox.showerror("Scan Error", error_msg))
            self.root.after(0, lambda: self.status_var.set("Scan failed"))
            
    def _show_scan_results(self, ebook_files: list, source_path: str):
        """Show the scan results in a dialog."""
        self.status_var.set(f"Scan complete - Found {len(ebook_files)} ebook files")
        self.progress_var.set(0)
        
        if not ebook_files:
            messagebox.showinfo("Scan Results", f"No ebook files found in:\n{source_path}")
            return
            
        # Create scan results dialog
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Scan Results - {len(ebook_files)} Ebook Files Found")
        dialog.geometry("900x600")
        dialog.transient(self.root)
        dialog.grab_set()
        
        main_frame = ttk.Frame(dialog)
        main_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Header info
        info_frame = ttk.Frame(main_frame)
        info_frame.pack(fill='x', pady=(0, 10))
        
        ttk.Label(info_frame, text=f"Source Directory: {source_path}", 
                 font=('TkDefaultFont', 9, 'bold')).pack(anchor='w')
        ttk.Label(info_frame, text=f"Found {len(ebook_files)} ebook files", 
                 font=('TkDefaultFont', 9)).pack(anchor='w')
        
        recursive_text = "including subdirectories" if self.recursive_var.get() else "in main directory only"
        ttk.Label(info_frame, text=recursive_text, 
                 font=('TkDefaultFont', 8), foreground='gray').pack(anchor='w')
        
        # Create notebook for different views
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill='both', expand=True, pady=(0, 10))
        
        # Files list tab
        files_frame = ttk.Frame(notebook)
        notebook.add(files_frame, text="File List")
        
        # Create treeview for files
        columns = ('filename', 'path', 'ext', 'predicted_category')
        tree = ttk.Treeview(files_frame, columns=columns, show='tree headings', height=20)
        tree.heading('#0', text='', anchor='w')
        tree.heading('filename', text='Filename')
        tree.heading('path', text='Directory')
        tree.heading('ext', text='Type')
        tree.heading('predicted_category', text='Predicted Category')
        
        tree.column('#0', width=20, minwidth=20)
        tree.column('filename', width=300, minwidth=200)
        tree.column('path', width=250, minwidth=150)
        tree.column('ext', width=60, minwidth=50)
        tree.column('predicted_category', width=200, minwidth=150)
        
        # Scrollbars for files tree
        files_v_scroll = ttk.Scrollbar(files_frame, orient='vertical', command=tree.yview)
        files_h_scroll = ttk.Scrollbar(files_frame, orient='horizontal', command=tree.xview)
        tree.configure(yscrollcommand=files_v_scroll.set, xscrollcommand=files_h_scroll.set)
        
        tree.grid(row=0, column=0, sticky='nsew')
        files_v_scroll.grid(row=0, column=1, sticky='ns')
        files_h_scroll.grid(row=1, column=0, sticky='ew')
        
        files_frame.grid_rowconfigure(0, weight=1)
        files_frame.grid_columnconfigure(0, weight=1)
        
        # Summary tab
        summary_frame = ttk.Frame(notebook)
        notebook.add(summary_frame, text="Summary")
        
        summary_text = scrolledtext.ScrolledText(summary_frame, height=20, wrap=tk.WORD)
        summary_text.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Populate files list and gather statistics
        category_stats = {}
        extension_stats = {}
        path_stats = {}
        
        for file_path in ebook_files:
            filename = os.path.basename(file_path)
            directory = os.path.dirname(file_path)
            extension = Path(file_path).suffix.lower()
            
            # Try to predict category
            predicted_category = self.categorizer.categorize_file(filename) or "Uncategorized"
            
            # Update statistics
            category_stats[predicted_category] = category_stats.get(predicted_category, 0) + 1
            extension_stats[extension] = extension_stats.get(extension, 0) + 1
            path_stats[directory] = path_stats.get(directory, 0) + 1
            
            # Add to tree
            tree.insert('', 'end', values=(filename, directory, extension, predicted_category), text='📖')
            
        # Generate summary
        summary_content = f"SCAN SUMMARY\n{'='*50}\n\n"
        summary_content += f"Total Files: {len(ebook_files)}\n"
        summary_content += f"Source Directory: {source_path}\n"
        summary_content += f"Recursive Scan: {'Yes' if self.recursive_var.get() else 'No'}\n\n"
        
        summary_content += f"BY FILE TYPE:\n{'-'*30}\n"
        for ext, count in sorted(extension_stats.items(), key=lambda x: x[1], reverse=True):
            summary_content += f"{ext.upper():>8}: {count:>4} files\n"
        
        summary_content += f"\nBY PREDICTED CATEGORY:\n{'-'*30}\n"
        for category, count in sorted(category_stats.items(), key=lambda x: x[1], reverse=True):
            summary_content += f"{category:>25}: {count:>4} files\n"
        
        summary_content += f"\nBY DIRECTORY:\n{'-'*30}\n"
        for path, count in sorted(path_stats.items(), key=lambda x: x[1], reverse=True)[:10]:  # Top 10
            display_path = path if len(path) < 50 else "..." + path[-47:]
            summary_content += f"{display_path:>50}: {count:>4} files\n"
        
        if len(path_stats) > 10:
            summary_content += f"... and {len(path_stats) - 10} more directories\n"
        
        summary_text.insert(1.0, summary_content)
        summary_text.config(state='disabled')
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill='x', pady=(10, 0))
        
        def export_list():
            file_path = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("CSV files", "*.csv"), ("All files", "*.*")]
            )
            if file_path:
                try:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        if file_path.endswith('.csv'):
                            f.write("Filename,Directory,Extension,Predicted Category\n")
                            for file in ebook_files:
                                filename = os.path.basename(file)
                                directory = os.path.dirname(file)
                                extension = Path(file).suffix.lower()
                                predicted = self.categorizer.categorize_file(filename) or "Uncategorized"
                                f.write(f'"{filename}","{directory}","{extension}","{predicted}"\n')
                        else:
                            f.write(summary_content)
                            f.write(f"\n\nDETAILED FILE LIST:\n{'='*50}\n")
                            for file in ebook_files:
                                f.write(f"{file}\n")
                    messagebox.showinfo("Export Complete", f"File list exported to:\n{file_path}")
                except Exception as e:
                    messagebox.showerror("Export Error", f"Failed to export file list:\n{str(e)}")
        
        def start_organization_from_scan():
            dialog.destroy()
            self.start_organization()
        
        ttk.Label(button_frame, text=f"Ready to organize {len(ebook_files)} files").pack(side='left', padx=5)
        ttk.Button(button_frame, text="Export List...", command=export_list).pack(side='right', padx=5)
        ttk.Button(button_frame, text="Start Organization", command=start_organization_from_scan).pack(side='right', padx=5)
        ttk.Button(button_frame, text="Close", command=dialog.destroy).pack(side='right')
        
        # Focus the dialog
        dialog.focus_set()
                
    def start_organization(self):
        # For local mode, we don't need a file handler connection
        if self.conn_type.get() != "local" and not self.file_handler:
            messagebox.showerror("Error", "Please connect to the remote file system first!")
            return
            
        if not self.source_path.get() or not self.dest_path.get():
            messagebox.showerror("Error", "Please specify source and destination paths!")
            return
            
        self.organize_thread = threading.Thread(target=self.organize_files, daemon=True)
        self.organize_thread.start()
        
    def stop_organization(self):
        self.stop_requested = True
        
    def reset_organization(self):
        """Reset all categorized files back to the source directory."""
        source = self.source_path.get()
        dest = self.dest_path.get()
        
        if not source or not dest:
            messagebox.showerror("Error", "Please specify both source and destination directories")
            return
            
        if not self.file_handler and self.conn_type.get() != "local":
            messagebox.showerror("Error", "No file system connection established")
            return
            
        # Confirm reset operation
        result = messagebox.askyesno(
            "Confirm Reset", 
            f"This will move ALL files from the destination directory '{dest}' back to the source directory '{source}' recursively.\n\n"
            "This operation cannot be undone. Continue?"
        )
        
        if not result:
            return
            
        # Start reset in background thread
        threading.Thread(target=self._reset_files, daemon=True).start()
        
    def review_and_organize(self):
        """Show categorization review dialog before organizing."""
        source = self.source_path.get()
        dest = self.dest_path.get()
        
        if not source or not dest:
            messagebox.showerror("Error", "Please specify both source and destination directories")
            return
            
        if not self.file_handler and self.conn_type.get() != "local":
            messagebox.showerror("Error", "No file system connection established")
            return
        
        # Create file handler if needed
        if self.conn_type.get() == "local":
            file_handler = LocalFileHandler()
        else:
            file_handler = self.file_handler
            
        if not file_handler:
            messagebox.showerror("Error", "No file handler available")
            return
        
        try:
            # Get all ebook files
            all_files = file_handler.list_files(source, recursive=self.recursive_var.get())
            ebook_extensions = {'.pdf', '.epub', '.mobi', '.azw', '.azw3', '.chm', '.html', '.htm', '.txt', '.rtf', '.doc', '.docx', '.djvu', '.fb2'}
            ebook_files = [f for f in all_files if any(f.lower().endswith(ext) for ext in ebook_extensions)]
            
            if not ebook_files:
                messagebox.showinfo("No Files", "No ebook files found in source directory")
                return
            
            # Show categorization review dialog
            self.show_categorization_review(ebook_files, file_handler, source, dest)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to scan files: {str(e)}")
    
    def show_categorization_review(self, files, file_handler, source, dest):
        """Show dialog for reviewing and editing categorizations."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Review Categorizations")
        dialog.geometry("1000x600")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Create main frame
        main_frame = ttk.Frame(dialog)
        main_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Instructions
        instructions = ttk.Label(main_frame, 
                               text="Review and edit categorizations below. Click column headers to sort. Use 'New Category' to create custom categories. Changes will be learned for future use.",
                               font=('TkDefaultFont', 10, 'bold'))
        instructions.pack(pady=(0, 10))
        
        # Create treeview with scrollbars
        tree_frame = ttk.Frame(main_frame)
        tree_frame.pack(fill='both', expand=True)
        
        # Treeview
        columns = ('filename', 'category', 'confidence')
        tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=20)
        
        # Store sorting state
        sort_states = {'filename': False, 'category': False, 'confidence': False}  # False = ascending, True = descending
        
        def sort_treeview(col):
            """Sort treeview by column."""
            # Get all items
            items = [(tree.set(child, col), child) for child in tree.get_children('')]
            
            if not items:
                return
                
            # Sort items
            reverse = sort_states[col]
            
            try:
                if col == 'confidence':
                    # Sort confidence numerically, handle cases where confidence might be 0 or empty
                    def confidence_key(x):
                        try:
                            return float(x[0].replace('%', ''))
                        except (ValueError, AttributeError):
                            return 0
                    items.sort(key=confidence_key, reverse=reverse)
                else:
                    # Sort alphabetically, handle empty values
                    items.sort(key=lambda x: str(x[0]).lower() if x[0] else '', reverse=reverse)
                
                # Rearrange items in sorted positions
                for index, (val, child) in enumerate(items):
                    tree.move(child, '', index)
                
                # Update sort state
                sort_states[col] = not sort_states[col]
                
                # Update heading to show sort direction
                direction = ' ▼' if reverse else ' ▲'
                heading_text = {
                    'filename': 'Filename',
                    'category': 'Suggested Category', 
                    'confidence': 'Confidence'
                }[col]
                tree.heading(col, text=heading_text + direction)
                
                # Reset other headings
                for other_col in columns:
                    if other_col != col:
                        sort_states[other_col] = False  # Reset sort state
                        other_text = {
                            'filename': 'Filename',
                            'category': 'Suggested Category',
                            'confidence': 'Confidence'
                        }[other_col]
                        tree.heading(other_col, text=other_text)
                        
            except Exception as e:
                # If sorting fails, just log it and continue
                print(f"Sorting error: {e}")
        
        # Set up column headings with sorting
        tree.heading('filename', text='Filename', command=lambda: sort_treeview('filename'))
        tree.heading('category', text='Suggested Category', command=lambda: sort_treeview('category'))
        tree.heading('confidence', text='Confidence', command=lambda: sort_treeview('confidence'))
        
        tree.column('filename', width=400, anchor='w')
        tree.column('category', width=300, anchor='w')
        tree.column('confidence', width=100, anchor='center')
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=tree.yview)
        h_scrollbar = ttk.Scrollbar(tree_frame, orient='horizontal', command=tree.xview)
        tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Pack treeview and scrollbars
        tree.grid(row=0, column=0, sticky='nsew')
        v_scrollbar.grid(row=0, column=1, sticky='ns')
        h_scrollbar.grid(row=1, column=0, sticky='ew')
        
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)
        
        # Store file data
        file_data = {}
        
        # Populate treeview with categorizations
        progress_dialog = tk.Toplevel(dialog)
        progress_dialog.title("Analyzing Files")
        progress_dialog.geometry("400x100")
        progress_dialog.transient(dialog)
        progress_dialog.grab_set()
        
        progress_label = ttk.Label(progress_dialog, text="Analyzing files...")
        progress_label.pack(pady=20)
        progress_bar = ttk.Progressbar(progress_dialog, mode='determinate', maximum=len(files))
        progress_bar.pack(pady=10, padx=20, fill='x')
        
        def analyze_files():
            for i, file_path in enumerate(files):
                filename = os.path.basename(file_path)
                category = self.categorizer.categorize_file(filename)
                
                # Calculate confidence based on score
                if hasattr(self.categorizer, 'categorize_file_with_debug'):
                    _, debug_info = self.categorizer.categorize_file_with_debug(filename)
                    scores = debug_info.get('scores', {})
                    max_score = max(scores.values()) if scores else 0
                    confidence = min(100, max_score * 10)  # Convert to percentage
                else:
                    confidence = 75 if category else 0
                
                category_display = category or "Uncategorized"
                confidence_display = f"{confidence:.0f}%"
                
                file_data[filename] = {
                    'path': file_path,
                    'category': category,
                    'confidence': confidence
                }
                
                # Update UI in main thread
                dialog.after(0, lambda f=filename, c=category_display, conf=confidence_display: 
                            tree.insert('', 'end', values=(f, c, conf)))
                dialog.after(0, lambda: progress_bar.configure(value=i+1))
                dialog.after(0, lambda f=filename: progress_label.configure(text=f"Analyzing: {f[:40]}..."))
                
            dialog.after(0, lambda: progress_dialog.destroy())
        
        # Start analysis in background thread
        threading.Thread(target=analyze_files, daemon=True).start()
        
        # Category editing
        edit_frame = ttk.Frame(main_frame)
        edit_frame.pack(fill='x', pady=10)
        
        ttk.Label(edit_frame, text="Edit Category:").pack(side='left', padx=(0, 5))
        
        # Get all categories for combobox
        all_categories = []
        for main_cat, subcats in self.categorizer.get_categories().items():
            for subcat in subcats:
                all_categories.append(f"{main_cat}/{subcat}")
        all_categories.sort()
        all_categories.insert(0, "Uncategorized")
        
        category_var = tk.StringVar()
        category_combo = ttk.Combobox(edit_frame, textvariable=category_var, values=all_categories, width=40)
        category_combo.pack(side='left', padx=5)
        
        # Function to refresh category combobox
        def refresh_category_list():
            """Refresh the category combobox with updated categories."""
            updated_categories = []
            for main_cat, subcats in self.categorizer.get_categories().items():
                for subcat in subcats:
                    updated_categories.append(f"{main_cat}/{subcat}")
            updated_categories.sort()
            updated_categories.insert(0, "Uncategorized")
            category_combo['values'] = updated_categories
        
        def on_tree_select(event):
            selection = tree.selection()
            if selection:
                item = tree.item(selection[0])
                filename = item['values'][0]
                current_category = item['values'][1]
                category_var.set(current_category)
        
        def update_category():
            selection = tree.selection()
            if selection and category_var.get():
                item = tree.item(selection[0])
                filename = item['values'][0]
                new_category = category_var.get()
                
                # Update treeview
                tree.item(selection[0], values=(filename, new_category, "100%"))
                
                # Update file data
                file_data[filename]['category'] = new_category if new_category != "Uncategorized" else None
                file_data[filename]['confidence'] = 100
                
                # Learn from correction
                if new_category != "Uncategorized":
                    self.categorizer.learn_from_user_correction(filename, new_category)
        
        def create_new_category():
            """Show dialog to create a new category."""
            new_cat_dialog = tk.Toplevel(dialog)
            new_cat_dialog.title("Create New Category")
            new_cat_dialog.geometry("500x380")
            new_cat_dialog.transient(dialog)
            new_cat_dialog.grab_set()
            new_cat_dialog.resizable(True, True)
            new_cat_dialog.minsize(450, 350)
            
            # Center the dialog
            new_cat_dialog.geometry("+%d+%d" % (dialog.winfo_rootx() + 50, dialog.winfo_rooty() + 50))
            
            main_cat_frame = ttk.Frame(new_cat_dialog)
            main_cat_frame.pack(fill='x', padx=20, pady=20)
            
            ttk.Label(main_cat_frame, text="Main Category:").pack(anchor='w')
            
            # Get existing main categories
            existing_main_cats = list(self.categorizer.get_categories().keys())
            main_cat_var = tk.StringVar()
            main_cat_combo = ttk.Combobox(main_cat_frame, textvariable=main_cat_var, 
                                        values=existing_main_cats, width=40)
            main_cat_combo.pack(fill='x', pady=(5, 0))
            
            # Subcategory frame
            sub_cat_frame = ttk.Frame(new_cat_dialog)
            sub_cat_frame.pack(fill='x', padx=20, pady=(0, 20))
            
            ttk.Label(sub_cat_frame, text="Subcategory:").pack(anchor='w')
            sub_cat_var = tk.StringVar()
            sub_cat_entry = ttk.Entry(sub_cat_frame, textvariable=sub_cat_var, width=43)
            sub_cat_entry.pack(fill='x', pady=(5, 0))
            
            # Keywords frame
            keywords_frame = ttk.Frame(new_cat_dialog)
            keywords_frame.pack(fill='both', expand=True, padx=20, pady=(0, 20))
            
            ttk.Label(keywords_frame, text="Keywords (one per line):").pack(anchor='w')
            keywords_text = tk.Text(keywords_frame, height=6, width=50)
            keywords_text.pack(fill='both', expand=True, pady=(5, 0))
            
            # Scrollbar for keywords text
            keywords_scroll = ttk.Scrollbar(keywords_frame, orient="vertical", command=keywords_text.yview)
            keywords_scroll.pack(side="right", fill="y")
            keywords_text.configure(yscrollcommand=keywords_scroll.set)
            
            # Buttons
            button_frame = ttk.Frame(new_cat_dialog)
            button_frame.pack(fill='x', padx=20, pady=(0, 20))
            
            def create_category():
                main_cat = main_cat_var.get().strip()
                sub_cat = sub_cat_var.get().strip()
                keywords_content = keywords_text.get('1.0', tk.END).strip()
                
                if not main_cat or not sub_cat:
                    messagebox.showerror("Error", "Both main category and subcategory are required")
                    return
                
                # Validate category format
                if '/' in main_cat or '/' in sub_cat:
                    messagebox.showerror("Error", "Category names cannot contain '/' character")
                    return
                
                # Parse keywords (ignore placeholder text)
                keywords = []
                if keywords_content and not keywords_content.startswith("Enter keywords"):
                    keywords = [kw.strip() for kw in keywords_content.split('\n') 
                              if kw.strip() and not kw.strip().startswith("Examples:") 
                              and kw.strip() != "keyword1" 
                              and kw.strip() != "keyword phrase" 
                              and kw.strip() != "another keyword"]
                
                try:
                    # Add to categorizer
                    categories = self.categorizer.get_categories()
                    
                    if main_cat not in categories:
                        categories[main_cat] = {}
                    
                    if sub_cat in categories[main_cat]:
                        result = messagebox.askyesno("Category Exists", 
                                                   f"Subcategory '{sub_cat}' already exists in '{main_cat}'.\n\n"
                                                   "Do you want to add the keywords to the existing category?")
                        if not result:
                            return
                        
                        # Add keywords to existing category
                        existing_keywords = categories[main_cat][sub_cat]
                        for keyword in keywords:
                            if keyword not in existing_keywords:
                                existing_keywords.append(keyword)
                    else:
                        # Create new subcategory
                        categories[main_cat][sub_cat] = keywords if keywords else [sub_cat.lower()]
                    
                    # Save categories
                    self.categorizer.save_categories()
                    
                    # Refresh the combobox
                    refresh_category_list()
                    
                    # Set the new category in the combobox
                    new_category = f"{main_cat}/{sub_cat}"
                    category_var.set(new_category)
                    
                    # Release grab and destroy dialog first
                    new_cat_dialog.grab_release()
                    new_cat_dialog.destroy()
                    
                    # Show success message after dialog is closed
                    messagebox.showinfo("Success", f"Category '{new_category}' created successfully!")
                    
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to create category: {str(e)}")
            
            def cancel_create():
                new_cat_dialog.destroy()
            
            # Add help text
            help_text = ttk.Label(new_cat_dialog, 
                                text="Tip: Use Ctrl+Enter to create, Escape to cancel",
                                font=('TkDefaultFont', 8), 
                                foreground='gray')
            help_text.pack(pady=(0, 10))
            
            ttk.Button(button_frame, text="Create Category", command=create_category).pack(side='right', padx=(5, 0))
            ttk.Button(button_frame, text="Cancel", command=cancel_create).pack(side='right')
            
            # Add some example text and validation
            def on_main_cat_change(*args):
                """Show example subcategories when main category changes."""
                main_cat = main_cat_var.get()
                if main_cat in existing_main_cats:
                    existing_subcats = list(self.categorizer.get_categories()[main_cat].keys())
                    example_text = f"Examples: {', '.join(existing_subcats[:3])}"
                    if len(existing_subcats) > 3:
                        example_text += f" (and {len(existing_subcats) - 3} more)"
                    sub_cat_frame.children['!label2'].configure(text=example_text)
                else:
                    sub_cat_frame.children['!label2'].configure(text="Enter a descriptive subcategory name")
            
            # Add example label for subcategory
            example_label = ttk.Label(sub_cat_frame, text="Enter a descriptive subcategory name", 
                                    font=('TkDefaultFont', 8), foreground='gray')
            example_label.pack(anchor='w')
            
            main_cat_var.trace('w', on_main_cat_change)
            
            # Add placeholder text for keywords
            keywords_text.insert('1.0', "Enter keywords that should match this category...\n\nExamples:\nkeyword1\nkeyword phrase\nanother keyword")
            keywords_text.configure(foreground='gray')
            
            def on_keywords_focus_in(event):
                if keywords_text.get('1.0', tk.END).strip().startswith("Enter keywords"):
                    keywords_text.delete('1.0', tk.END)
                    keywords_text.configure(foreground='black')
            
            def on_keywords_focus_out(event):
                if not keywords_text.get('1.0', tk.END).strip():
                    keywords_text.insert('1.0', "Enter keywords that should match this category...\n\nExamples:\nkeyword1\nkeyword phrase\nanother keyword")
                    keywords_text.configure(foreground='gray')
            
            keywords_text.bind('<FocusIn>', on_keywords_focus_in)
            keywords_text.bind('<FocusOut>', on_keywords_focus_out)
            
            # Add keyboard shortcuts
            def on_key_press(event):
                if event.keysym == 'Return' and event.state & 4:  # Ctrl+Enter
                    create_category()
                elif event.keysym == 'Escape':
                    cancel_create()
            
            new_cat_dialog.bind('<Key>', on_key_press)
            
            # Focus on main category combo
            main_cat_combo.focus()
        
        tree.bind('<<TreeviewSelect>>', on_tree_select)
        ttk.Button(edit_frame, text="Update", command=update_category).pack(side='left', padx=5)
        ttk.Button(edit_frame, text="New Category", command=create_new_category).pack(side='left', padx=5)
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill='x', pady=10)
        
        def proceed_with_organization():
            dialog.destroy()
            # Start organization with the reviewed categorizations
            self.start_organization_with_categories(file_data, file_handler, source, dest)
        
        ttk.Button(button_frame, text="Proceed with Organization", 
                  command=proceed_with_organization).pack(side='right', padx=5)
        ttk.Button(button_frame, text="Cancel", 
                  command=dialog.destroy).pack(side='right', padx=5)
        
        # Keyboard shortcuts for sorting
        def on_key_press(event):
            if event.keysym == 'F1':
                sort_treeview('filename')
            elif event.keysym == 'F2':
                sort_treeview('category')  
            elif event.keysym == 'F3':
                sort_treeview('confidence')
        
        dialog.bind('<Key>', on_key_press)
        dialog.focus_set()  # Allow dialog to receive key events
        
        # Add sorting help text
        help_frame = ttk.Frame(main_frame)
        help_frame.pack(fill='x', pady=(0, 5))
        help_text = ttk.Label(help_frame, 
                            text="Tip: Click column headers to sort, or use F1 (Filename), F2 (Category), F3 (Confidence)",
                            font=('TkDefaultFont', 8), 
                            foreground='gray')
        help_text.pack()
        
        # Auto-resize columns
        def auto_resize():
            for col in columns:
                # Get current heading text (may include sort arrows)
                current_text = tree.heading(col)['text']
                base_text = current_text.replace(' ▲', '').replace(' ▼', '')
                min_width = max(100, len(base_text) * 10)
                tree.column(col, minwidth=min_width)
        
        dialog.after(100, auto_resize)
    
    def start_organization_with_categories(self, file_data, file_handler, source, dest):
        """Start organization using pre-reviewed categorizations."""
        self.organize_thread = threading.Thread(
            target=self._organize_with_categories, 
            args=(file_data, file_handler, source, dest),
            daemon=True
        )
        self.organize_thread.start()
    
    def _organize_with_categories(self, file_data, file_handler, source, dest):
        """Organize files using pre-reviewed categorizations."""
        try:
            self.root.after(0, lambda: self.log_message("Starting organization with reviewed categories..."))
            
            processed_count = 0
            error_count = 0
            total_files = len(file_data)
            
            for filename, data in file_data.items():
                try:
                    file_path = data['path']
                    category = data['category']
                    
                    if category:
                        # Create destination path
                        dest_subdir = os.path.join(dest, category.replace('/', os.sep))
                        
                        if not file_handler.exists(dest_subdir):
                            file_handler.create_directories(dest_subdir)
                        
                        dest_file = os.path.join(dest_subdir, filename)
                        
                        # Handle duplicates
                        if file_handler.exists(dest_file):
                            counter = 1
                            name, ext = os.path.splitext(filename)
                            while file_handler.exists(dest_file):
                                new_filename = f"{name}_{counter}{ext}"
                                dest_file = os.path.join(dest_subdir, new_filename)
                                counter += 1
                        
                        # Move or copy file
                        if self.move_files_var.get():
                            success = file_handler.move_file(file_path, dest_file)
                        else:
                            success = file_handler.copy_file(file_path, dest_file)
                        
                        if success:
                            processed_count += 1
                            self.root.after(0, lambda f=filename, c=category: 
                                          self.log_message(f"Processed: {f} -> {c}"))
                        else:
                            error_count += 1
                            self.root.after(0, lambda f=filename: 
                                          self.log_message(f"Error processing: {f}"))
                    else:
                        # Skip uncategorized files
                        self.root.after(0, lambda f=filename: 
                                      self.log_message(f"Skipped (uncategorized): {f}"))
                    
                    # Update progress
                    progress = ((processed_count + error_count) / total_files) * 100
                    self.root.after(0, lambda p=progress, f=filename: 
                                  self.update_progress(p, f"Processing: {f}"))
                
                except Exception as e:
                    error_count += 1
                    self.root.after(0, lambda f=filename, err=str(e): 
                                  self.log_message(f"Error with {f}: {err}"))
            
            # Final summary
            self.root.after(0, lambda: self.log_message(f"Organization completed: {processed_count} processed, {error_count} errors"))
            self.root.after(0, lambda: messagebox.showinfo("Complete", f"Organization completed!\n{processed_count} files processed\n{error_count} errors"))
            
        except Exception as e:
            self.root.after(0, lambda err=str(e): self.log_message(f"Organization failed: {err}"))
            self.root.after(0, lambda err=str(e): messagebox.showerror("Failed", f"Organization failed: {err}"))
        
    def _reset_files(self):
        """Background thread function to reset files."""
        try:
            source = self.source_path.get()
            dest = self.dest_path.get()
            
            # Create file handler if needed
            if self.conn_type.get() == "local":
                file_handler = LocalFileHandler()
            else:
                file_handler = self.file_handler
                
            if not file_handler:
                self.root.after(0, lambda: messagebox.showerror("Error", "No file handler available"))
                return
                
            # Log start of reset
            self.root.after(0, lambda: self.log_message("Starting file reset operation..."))
            
            moved_count = 0
            error_count = 0
            
            # Get all files recursively from destination
            all_files = []
            for root_dir, dirs, files in file_handler.walk(dest):
                for file in files:
                    file_path = os.path.join(root_dir, file).replace('\\', '/')
                    # Skip hidden config files
                    if not file.startswith('.'):
                        all_files.append(file_path)
            
            total_files = len(all_files)
            self.root.after(0, lambda: self.log_message(f"Found {total_files} files to reset"))
            
            # Move each file back to source
            for i, file_path in enumerate(all_files):
                try:
                    filename = os.path.basename(file_path)
                    source_path = os.path.join(source, filename).replace('\\', '/')
                    
                    # Handle filename conflicts by adding numbers
                    counter = 1
                    original_source_path = source_path
                    while file_handler.exists(source_path):
                        name, ext = os.path.splitext(filename)
                        new_filename = f"{name}_{counter}{ext}"
                        source_path = os.path.join(source, new_filename).replace('\\', '/')
                        counter += 1
                    
                    # Move the file
                    file_handler.move(file_path, source_path)
                    moved_count += 1
                    
                    # Update progress
                    progress = (i + 1) / total_files * 100
                    self.root.after(0, lambda p=progress, f=filename: self.update_progress(p, f"Reset: {f}"))
                    
                except Exception as e:
                    error_count += 1
                    self.root.after(0, lambda err=str(e), fp=file_path: self.log_message(f"Error moving {fp}: {err}"))
            
            # Clean up empty directories
            try:
                self._cleanup_empty_dirs(file_handler, dest)
            except Exception as e:
                self.root.after(0, lambda err=str(e): self.log_message(f"Error cleaning up directories: {err}"))
            
            # Final summary
            self.root.after(0, lambda: self.log_message(f"Reset completed: {moved_count} files moved, {error_count} errors"))
            self.root.after(0, lambda: messagebox.showinfo("Reset Complete", f"Reset completed successfully!\n{moved_count} files moved back to source\n{error_count} errors"))
            
        except Exception as e:
            self.root.after(0, lambda err=str(e): self.log_message(f"Reset failed: {err}"))
            self.root.after(0, lambda err=str(e): messagebox.showerror("Reset Failed", f"Reset operation failed: {err}"))
    
    def _cleanup_empty_dirs(self, file_handler, directory):
        """Recursively remove empty directories."""
        try:
            for root_dir, dirs, files in file_handler.walk(directory, topdown=False):
                # Skip the root directory itself
                if root_dir == directory:
                    continue
                    
                # Check if directory is empty (no files, no subdirs, or only hidden files)
                dir_contents = []
                try:
                    for item in file_handler.listdir(root_dir):
                        if not item.startswith('.'):  # Skip hidden files
                            dir_contents.append(item)
                except:
                    continue
                    
                if not dir_contents:
                    try:
                        file_handler.rmdir(root_dir)
                        self.root.after(0, lambda d=root_dir: self.log_message(f"Removed empty directory: {d}"))
                    except:
                        pass  # Directory not empty or other error
                        
        except Exception as e:
            self.root.after(0, lambda err=str(e): self.log_message(f"Error during directory cleanup: {err}"))
        
    def organize_files(self):
        self.stop_requested = False
        try:
            source = self.source_path.get()
            dest = self.dest_path.get()
            
            self.log_message(f"Starting organization from {source} to {dest}")
            
            # Get the appropriate file handler
            if self.conn_type.get() == "local":
                file_handler = LocalFileHandler()
            else:
                file_handler = self.file_handler
                
            if not file_handler:
                self.log_message("Error: No file handler available")
                messagebox.showerror("Error", "File system not available!")
                return
            
            files = file_handler.list_files(source, recursive=self.recursive_var.get())
            ebook_files = [f for f in files if self.is_ebook_file(f)]
            
            total_files = len(ebook_files)
            if total_files == 0:
                self.log_message("No ebook files found!")
                return
                
            self.log_message(f"Found {total_files} ebook files to process")
            
            for i, file_path in enumerate(ebook_files):
                if self.stop_requested:
                    break
                    
                self.process_file(file_path, dest, file_handler)
                
                progress = ((i + 1) / total_files) * 100
                self.progress_var.set(progress)
                self.status_var.set(f"Processing {i+1}/{total_files}: {os.path.basename(file_path)}")
                
            self.log_message("Organization complete!")
            self.status_var.set("Complete")
            
        except Exception as e:
            self.log_message(f"Error during organization: {str(e)}")
            messagebox.showerror("Error", f"Organization failed: {str(e)}")
            
    def process_file(self, file_path, dest_base, file_handler):
        try:
            filename = os.path.basename(file_path)
            self.log_message(f"Processing: {filename}")
            
            # Check for non-English characters if settings exist
            if hasattr(self, 'non_english_action') and hasattr(self, 'detect_cyrillic'):
                is_non_english, script_type = self.detect_non_english_characters(filename)
                if is_non_english:
                    self.log_message(f"Non-English characters detected in {filename}: {script_type}")
                    # Handle the file according to settings
                    should_continue = self.handle_non_english_file(file_path, file_handler)
                    if not should_continue:
                        return  # File was moved to isolation or deleted
            
            if self.duplicate_detector.is_duplicate(file_path, file_handler):
                choice = self.show_duplicate_dialog(filename)
                if choice == "skip":
                    self.log_message(f"Duplicate detected, skipping: {filename}")
                    return
                elif choice == "cancel":
                    self.stop_requested = True
                    return
                    
            # Try local categorization first, then online lookup
            category_path, book_info = self.categorizer.categorize_with_online_lookup(filename)
            if not category_path:
                # Get enhanced suggestions including online results
                suggestions = self.categorizer.get_enhanced_suggestions(filename)
                if suggestions:
                    category_path = self.show_enhanced_category_dialog(filename, suggestions)
                    if not category_path:
                        category_path = "Uncategorized"
                else:
                    category_path = "Uncategorized"
            elif book_info:
                # We got category from online lookup, log the book info
                self.log_message(f"  Online info: {book_info.get('title', 'Unknown')} by {', '.join(book_info.get('authors', ['Unknown']))}")
                
            dest_dir = os.path.join(dest_base, category_path)
            
            if self.create_structure_var.get():
                file_handler.create_directories(dest_dir)
                
            dest_file = os.path.join(dest_dir, filename)
            
            if file_handler.exists(dest_file):
                choice = self.show_overwrite_dialog(filename)
                if choice == "skip":
                    return
                elif choice == "rename":
                    dest_file = self.get_unique_filename(dest_dir, filename, file_handler)
                elif choice == "cancel":
                    self.stop_requested = True
                    return
                    
            if self.move_files_var.get():
                success = file_handler.move_file(file_path, dest_file)
                action = "Moved"
            else:
                success = file_handler.copy_file(file_path, dest_file)
                action = "Copied"
                
            if success:
                self.duplicate_detector.add_file(dest_file, file_handler)
                self.log_message(f"{action}: {filename} -> {category_path}")
            else:
                self.log_message(f"Failed to {action.lower()}: {filename}")
            
        except Exception as e:
            self.log_message(f"Error processing {filename}: {str(e)}")
            
    def show_duplicate_dialog(self, filename: str) -> str:
        dialog = tk.Toplevel(self.root)
        dialog.title("Duplicate File Detected")
        dialog.geometry("450x220")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        
        result = tk.StringVar(value="skip")
        
        ttk.Label(dialog, text=f"Duplicate file detected: {filename}").pack(pady=10)
        ttk.Label(dialog, text="What would you like to do?").pack(pady=5)
        
        ttk.Radiobutton(dialog, text="Skip this file", variable=result, value="skip").pack(anchor='w', padx=20, pady=2)
        ttk.Radiobutton(dialog, text="Process anyway", variable=result, value="process").pack(anchor='w', padx=20, pady=2)
        
        button_frame = ttk.Frame(dialog)
        button_frame.pack(pady=10)
        
        ttk.Button(button_frame, text="OK", command=dialog.destroy).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Cancel All", 
                  command=lambda: (result.set("cancel"), dialog.destroy())).pack(side='left', padx=5)
        
        dialog.wait_window()
        return result.get()
        
    def show_category_dialog(self, filename: str, suggestions: list) -> str:
        dialog = tk.Toplevel(self.root)
        dialog.title("Category Selection")
        dialog.geometry("550x350")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(True, True)
        dialog.minsize(450, 300)
        
        result = tk.StringVar()
        
        ttk.Label(dialog, text=f"Select category for: {filename}").pack(pady=10)
        
        listbox = tk.Listbox(dialog, height=8)
        listbox.pack(fill='both', expand=True, padx=10, pady=5)
        
        for category, score in suggestions:
            listbox.insert(tk.END, f"{category} (score: {score})")
            
        listbox.insert(tk.END, "Uncategorized")
        
        def on_select():
            selection = listbox.curselection()
            if selection:
                selected_text = listbox.get(selection[0])
                if selected_text == "Uncategorized":
                    result.set("Uncategorized")
                else:
                    result.set(selected_text.split(" (score:")[0])
            dialog.destroy()
            
        button_frame = ttk.Frame(dialog)
        button_frame.pack(pady=10)
        
        ttk.Button(button_frame, text="Select", command=on_select).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Skip", command=dialog.destroy).pack(side='left', padx=5)
        
        dialog.wait_window()
        return result.get()
        
    def show_enhanced_category_dialog(self, filename: str, suggestions: list) -> str:
        dialog = tk.Toplevel(self.root)
        dialog.title("Category Selection - Enhanced")
        dialog.geometry("700x500")
        dialog.transient(self.root)
        dialog.grab_set()
        
        result = tk.StringVar()
        
        main_frame = ttk.Frame(dialog)
        main_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Title
        ttk.Label(main_frame, text=f"Select category for: {os.path.basename(filename)}", 
                 font=('TkDefaultFont', 10, 'bold')).pack(pady=(0, 10))
        
        # Create notebook for different views
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill='both', expand=True)
        
        # Categories tab
        cat_frame = ttk.Frame(notebook)
        notebook.add(cat_frame, text="Categories")
        
        listbox = tk.Listbox(cat_frame, height=10)
        listbox.pack(fill='both', expand=True, padx=5, pady=5)
        
        category_data = []  # Store full category data
        
        for item in suggestions:
            if len(item) == 3:  # Enhanced suggestion with book info
                category, score, book_info = item
                if book_info:
                    display_text = f"{category} (confidence: {book_info.get('confidence', 0):.0%})"
                    if book_info.get('title'):
                        display_text += f" - {book_info['title']}"
                else:
                    display_text = f"{category} (score: {score})"
                category_data.append((category, book_info))
            else:  # Regular suggestion
                category, score = item[:2]
                display_text = f"{category} (score: {score})"
                category_data.append((category, None))
                
            listbox.insert(tk.END, display_text)
            
        listbox.insert(tk.END, "Uncategorized")
        category_data.append(("Uncategorized", None))
        
        # Book info tab (only if we have online info)
        info_frame = None
        has_online_info = any(item[1] for item in category_data if item[1])
        
        if has_online_info:
            info_frame = ttk.Frame(notebook)
            notebook.add(info_frame, text="Book Info")
            
            info_text = scrolledtext.ScrolledText(info_frame, height=15, wrap=tk.WORD)
            info_text.pack(fill='both', expand=True, padx=5, pady=5)
            
            def on_listbox_select(event):
                selection = listbox.curselection()
                if selection and info_frame:
                    idx = selection[0]
                    if idx < len(category_data):
                        _, book_info = category_data[idx]
                        if book_info:
                            info_text.delete(1.0, tk.END)
                            info_content = f"Title: {book_info.get('title', 'N/A')}\n"
                            info_content += f"Authors: {', '.join(book_info.get('authors', ['N/A']))}\n"
                            info_content += f"Publisher: {book_info.get('publisher', 'N/A')}\n"
                            info_content += f"Published: {book_info.get('publish_date', 'N/A')}\n"
                            info_content += f"ISBN: {book_info.get('isbn', 'N/A')}\n"
                            info_content += f"Confidence: {book_info.get('confidence', 0):.0%}\n\n"
                            
                            if book_info.get('description'):
                                info_content += f"Description:\n{book_info['description']}\n\n"
                            
                            if book_info.get('categories'):
                                info_content += f"Online Categories: {', '.join(book_info['categories'])}\n"
                                
                            info_text.insert(1.0, info_content)
                        else:
                            info_text.delete(1.0, tk.END)
                            info_text.insert(1.0, "No online information available for this suggestion.")
            
            listbox.bind('<<ListboxSelect>>', on_listbox_select)
        
        def on_select():
            selection = listbox.curselection()
            if selection:
                idx = selection[0]
                if idx < len(category_data):
                    category, _ = category_data[idx]
                    result.set(category)
            dialog.destroy()
            
        def on_online_lookup():
            try:
                self.status_var.set("Looking up book online...")
                self.root.update()
                
                if hasattr(self.categorizer, 'online_lookup') and self.categorizer.online_lookup:
                    book_info, suggested_category = self.categorizer.online_lookup.lookup_book(filename)
                    if suggested_category:
                        result.set(suggested_category)
                        dialog.destroy()
                    else:
                        messagebox.showinfo("Online Lookup", "No category suggestion found online.")
                else:
                    messagebox.showwarning("Online Lookup", "Online lookup not available.")
            except Exception as e:
                messagebox.showerror("Error", f"Online lookup failed: {str(e)}")
            finally:
                self.status_var.set("Ready")
            
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(pady=10)
        
        ttk.Button(button_frame, text="Select", command=on_select).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Online Lookup", command=on_online_lookup).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Skip", command=dialog.destroy).pack(side='left', padx=5)
        
        dialog.wait_window()
        return result.get()
        
    def show_overwrite_dialog(self, filename: str) -> str:
        dialog = tk.Toplevel(self.root)
        dialog.title("File Exists")
        dialog.geometry("450x220")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        
        result = tk.StringVar(value="skip")
        
        ttk.Label(dialog, text=f"File already exists: {filename}").pack(pady=10)
        ttk.Label(dialog, text="What would you like to do?").pack(pady=5)
        
        ttk.Radiobutton(dialog, text="Skip this file", variable=result, value="skip").pack(anchor='w', padx=20, pady=2)
        ttk.Radiobutton(dialog, text="Overwrite", variable=result, value="overwrite").pack(anchor='w', padx=20, pady=2)
        ttk.Radiobutton(dialog, text="Rename (add number)", variable=result, value="rename").pack(anchor='w', padx=20, pady=2)
        
        button_frame = ttk.Frame(dialog)
        button_frame.pack(pady=10)
        
        ttk.Button(button_frame, text="OK", command=dialog.destroy).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Cancel All", 
                  command=lambda: (result.set("cancel"), dialog.destroy())).pack(side='left', padx=5)
        
        dialog.wait_window()
        return result.get()
        
    def get_unique_filename(self, dest_dir: str, filename: str, file_handler) -> str:
        name, ext = os.path.splitext(filename)
        counter = 1
        
        while True:
            new_filename = f"{name}_{counter}{ext}"
            new_path = os.path.join(dest_dir, new_filename)
            
            if not file_handler.exists(new_path):
                return new_path
                
            counter += 1
            
    def is_ebook_file(self, filepath):
        ebook_extensions = {'.pdf', '.epub', '.mobi', '.azw', '.azw3', '.chm', '.djvu', 
                           '.fb2', '.html', '.htm', '.txt', '.rtf', '.doc', '.docx'}
        return Path(filepath).suffix.lower() in ebook_extensions
        
    def log_message(self, message):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        
        self.file_list.insert(tk.END, log_entry)
        self.file_list.see(tk.END)
        
        self.logger.info(message)
    
    # Settings Supporting Methods
    def detect_non_english_characters(self, filename):
        """Detect non-English characters in filename."""
        import unicodedata
        import re
        
        # Check for Cyrillic (if enabled)
        if self.detect_cyrillic.get() and re.search(r'[\u0400-\u04FF]', filename):
            return True, "Cyrillic"
        
        # Check for Asian characters (if enabled) 
        if self.detect_asian.get():
            # CJK Unified Ideographs, Hiragana, Katakana
            if re.search(r'[\u4e00-\u9fff\u3040-\u309f\u30a0-\u30ff]', filename):
                return True, "Asian (CJK)"
        
        # Check for Arabic/Hebrew (if enabled)
        if self.detect_arabic.get():
            if re.search(r'[\u0590-\u05FF\u0600-\u06FF\u0750-\u077F]', filename):
                return True, "Arabic/Hebrew"
        
        # Check for other non-Latin characters
        for char in filename:
            if ord(char) > 127:  # Non-ASCII
                script = unicodedata.name(char, '').split(' ')[0]
                if script not in ['LATIN', 'DIGIT', 'SPACE', 'HYPHEN', 'UNDERSCORE']:
                    return True, f"Other ({script})"
        
        return False, None
    
    def handle_non_english_file(self, file_path, file_handler):
        """Handle files with non-English characters based on settings."""
        action = self.non_english_action.get()
        
        if action == 'process':
            return True  # Continue normal processing
        
        elif action == 'isolate':
            # Move to isolation folder
            isolation_dir = self.isolation_path.get()
            if not os.path.isabs(isolation_dir):
                isolation_dir = os.path.join(self.src_path.get(), isolation_dir)
            
            # Create isolation directory if it doesn't exist
            file_handler.create_directories(isolation_dir)
            
            filename = os.path.basename(file_path)
            dest_path = os.path.join(isolation_dir, filename)
            
            # Handle duplicate names in isolation folder
            if file_handler.exists(dest_path):
                dest_path = self.get_unique_filename(isolation_dir, filename, file_handler)
            
            success = file_handler.move_file(file_path, dest_path)
            if success:
                self.log_message(f"Moved non-English file to isolation: {filename}")
            return False  # Don't continue normal processing
        
        elif action == 'delete':
            # Delete the file permanently
            try:
                if hasattr(file_handler, 'delete_file'):
                    file_handler.delete_file(file_path)
                else:
                    # Fallback for local files
                    import os
                    os.remove(file_path)
                filename = os.path.basename(file_path)
                self.log_message(f"Deleted non-English file: {filename}")
            except Exception as e:
                self.log_message(f"Failed to delete file {file_path}: {str(e)}")
            return False  # Don't continue processing
    
    def test_filename_detection(self):
        """Test the non-English character detection on a filename."""
        test_name = self.test_filename.get()
        if not test_name:
            self.test_result.set("Please enter a filename to test")
            return
        
        is_non_english, script_type = self.detect_non_english_characters(test_name)
        if is_non_english:
            action = self.non_english_action.get()
            action_text = {'process': 'process normally', 'isolate': 'move to isolation', 'delete': 'DELETE'}
            self.test_result.set(f"✓ Non-English detected: {script_type} - would {action_text[action]}")
        else:
            self.test_result.set("✓ No non-English characters detected - would process normally")
    
    def browse_isolation_folder(self):
        """Browse for isolation folder."""
        from tkinter import filedialog
        folder = filedialog.askdirectory(title="Select Isolation Folder")
        if folder:
            self.isolation_path.set(folder)
    
    def clear_hash_cache(self):
        """Clear the duplicate detection hash cache."""
        try:
            self.duplicate_detector.checksums.clear()
            self.duplicate_detector._save_checksums()
            messagebox.showinfo("Cache Cleared", "Hash cache has been cleared successfully.")
            self.log_message("Hash cache cleared")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to clear cache: {str(e)}")
    
    def show_cache_stats(self):
        """Show cache statistics dialog."""
        try:
            stats = self.duplicate_detector.get_statistics()
            
            dialog = tk.Toplevel(self.root)
            dialog.title("Cache Statistics")
            dialog.geometry("400x300")
            dialog.transient(self.root)
            
            stats_text = scrolledtext.ScrolledText(dialog, height=15, wrap=tk.WORD)
            stats_text.pack(fill='both', expand=True, padx=10, pady=10)
            
            cache_info = f"""Duplicate Detection Cache Statistics

Total Files: {stats['total_files']}
Duplicate Files: {stats['total_duplicates']}
Unique Files: {stats['unique_files']}

Potential Space Saved: {self.format_file_size(stats['potential_size_saved'])}

Cache File: {self.duplicate_detector.checksum_file}
Cache Exists: {'Yes' if os.path.exists(self.duplicate_detector.checksum_file) else 'No'}
"""
            
            if os.path.exists(self.duplicate_detector.checksum_file):
                cache_size = os.path.getsize(self.duplicate_detector.checksum_file)
                cache_info += f"Cache Size: {self.format_file_size(cache_size)}\n"
                
                # Last modified
                from datetime import datetime
                mtime = os.path.getmtime(self.duplicate_detector.checksum_file)
                last_modified = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
                cache_info += f"Last Modified: {last_modified}\n"
            
            stats_text.insert(tk.END, cache_info)
            stats_text.configure(state='disabled')
            
            ttk.Button(dialog, text="Close", command=dialog.destroy).pack(pady=10)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to get cache statistics: {str(e)}")
    
    def browse_config_file(self):
        """Browse for custom config file location."""
        from tkinter import filedialog
        file = filedialog.asksaveasfilename(
            title="Select Config File Location",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if file:
            self.custom_config_path.set(file)
    
    def backup_settings(self):
        """Backup current settings to a file."""
        from tkinter import filedialog
        import shutil
        
        backup_file = filedialog.asksaveasfilename(
            title="Save Settings Backup",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if backup_file:
            try:
                current_config = getattr(self.config, 'config_file', 'config.json')
                shutil.copy2(current_config, backup_file)
                messagebox.showinfo("Backup Complete", f"Settings backed up to:\n{backup_file}")
                self.log_message(f"Settings backed up to: {backup_file}")
            except Exception as e:
                messagebox.showerror("Backup Failed", f"Failed to backup settings: {str(e)}")
    
    def restore_settings(self):
        """Restore settings from a backup file."""
        from tkinter import filedialog
        import shutil
        
        backup_file = filedialog.askopenfilename(
            title="Select Settings Backup File",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if backup_file:
            result = messagebox.askyesno(
                "Restore Settings",
                "This will overwrite your current settings. Continue?"
            )
            
            if result:
                try:
                    current_config = getattr(self.config, 'config_file', 'config.json')
                    shutil.copy2(backup_file, current_config)
                    
                    # Reload config
                    self.config = ConfigManager()
                    self.load_settings()
                    
                    messagebox.showinfo("Restore Complete", "Settings restored successfully.\nRestart the application to apply all changes.")
                    self.log_message(f"Settings restored from: {backup_file}")
                except Exception as e:
                    messagebox.showerror("Restore Failed", f"Failed to restore settings: {str(e)}")
    
    def reset_settings_to_defaults(self):
        """Reset all settings to default values."""
        result = messagebox.askyesno(
            "Reset Settings",
            "This will reset ALL settings to default values. Continue?"
        )
        
        if result:
            try:
                # Clear current config
                self.config.config.clear()
                self.config._save_config()
                
                # Reload with defaults
                self.config = ConfigManager()
                self.load_settings()
                
                messagebox.showinfo("Reset Complete", "All settings have been reset to defaults.")
                self.log_message("Settings reset to defaults")
            except Exception as e:
                messagebox.showerror("Reset Failed", f"Failed to reset settings: {str(e)}")
    
    def apply_settings(self):
        """Apply current settings without saving to file."""
        try:
            self.settings_status.set("Applying settings...")
            
            # Update duplicate detector settings
            if hasattr(self, 'duplicate_method'):
                # This would require implementing different hash methods in duplicate_detector
                pass
            
            # Update file handling settings
            # These are applied when processing files
            
            self.settings_status.set("Settings applied successfully!")
            self.root.after(3000, lambda: self.settings_status.set(""))
            
        except Exception as e:
            self.settings_status.set(f"Error: {str(e)}")
            messagebox.showerror("Apply Failed", f"Failed to apply settings: {str(e)}")
    
    def save_and_apply_settings(self):
        """Save current settings to config file and apply them."""
        try:
            self.settings_status.set("Saving settings...")
            
            # Save all settings to config
            settings_data = {
                'file_handling.non_english_action': self.non_english_action.get(),
                'file_handling.isolation_folder': self.isolation_path.get(),
                'file_handling.detect_cyrillic': self.detect_cyrillic.get(),
                'file_handling.detect_asian': self.detect_asian.get(),
                'file_handling.detect_arabic': self.detect_arabic.get(),
                'duplicate_detection.method': self.duplicate_method.get(),
                'duplicate_detection.cache_hashes': self.cache_hashes.get(),
                'duplicate_detection.verify_on_startup': self.verify_on_startup.get(),
                'config.location_preference': self.config_location.get(),
                'config.custom_path': self.custom_config_path.get(),
                'performance.max_threads': self.max_threads.get(),
                'performance.preload_categories': self.preload_categories.get(),
                'performance.cache_file_info': self.cache_file_info.get(),
                'performance.network_timeout': self.network_timeout.get(),
                'performance.retry_attempts': self.retry_attempts.get(),
            }
            
            for key, value in settings_data.items():
                self.config.set(key, value)
            
            self.config._save_config()
            
            # Apply settings
            self.apply_settings()
            
            self.settings_status.set("Settings saved and applied successfully!")
            self.root.after(3000, lambda: self.settings_status.set(""))
            self.log_message("Settings saved and applied")
            
        except Exception as e:
            self.settings_status.set(f"Error: {str(e)}")
            messagebox.showerror("Save Failed", f"Failed to save settings: {str(e)}")
    
    def restore_default_settings(self):
        """Restore settings in the UI to default values."""
        result = messagebox.askyesno(
            "Restore Defaults",
            "This will restore the settings in this dialog to default values (not saved until you click Save). Continue?"
        )
        
        if result:
            try:
                # Restore UI elements to defaults
                self.non_english_action.set('process')
                self.isolation_path.set('non_english_files')
                self.detect_cyrillic.set(True)
                self.detect_asian.set(True)
                self.detect_arabic.set(True)
                self.duplicate_method.set('sha256')
                self.cache_hashes.set(True)
                self.verify_on_startup.set(False)
                self.config_location.set('source')
                self.custom_config_path.set('')
                self.max_threads.set(4)
                self.preload_categories.set(True)
                self.cache_file_info.set(True)
                self.network_timeout.set(30)
                self.retry_attempts.set(3)
                
                self.settings_status.set("UI restored to defaults (not saved)")
                self.root.after(3000, lambda: self.settings_status.set(""))
                
            except Exception as e:
                messagebox.showerror("Restore Failed", f"Failed to restore defaults: {str(e)}")


def main():
    root = tk.Tk()
    app = BookOrganizerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()