#!/usr/bin/env python3
"""
Command-line version of the Book File Organizer

This version works without GUI dependencies for testing and automated usage.
"""
import os
import sys
import argparse
from pathlib import Path

# Import our core modules
from file_handlers import LocalFileHandler
from categorizer import BookCategorizer
from duplicate_detector import DuplicateDetector


def organize_books(source_dir, dest_dir, recursive=True, move_files=False, dry_run=False, enable_online_lookup=True, scan_only=False):
    """
    Organize books from source to destination directory.
    
    Args:
        source_dir: Source directory path
        dest_dir: Destination directory path
        recursive: Process subdirectories recursively
        move_files: Move files instead of copying
        dry_run: Show what would be done without actually doing it
    """
    print(f"Book File Organizer - CLI Version")
    print(f"{'='*50}")
    print(f"Source: {source_dir}")
    print(f"Destination: {dest_dir}")
    print(f"Mode: {'MOVE' if move_files else 'COPY'}")
    print(f"Recursive: {recursive}")
    print(f"Dry run: {dry_run}")
    print()
    
    # Initialize components
    file_handler = LocalFileHandler()
    categorizer = BookCategorizer(enable_online_lookup=enable_online_lookup, source_directory=source_dir)
    duplicate_detector = DuplicateDetector(source_directory=source_dir)
    
    if enable_online_lookup:
        print("Online lookup enabled - unknown books will be looked up automatically")
    else:
        print("Online lookup disabled - using local categorization only")
    
    # Supported ebook extensions
    ebook_extensions = {'.pdf', '.epub', '.mobi', '.azw', '.azw3', '.chm', '.djvu', 
                       '.fb2', '.html', '.htm', '.txt', '.rtf', '.doc', '.docx'}
    
    # Find all ebook files
    print("Scanning for ebook files...")
    files = file_handler.list_files(source_dir, recursive=recursive)
    ebook_files = [f for f in files if Path(f).suffix.lower() in ebook_extensions]
    
    if not ebook_files:
        print("No ebook files found!")
        return 0
    
    print(f"Found {len(ebook_files)} ebook files to process")
    print()
    
    # If scan-only mode, show detailed preview and exit
    if scan_only:
        return show_scan_preview(ebook_files, categorizer, source_dir, recursive)
    
    processed = 0
    skipped = 0
    errors = 0
    
    for i, file_path in enumerate(ebook_files, 1):
        filename = os.path.basename(file_path)
        print(f"[{i}/{len(ebook_files)}] Processing: {filename}")
        
        try:
            # Check for duplicates
            if duplicate_detector.is_duplicate(file_path, file_handler):
                print(f"  -> SKIPPED (duplicate)")
                skipped += 1
                continue
            
            # Try enhanced categorization with online lookup
            category_path, book_info = categorizer.categorize_with_online_lookup(filename)
            if not category_path:
                category_path = "Uncategorized"
            elif book_info:
                print(f"  -> Online info: {book_info.get('title', 'Unknown')} by {', '.join(book_info.get('authors', ['Unknown']))}")
                print(f"     Confidence: {book_info.get('confidence', 0):.0%}")
            
            dest_dir_full = os.path.join(dest_dir, category_path)
            dest_file = os.path.join(dest_dir_full, filename)
            
            print(f"  -> Category: {category_path}")
            
            if dry_run:
                print(f"  -> Would {'move' if move_files else 'copy'} to: {dest_file}")
                processed += 1
                continue
            
            # Create destination directory
            if not file_handler.create_directories(dest_dir_full):
                print(f"  -> ERROR: Could not create directory {dest_dir_full}")
                errors += 1
                continue
            
            # Handle file exists
            if file_handler.exists(dest_file):
                # Simple rename strategy for CLI
                name, ext = os.path.splitext(filename)
                counter = 1
                while file_handler.exists(os.path.join(dest_dir_full, f"{name}_{counter}{ext}")):
                    counter += 1
                dest_file = os.path.join(dest_dir_full, f"{name}_{counter}{ext}")
                print(f"  -> File exists, renaming to: {os.path.basename(dest_file)}")
            
            # Move or copy the file
            if move_files:
                success = file_handler.move_file(file_path, dest_file)
                action = "moved"
            else:
                success = file_handler.copy_file(file_path, dest_file)
                action = "copied"
            
            if success:
                duplicate_detector.add_file(dest_file, file_handler)
                print(f"  -> Successfully {action}")
                processed += 1
            else:
                print(f"  -> ERROR: Failed to {action[:-1]} file")
                errors += 1
                
        except Exception as e:
            print(f"  -> ERROR: {str(e)}")
            errors += 1
    
    print()
    print(f"{'='*50}")
    print(f"Organization complete!")
    print(f"Processed: {processed}")
    print(f"Skipped: {skipped}")
    print(f"Errors: {errors}")
    
    return 0 if errors == 0 else 1


