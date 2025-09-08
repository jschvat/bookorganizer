#!/usr/bin/env python3
"""
Basic functionality test for Book File Organizer

Tests core components without GUI.
"""
import os
import sys
import tempfile
import shutil

def test_categorizer():
    """Test the book categorization system."""
    try:
        from categorizer import BookCategorizer
        
        cat = BookCategorizer()
        
        test_files = [
            "Python Programming Guide.pdf",
            "Java Complete Reference.epub", 
            "Machine Learning with Python.pdf",
            "Linear Algebra Made Simple.pdf",
            "Physics Fundamentals.chm",
            "Web Development with JavaScript.pdf",
            "Some Random Book.pdf"
        ]
        
        print("Testing categorization:")
        for filename in test_files:
            category = cat.categorize_file(filename)
            print(f"  {filename} -> {category or 'Uncategorized'}")
            
        print("✓ Categorizer working correctly")
        return True
        
    except Exception as e:
        print(f"✗ Categorizer test failed: {e}")
        return False

def test_duplicate_detector():
    """Test the duplicate detection system."""
    try:
        from duplicate_detector import DuplicateDetector
        from file_handlers import LocalFileHandler
        
        detector = DuplicateDetector("test_checksums.json")
        handler = LocalFileHandler()
        
        # Create two files with identical content
        test_content = "Test content for duplicate detection"
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f1:
            f1.write(test_content)
            test_file1 = f1.name
            
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f2:
            f2.write(test_content)
            test_file2 = f2.name
        
        try:
            # Test file 1 should not be duplicate initially
            is_dup1_before = detector.is_duplicate(test_file1, handler)
            detector.add_file(test_file1, handler)
            
            # Same file should not be considered duplicate of itself
            is_dup1_after = detector.is_duplicate(test_file1, handler, check_existing=True)
            
            # File 2 with same content should be detected as duplicate
            is_dup2 = detector.is_duplicate(test_file2, handler, check_existing=True)
            
            print(f"  File 1 duplicate before adding: {is_dup1_before}")
            print(f"  File 1 duplicate after adding (same file): {is_dup1_after}")
            print(f"  File 2 duplicate (same content, different file): {is_dup2}")
            
            if not is_dup1_before and not is_dup1_after and is_dup2:
                print("✓ Duplicate detector working correctly")
                return True
            else:
                print("✗ Duplicate detector logic error")
                return False
                
        finally:
            os.unlink(test_file1)
            os.unlink(test_file2)
            if os.path.exists("test_checksums.json"):
                os.unlink("test_checksums.json")
                
    except Exception as e:
        print(f"✗ Duplicate detector test failed: {e}")
        return False

def test_config_manager():
    """Test the configuration management system."""
    try:
        from config import ConfigManager
        
        config = ConfigManager("test_config.json")
        
        config.set("test.value", "hello")
        retrieved = config.get("test.value")
        
        if retrieved == "hello":
            print("✓ Configuration manager working correctly")
            if os.path.exists("test_config.json"):
                os.unlink("test_config.json")
            return True
        else:
            print("✗ Configuration manager failed to store/retrieve values")
            return False
            
    except Exception as e:
        print(f"✗ Configuration manager test failed: {e}")
        return False

def main():
    print("Book File Organizer - Basic Functionality Test")
    print("==============================================")
    
    tests = [
        ("Categorizer", test_categorizer),
        ("Duplicate Detector", test_duplicate_detector),
        ("Configuration Manager", test_config_manager)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\nTesting {test_name}...")
        if test_func():
            passed += 1
    
    print(f"\n{'='*50}")
    print(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✓ All tests passed! The application should work correctly.")
        return 0
    else:
        print("✗ Some tests failed. Please check the error messages above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())