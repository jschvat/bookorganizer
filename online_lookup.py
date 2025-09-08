import re
import json
import logging
import requests
import time
from typing import Dict, Optional, List, Tuple
from urllib.parse import quote
from dataclasses import dataclass


@dataclass
class BookInfo:
    title: str = ""
    authors: List[str] = None
    genres: List[str] = None
    categories: List[str] = None
    description: str = ""
    isbn: str = ""
    publisher: str = ""
    publish_date: str = ""
    language: str = ""
    confidence: float = 0.0
    
    def __post_init__(self):
        if self.authors is None:
            self.authors = []
        if self.genres is None:
            self.genres = []
        if self.categories is None:
            self.categories = []


class OnlineBookLookup:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'BookOrganizer/1.0 (Educational Purpose)'
        })
        
        # Rate limiting
        self.last_request_time = 0
        self.min_request_interval = 1.0  # 1 second between requests
        
    def _rate_limit(self):
        """Implement rate limiting to be respectful to APIs."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < self.min_request_interval:
            time.sleep(self.min_request_interval - time_since_last)
        self.last_request_time = time.time()
        
    def _extract_title_from_filename(self, filename: str) -> str:
        """Extract a clean title from filename."""
        # Remove file extension
        title = re.sub(r'\.[^.]+$', '', filename)
        
        # Remove common patterns
        title = re.sub(r'\(.*?\)', '', title)  # Remove parentheses content
        title = re.sub(r'\[.*?\]', '', title)  # Remove brackets content
        title = re.sub(r'\d{4}', '', title)    # Remove years
        title = re.sub(r'[_\-\.]+', ' ', title)  # Replace separators with spaces
        title = re.sub(r'\s+', ' ', title)     # Normalize whitespace
        
        # Remove common ebook-related words
        unwanted = ['pdf', 'epub', 'mobi', 'ebook', 'book', 'complete', 'guide', 'manual']
        for word in unwanted:
            title = re.sub(rf'\b{word}\b', '', title, flags=re.IGNORECASE)
            
        return title.strip()
        
    def lookup_google_books(self, title: str, author: str = "") -> Optional[BookInfo]:
        """Lookup book information using Google Books API."""
        try:
            self._rate_limit()
            
            # Build search query
            query_parts = []
            if title:
                query_parts.append(f'intitle:"{title}"')
            if author:
                query_parts.append(f'inauthor:"{author}"')
                
            if not query_parts:
                return None
                
            query = ' '.join(query_parts)
            url = f"https://www.googleapis.com/books/v1/volumes?q={quote(query)}&maxResults=1"
            
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if 'items' not in data or not data['items']:
                return None
                
            item = data['items'][0]
            volume_info = item.get('volumeInfo', {})
            
            book_info = BookInfo()
            book_info.title = volume_info.get('title', '')
            book_info.authors = volume_info.get('authors', [])
            book_info.description = volume_info.get('description', '')
            book_info.publisher = volume_info.get('publisher', '')
            book_info.publish_date = volume_info.get('publishedDate', '')
            book_info.language = volume_info.get('language', '')
            book_info.categories = volume_info.get('categories', [])
            
            # Extract ISBN
            identifiers = volume_info.get('industryIdentifiers', [])
            for identifier in identifiers:
                if identifier.get('type') in ['ISBN_10', 'ISBN_13']:
                    book_info.isbn = identifier.get('identifier', '')
                    break
                    
            # Set confidence based on title match
            if title.lower() in book_info.title.lower():
                book_info.confidence = 0.8
            else:
                book_info.confidence = 0.5
                
            self.logger.info(f"Found book info via Google Books: {book_info.title}")
            return book_info
            
        except Exception as e:
            self.logger.error(f"Error looking up book via Google Books: {e}")
            return None
            
    def lookup_openlibrary(self, title: str, author: str = "") -> Optional[BookInfo]:
        """Lookup book information using OpenLibrary API."""
        try:
            self._rate_limit()
            
            # Build search query
            query_parts = []
            if title:
                query_parts.append(title)
            if author:
                query_parts.append(author)
                
            if not query_parts:
                return None
                
            query = ' '.join(query_parts)
            url = f"https://openlibrary.org/search.json?q={quote(query)}&limit=1"
            
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if 'docs' not in data or not data['docs']:
                return None
                
            doc = data['docs'][0]
            
            book_info = BookInfo()
            book_info.title = doc.get('title', '')
            book_info.authors = doc.get('author_name', [])
            book_info.publisher = ', '.join(doc.get('publisher', [])[:1])  # First publisher
            book_info.publish_date = str(doc.get('first_publish_year', ''))
            book_info.language = ', '.join(doc.get('language', [])[:1])  # First language
            
            # OpenLibrary uses 'subject' for categories/genres
            subjects = doc.get('subject', [])[:5]  # Limit to first 5 subjects
            book_info.categories = subjects
            book_info.genres = subjects
            
            # Extract ISBN
            isbns = doc.get('isbn', [])
            if isbns:
                book_info.isbn = isbns[0]
                
            # Set confidence based on title match
            if title.lower() in book_info.title.lower():
                book_info.confidence = 0.7
            else:
                book_info.confidence = 0.4
                
            self.logger.info(f"Found book info via OpenLibrary: {book_info.title}")
            return book_info
            
        except Exception as e:
            self.logger.error(f"Error looking up book via OpenLibrary: {e}")
            return None
            
    def categorize_from_book_info(self, book_info: BookInfo) -> Optional[str]:
        """Attempt to categorize a book based on its online information."""
        category_mappings = {
            # Fiction genres
            'fiction': 'Fiction',
            'science fiction': 'Fiction/Science Fiction',
            'fantasy': 'Fiction/Fantasy',
            'mystery': 'Fiction/Mystery',
            'thriller': 'Fiction/Thriller',
            'horror': 'Fiction/Horror',
            'romance': 'Fiction/Romance',
            'historical fiction': 'Fiction/Historical Fiction',
            'literary fiction': 'Fiction/Literary Fiction',
            'young adult': 'Fiction/Young Adult',
            'children': 'Fiction/Children\'s Books',
            'adventure': 'Fiction/Adventure',
            'western': 'Fiction/Western',
            'drama': 'Fiction/Drama',
            
            # Non-fiction categories
            'biography': 'Non-Fiction/Biography',
            'autobiography': 'Non-Fiction/Biography',
            'memoir': 'Non-Fiction/Biography',
            'history': 'Non-Fiction/History',
            'science': 'Non-Fiction/Science',
            'self-help': 'Non-Fiction/Self-Help',
            'philosophy': 'Non-Fiction/Philosophy',
            'religion': 'Non-Fiction/Religion & Spirituality',
            'travel': 'Non-Fiction/Travel',
            'true crime': 'Non-Fiction/True Crime',
            'politics': 'Non-Fiction/Politics',
            'health': 'Non-Fiction/Health & Fitness',
            'cooking': 'Non-Fiction/Cooking',
            'nature': 'Non-Fiction/Nature',
            
            # Programming/Technical
            'computer': 'Programming/General',
            'programming': 'Programming/General',
            'python': 'Programming/Python',
            'java': 'Programming/Java',
            'javascript': 'Programming/JavaScript',
            'web development': 'Programming/Web Development',
            
            # Reference
            'reference': 'Reference/General',
            'dictionary': 'Reference/Dictionaries',
            'encyclopedia': 'Reference/Encyclopedias',
            'textbook': 'Reference/Textbooks',
            'manual': 'Reference/Manuals'
        }
        
        # Combine all available text for analysis
        text_to_analyze = []
        text_to_analyze.extend(book_info.categories)
        text_to_analyze.extend(book_info.genres)
        if book_info.description:
            text_to_analyze.append(book_info.description.lower())
        if book_info.title:
            text_to_analyze.append(book_info.title.lower())
            
        combined_text = ' '.join(text_to_analyze).lower()
        
        # Find the best matching category
        best_category = None
        best_score = 0
        
        for keyword, category in category_mappings.items():
            if keyword in combined_text:
                # Score based on keyword frequency and specificity
                score = combined_text.count(keyword) * len(keyword)
                if score > best_score:
                    best_score = score
                    best_category = category
                    
        return best_category
        
    def lookup_book(self, filename: str, title_hint: str = "", author_hint: str = "") -> Tuple[Optional[BookInfo], Optional[str]]:
        """
        Comprehensive book lookup that tries multiple sources.
        
        Returns:
            Tuple of (BookInfo, suggested_category)
        """
        if not title_hint:
            title_hint = self._extract_title_from_filename(filename)
            
        if not title_hint:
            return None, None
            
        self.logger.info(f"Looking up book: {title_hint}")
        
        # Try Google Books API first
        book_info = self.lookup_google_books(title_hint, author_hint)
        
        # If that fails, try OpenLibrary
        if not book_info or book_info.confidence < 0.5:
            backup_info = self.lookup_openlibrary(title_hint, author_hint)
            if backup_info and (not book_info or backup_info.confidence > book_info.confidence):
                book_info = backup_info
                
        if not book_info:
            return None, None
            
        # Try to categorize based on the found information
        suggested_category = self.categorize_from_book_info(book_info)
        
        return book_info, suggested_category
        
    def batch_lookup(self, filenames: List[str], max_lookups: int = 10) -> Dict[str, Tuple[Optional[BookInfo], Optional[str]]]:
        """
        Perform batch lookup for multiple files.
        
        Args:
            filenames: List of filenames to look up
            max_lookups: Maximum number of online lookups to perform
            
        Returns:
            Dict mapping filename to (BookInfo, suggested_category)
        """
        results = {}
        lookup_count = 0
        
        for filename in filenames:
            if lookup_count >= max_lookups:
                self.logger.info(f"Reached maximum lookup limit ({max_lookups})")
                break
                
            try:
                book_info, category = self.lookup_book(filename)
                results[filename] = (book_info, category)
                
                if book_info:  # Only count successful lookups toward the limit
                    lookup_count += 1
                    
            except Exception as e:
                self.logger.error(f"Error looking up {filename}: {e}")
                results[filename] = (None, None)
                
        return results