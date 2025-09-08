import os
import re
from typing import Dict, List, Optional, Tuple
import json
from pathlib import Path
import logging

# Optional import for online lookup
try:
    from online_lookup import OnlineBookLookup
    ONLINE_LOOKUP_AVAILABLE = True
except ImportError:
    ONLINE_LOOKUP_AVAILABLE = False


class ImprovedBookCategorizer:
    """
    Improved book categorizer with better accuracy and debugging capabilities.
    """
    
    def __init__(self, config_file: str = "categories_improved.json", enable_online_lookup: bool = True):
        self.config_file = config_file
        self.categories = self._load_categories()
        self.logger = logging.getLogger(__name__)
        
        # Initialize online lookup if available and enabled
        self.online_lookup = None
        if enable_online_lookup and ONLINE_LOOKUP_AVAILABLE:
            try:
                self.online_lookup = OnlineBookLookup()
                self.logger.info("Online lookup enabled")
            except Exception as e:
                self.logger.warning(f"Failed to initialize online lookup: {e}")
                
        # Create negative keywords to prevent misclassification
        self.negative_keywords = {
            "Programming": ["veterinary", "medicine", "medical", "animal", "bird", "avian", 
                           "pathology", "disease", "pharmacology", "clinical", "surgery",
                           "therapy", "treatment", "diagnosis", "biology", "ecology"]
        }
        
    def _load_categories(self) -> Dict[str, Dict[str, List[str]]]:
        """Load categories with improved keyword matching."""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                pass
                
        return self._get_improved_categories()
        
    def _get_improved_categories(self) -> Dict[str, Dict[str, List[str]]]:
        """Enhanced categories with better keyword precision."""
        return {
            "Programming": {
                "Python": [
                    "python programming", "python", "django", "flask", "pandas", "numpy", "scipy", 
                    "machine learning python", "data science python", "web development python",
                    "automation python", "scripting python", "python development", "sqlalchemy"
                ],
                "JavaScript": [
                    "javascript", "js programming", "node", "nodejs", "react", "angular", "vue", 
                    "express", "typescript", "ts", "jquery", "web development js", "javascript development"
                ],
                "Java": [
                    "java programming", "java development", "spring", "hibernate", "maven", "gradle", 
                    "android java", "enterprise java"
                ],
                "C++": [
                    "c++ programming", "c++ development", "c++ 20", "c++ concurrency", "modern c++",
                    "c++ template", "cpp programming", "c++ language", "effective c++", "c++ primer",
                    "beginning c++", "cplusplus", "c++20", "modern c++", "effective modern c++",
                    "beginning_c++", "effective_modern_c__", "cplusplusconc", "concurrencyinaction",
                    "cplusplus concurrency in action", "effective modern c"
                ],
                "C": [
                    "c programming language", "c development", "embedded c", "system programming c",
                    "kernel development", "low level programming c", "c fundamentals", "c_fundamentals"
                ],
                "Go": [
                    "golang", "go programming", "go language", "concurrent programming go",
                    "microservices go", "backend go", "concurrency in go"
                ],
                "Rust": [
                    "rust programming", "rust language", "cargo", "system programming rust", 
                    "memory safety", "concurrent programming rust"
                ],
                "API": [
                    "api security", "api development", "rest api", "api design", "advanced api"
                ],
                "General": [
                    "software development", "computer programming", "coding", "algorithms",
                    "software engineering", "programming patterns"
                ]
            },
            "Science": {
                "Veterinary Science": [
                    "veterinary", "veterinary medicine", "animal medicine", "pet care", 
                    "avian medicine", "bird medicine", "veterinary diagnostic", "animal pathology",
                    "veterinary surgery", "clinical veterinary", "animal health", "pet health"
                ],
                "Medicine": [
                    "medicine", "medical", "pharmacology", "pathology", "clinical medicine",
                    "medical diagnosis", "medical treatment", "therapy", "healthcare"
                ],
                "Biology": [
                    "biology", "molecular biology", "genetics", "ecology", "evolution",
                    "anatomy", "physiology", "microbiology", "wildlife biology"
                ],
                "Computer Science": [
                    "computer science", "operating systems", "theory of computation", 
                    "computational complexity", "formal methods", "compiler design"
                ]
            },
            "Reference": {
                "Technical Manuals": [
                    "manual", "handbook", "guide", "how-to", "instruction",
                    "user guide", "technical guide", "complete guide"
                ],
                "Standards": [
                    "ms-smb", "ms-cifs", "protocol specification", "technical standard"
                ]
            },
            "Non-Fiction": {
                "Animal Care": [
                    "pet birds", "aviary", "bird care", "parrot", "exotic pets", 
                    "animal behavior", "pet care", "bird breeding", "avian"
                ],
                "Nature": [
                    "nature", "wildlife", "conservation", "ecology", "natural history",
                    "outdoors", "environmental"
                ]
            },
            "Construction": {
                "Building": [
                    "construction", "building", "carpenter", "builders", "outdoor construction",
                    "construction guide", "building guide"
                ]
            }
        }
        
    def categorize_file_with_debug(self, filename: str) -> Tuple[Optional[str], Dict]:
        """Categorize with detailed debugging information."""
        filename_lower = filename.lower()
        debug_info = {
            'filename': filename,
            'scores': {},
            'negative_hits': {},
            'final_category': None,
            'reason': ''
        }
        
        best_category = None
        best_score = 0
        
        # Check for negative keywords first
        for main_category, neg_keywords in self.negative_keywords.items():
            hits = []
            for neg_keyword in neg_keywords:
                if neg_keyword.lower() in filename_lower:
                    hits.append(neg_keyword)
            if hits:
                debug_info['negative_hits'][main_category] = hits
        
        # Calculate scores for each category
        for main_category, subcategories in self.categories.items():
            # Skip if negative keywords found
            if main_category in debug_info['negative_hits']:
                debug_info['scores'][main_category] = {'skipped': 'negative keywords found'}
                continue
                
            for subcategory, keywords in subcategories.items():
                score = self._calculate_improved_match_score(filename_lower, keywords)
                category_path = f"{main_category}/{subcategory}"
                
                if score > 0:
                    debug_info['scores'][category_path] = score
                    
                if score > best_score:
                    best_score = score
                    best_category = category_path
        
        # Set minimum score threshold
        if best_score < 3:  # Require at least a score of 3
            best_category = None
            debug_info['reason'] = f'Best score {best_score} below threshold of 3'
        else:
            debug_info['reason'] = f'Best score {best_score} for {best_category}'
            
        debug_info['final_category'] = best_category
        return best_category, debug_info
        
    def _calculate_improved_match_score(self, filename: str, keywords: List[str]) -> int:
        """Improved scoring with better precision."""
        score = 0
        filename_words = re.findall(r'\b\w+\b', filename.lower())
        
        for keyword in keywords:
            keyword_lower = keyword.lower().strip()
            
            # Exact multi-word phrase match (highest score)
            if ' ' in keyword_lower and keyword_lower in filename:
                score += len(keyword_lower.split()) * 5  # Higher weight for phrases
                continue
                
            # Single word exact match with word boundaries
            if ' ' not in keyword_lower:
                pattern = r'\b' + re.escape(keyword_lower) + r'\b'
                if re.search(pattern, filename):
                    # Higher score for longer, more specific words
                    word_score = max(3, len(keyword_lower) // 2)
                    score += word_score
                    continue
            
            # Partial phrase matching (lower score)
            keyword_words = keyword_lower.split()
            if len(keyword_words) > 1:
                matches = 0
                for keyword_word in keyword_words:
                    if keyword_word in filename_words:
                        matches += 1
                        
                # Only give points if most words match
                if matches >= len(keyword_words) * 0.7:  # 70% of words must match
                    score += matches * 2
                    
        return score
        
    def test_classification_accuracy(self, test_files: List[str]) -> Dict:
        """Test classification accuracy on a list of files."""
        results = {}
        
        for filename in test_files:
            category, debug_info = self.categorize_file_with_debug(filename)
            results[filename] = {
                'predicted_category': category,
                'debug_info': debug_info
            }
            
        return results


# Test function to analyze current classification issues
def analyze_classification_issues():
    """Analyze classification issues with current files."""
    
    # Test cases from the actual directory scan
    problematic_files = [
        "Pathology of Pet and Aviary Birds (R....",  # Should be Veterinary Science, not Programming/R
        "Beginning_c++_20.pdf",                       # Should be Programming/C++
        "Concurrency in Go.pdf",                      # Should be Programming/Go  
        "Essential+SQLAlchemy,+2nd+Edition.pdf",     # Should be Programming/Database
        "Avian Medicine and Surgery in Practic...",   # Should be Veterinary Science
        "Clinical Avian Medicine, Volumes 1  2...",   # Should be Veterinary Science
        "Pet bird diseases and care (Indranil ...",   # Should be Animal Care
        "Hand-Rearing Birds (Laurie Gage, Rebe...",   # Should be Animal Care
        "Advanced API Security.pdf",                  # Should be Programming/API
        "Effective_Modern_C__.pdf",                   # Should be Programming/C++
        "9781789801491-C_FUNDAMENTALS.pdf",          # Should be Programming/C
        "CplusplusConcurrencyInAction_Practica...",   # Should be Programming/C++
    ]
    
    # Test old vs new categorizer
    from categorizer import BookCategorizer
    old_categorizer = BookCategorizer(enable_online_lookup=False)
    new_categorizer = ImprovedBookCategorizer(enable_online_lookup=False)
    
    print("CLASSIFICATION COMPARISON")
    print("=" * 80)
    print(f"{'FILENAME':<40} {'OLD CATEGORY':<25} {'NEW CATEGORY':<25}")
    print("-" * 80)
    
    for filename in problematic_files:
        old_category = old_categorizer.categorize_file(filename) or "Uncategorized"
        new_category, debug_info = new_categorizer.categorize_file_with_debug(filename)
        new_category = new_category or "Uncategorized"
        
        # Truncate long names for display
        display_filename = filename[:37] + "..." if len(filename) > 40 else filename
        display_old = old_category[:22] + "..." if len(old_category) > 25 else old_category
        display_new = new_category[:22] + "..." if len(new_category) > 25 else new_category
        
        print(f"{display_filename:<40} {display_old:<25} {display_new:<25}")
        
        # Show debug info for problematic cases
        if debug_info['negative_hits'] or len(debug_info['scores']) > 3:
            print(f"  Debug: {debug_info['reason']}")
            if debug_info['negative_hits']:
                print(f"  Negative hits: {debug_info['negative_hits']}")
            
    print("-" * 80)


if __name__ == "__main__":
    analyze_classification_issues()