def main():
    parser = argparse.ArgumentParser(description='Organize ebook files automatically')
    parser.add_argument('source', help='Source directory containing ebooks')
    parser.add_argument('destination', nargs='?', help='Destination directory for organized books (not required with --scan-only)')
    parser.add_argument('-r', '--recursive', action='store_true', default=True,
                       help='Process subdirectories recursively (default: True)')
    parser.add_argument('-m', '--move', action='store_true', 
                       help='Move files instead of copying')
    parser.add_argument('-n', '--dry-run', action='store_true',
                       help='Show what would be done without actually doing it')
    parser.add_argument('--no-recursive', action='store_true',
                       help='Do not process subdirectories')
    parser.add_argument('--no-online-lookup', action='store_true',
                       help='Disable online book lookup (faster but less accurate for unknown books)')
    parser.add_argument('--scan-only', action='store_true',
                       help='Only scan and preview files, do not organize them')
    
    args = parser.parse_args()
    
    # Validate directories
    if not os.path.exists(args.source):
        print(f"Error: Source directory '{args.source}' does not exist")
        return 1
    
    if not os.path.isdir(args.source):
        print(f"Error: Source '{args.source}' is not a directory")
        return 1
        
    # For non-scan modes, destination is required
    if not args.scan_only and not args.destination:
        print(f"Error: Destination directory is required unless using --scan-only")
        return 1
    
    # Handle recursive flag
    recursive = args.recursive and not args.no_recursive
    
    return organize_books(
        args.source, 
        args.destination if not args.scan_only else "",
        recursive=recursive,
        move_files=args.move,
        dry_run=args.dry_run,
        enable_online_lookup=not args.no_online_lookup,
        scan_only=args.scan_only
    )


def show_scan_preview(ebook_files, categorizer, source_dir, recursive):
    """Show a detailed preview of the ebook files found."""
    print(f"SCAN RESULTS")
    print(f"{'='*60}")
    print(f"Source Directory: {source_dir}")
    print(f"Recursive Scan: {'Yes' if recursive else 'No'}")
    print(f"Total Ebook Files: {len(ebook_files)}")
    print()
    
    # Gather statistics
    category_stats = {}
    extension_stats = {}
    directory_stats = {}
    
    print("FILES FOUND:")
    print("-" * 80)
    print(f"{'FILENAME':<40} {'TYPE':<8} {'PREDICTED CATEGORY':<25} {'DIRECTORY'}")
    print("-" * 80)
    
    for file_path in ebook_files:
        filename = os.path.basename(file_path)
        directory = os.path.dirname(file_path)
        extension = Path(file_path).suffix.lower()
        
        # Predict category
        predicted_category = categorizer.categorize_file(filename) or "Uncategorized"
        
        # Update statistics
        category_stats[predicted_category] = category_stats.get(predicted_category, 0) + 1
        extension_stats[extension] = extension_stats.get(extension, 0) + 1  
        directory_stats[directory] = directory_stats.get(directory, 0) + 1
        
        # Truncate long names for display
        display_filename = filename[:37] + "..." if len(filename) > 40 else filename
        display_category = predicted_category[:22] + "..." if len(predicted_category) > 25 else predicted_category
        display_directory = directory[:25] + "..." if len(directory) > 28 else directory
        
        print(f"{display_filename:<40} {extension.upper():<8} {display_category:<25} {display_directory}")
    
    print("-" * 80)
    print()
    
    # Show statistics
    print("SUMMARY BY FILE TYPE:")
    print("-" * 30)
    for ext, count in sorted(extension_stats.items(), key=lambda x: x[1], reverse=True):
        percentage = (count / len(ebook_files)) * 100
        print(f"{ext.upper():>8}: {count:>4} files ({percentage:>5.1f}%)")
    
    print()
    print("SUMMARY BY PREDICTED CATEGORY:")
    print("-" * 40)
    for category, count in sorted(category_stats.items(), key=lambda x: x[1], reverse=True):
        percentage = (count / len(ebook_files)) * 100
        display_category = category[:35] + "..." if len(category) > 38 else category
        print(f"{display_category:>38}: {count:>4} files ({percentage:>5.1f}%)")
    
    print()
    print("SUMMARY BY DIRECTORY:")
    print("-" * 50)
    top_directories = sorted(directory_stats.items(), key=lambda x: x[1], reverse=True)[:10]
    for directory, count in top_directories:
        percentage = (count / len(ebook_files)) * 100
        display_dir = directory[:43] + "..." if len(directory) > 46 else directory
        print(f"{display_dir:>46}: {count:>4} files ({percentage:>5.1f}%)")
    
    if len(directory_stats) > 10:
        remaining = len(directory_stats) - 10
        print(f"{'... and ' + str(remaining) + ' more directories':>46}")
    
    print()
    print("📖 Ready to organize these files!")
    print("   Run without --scan-only to begin organization.")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())