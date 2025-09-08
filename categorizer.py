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


class BookCategorizer:
    def __init__(self, config_file: str = "categories.json", enable_online_lookup: bool = True, source_directory: str = None):
        self.base_config_file = config_file
        self.source_directory = source_directory
        self.config_file = self._determine_categories_path()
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
        elif enable_online_lookup:
            self.logger.info("Online lookup requested but not available (missing requests library?)")
                
        # Create negative keywords to prevent misclassification
        self.negative_keywords = {
            "Programming": ["veterinary", "medicine", "medical", "animal", "bird", "avian", 
                           "pathology", "disease", "pharmacology", "clinical", "surgery",
                           "therapy", "treatment", "diagnosis", "biology", "ecology"]
        }
        
        # Store user learning data
        self.user_corrections = self._load_user_corrections()
        
    def _determine_categories_path(self) -> str:
        """Determine which categories file to use - source directory takes precedence."""
        # If source directory is specified, prefer hidden categories file there
        if self.source_directory and os.path.exists(self.source_directory):
            source_categories = os.path.join(self.source_directory, f".{self.base_config_file}")
            if os.path.exists(source_categories):
                return source_categories
                
        # Check if source directory categories should be created
        root_categories = self.base_config_file
        if self.source_directory and os.path.exists(self.source_directory):
            # If root categories exists but source doesn't, copy to source
            if os.path.exists(root_categories):
                source_categories = os.path.join(self.source_directory, f".{self.base_config_file}")
                try:
                    import shutil
                    shutil.copy2(root_categories, source_categories)
                    return source_categories
                except:
                    pass
            else:
                # Create new categories in source directory
                return os.path.join(self.source_directory, f".{self.base_config_file}")
                
        # Fall back to root directory
        return root_categories
    
    def update_source_directory(self, source_directory: str):
        """Update the source directory and migrate categories if needed."""
        if self.source_directory == source_directory:
            return
            
        old_categories = self.categories.copy()
        self.source_directory = source_directory
        new_categories_path = self._determine_categories_path()
        
        # If path changed, save current categories and reload
        if new_categories_path != self.config_file:
            self.save_categories()  # Save to old location
            self.config_file = new_categories_path
            self.categories = self._load_categories()
            # If new location has no categories, use the old ones
            if not self.categories:
                self.categories = old_categories
                self.save_categories()  # Save old categories to new location
        
    def _load_categories(self) -> Dict[str, Dict[str, List[str]]]:
        """Load categories - merge hardcoded defaults with config file additions."""
        # Start with hardcoded base categories
        categories = self._get_default_categories()
        
        # Load and merge additional categories from config file
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config_categories = json.load(f)
                
                # Merge additional categories
                for main_cat, subcats in config_categories.items():
                    if main_cat not in categories:
                        # New main category from config
                        categories[main_cat] = subcats
                    else:
                        # Merge subcategories and keywords
                        for sub_cat, keywords in subcats.items():
                            if sub_cat not in categories[main_cat]:
                                # New subcategory
                                categories[main_cat][sub_cat] = keywords
                            else:
                                # Merge keywords (add new ones, keep existing)
                                existing_keywords = set(categories[main_cat][sub_cat])
                                new_keywords = set(keywords)
                                categories[main_cat][sub_cat] = list(existing_keywords | new_keywords)
                                
            except Exception as e:
                self.logger.warning(f"Error loading config categories: {e}")
                
        return categories
        
    def _load_user_corrections(self) -> Dict[str, str]:
        """Load user corrections for learning."""
        corrections_file = self.config_file.replace('.json', '_corrections.json')
        if os.path.exists(corrections_file):
            try:
                with open(corrections_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                pass
        return {}
    
    def _save_user_corrections(self):
        """Save user corrections for learning."""
        corrections_file = self.config_file.replace('.json', '_corrections.json')
        try:
            with open(corrections_file, 'w', encoding='utf-8') as f:
                json.dump(self.user_corrections, f, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"Error saving user corrections: {e}")
    
    def learn_from_user_correction(self, filename: str, correct_category: str):
        """Learn from user corrections to improve future categorization."""
        filename_key = filename.lower()
        self.user_corrections[filename_key] = correct_category
        self._save_user_corrections()
        
        # Extract keywords from filename for future matching
        self._extract_keywords_from_correction(filename, correct_category)
    
    def _extract_keywords_from_correction(self, filename: str, category: str):
        """Extract potential keywords from user corrections."""
        if '/' not in category:
            return
            
        main_cat, sub_cat = category.split('/', 1)
        if main_cat not in self.categories:
            return
            
        # Extract meaningful words from filename
        words = re.findall(r'\b[a-zA-Z]{3,}\b', filename.lower())
        meaningful_words = [w for w in words if w not in ['pdf', 'epub', 'mobi', 'the', 'and', 'for', 'with']]
        
        # Add words to the subcategory if not already present
        if sub_cat in self.categories[main_cat]:
            existing_keywords = [kw.lower() for kw in self.categories[main_cat][sub_cat]]
            for word in meaningful_words:
                if word not in existing_keywords and len(word) > 3:
                    self.categories[main_cat][sub_cat].append(word)
                    self.logger.info(f"Learned keyword '{word}' for {category}")
        
        self.save_categories()
        
    def _get_default_categories(self) -> Dict[str, Dict[str, List[str]]]:
        return {
            "Programming": {
                "Python": [
                    "python programming", "python", "django", "flask", "pandas", "numpy", "scipy", 
                    "machine learning python", "data science python", "web development python",
                    "automation python", "scripting python", "python development", "sqlalchemy"
                ],
                "JavaScript": [
                    "javascript", "js", "node", "nodejs", "react", "angular", "vue", 
                    "express", "typescript", "ts", "jquery", "web development js"
                ],
                "Java": [
                    "java", "spring", "hibernate", "maven", "gradle", "android java",
                    "enterprise java", "java programming"
                ],
                "C++": [
                    "c++ programming", "c++ development", "c++ 20", "c++ concurrency", "modern c++",
                    "c++ template", "cpp programming", "c++ language", "effective c++", "c++ primer",
                    "beginning c++", "cplusplus", "c++20", "modern c++", "effective modern c++",
                    "beginning_c++", "effective_modern_c__", "cplusplusconc", "concurrencyinaction",
                    "cplusplus concurrency in action", "effective modern c", "cplusplusconc",
                    "concurrency action", "cplusplus concurrency"
                ],
                "C": [
                    "c programming language", "c development", "embedded c", "system programming c",
                    "kernel development", "low level programming c", "c fundamentals", "c_fundamentals"
                ],
                "C#": [
                    "c#", "csharp", ".net", "dotnet", "asp.net", "unity c#",
                    "windows programming", "wpf", "uwp"
                ],
                "Go": [
                    "golang", "go programming", "go language", "concurrent programming go",
                    "microservices go", "backend go", "concurrency in go", "pro go"
                ],
                "Rust": [
                    "rust", "cargo", "system programming rust", "memory safety",
                    "concurrent programming rust", "web assembly rust"
                ],
                "PHP": [
                    "php", "laravel", "symfony", "wordpress", "drupal", "web development php"
                ],
                "Ruby": [
                    "ruby", "rails", "ruby on rails", "web development ruby"
                ],
                "Swift": [
                    "swift", "ios", "macos", "xcode", "cocoa", "mobile development swift"
                ],
                "Kotlin": [
                    "kotlin", "android kotlin", "jvm kotlin", "multiplatform kotlin"
                ],
                "R": [
                    "r programming", "r language", "statistics r", "data analysis r",
                    "data visualization r", "ggplot", " r ", "programming r"
                ],
                "MATLAB": [
                    "matlab", "simulink", "scientific computing matlab", "engineering matlab"
                ],
                "SQL": [
                    "sql", "mysql", "postgresql", "sqlite", "database", "query",
                    "data modeling", "database design"
                ],
                "Shell/Bash": [
                    "bash", "shell", "unix", "linux", "command line", "scripting",
                    "system administration", "devops"
                ],
                "Data Structures & Algorithms": [
                    "data structures", "algorithms", "sorting", "searching", "graphs",
                    "trees", "dynamic programming", "complexity", "big o", "leetcode",
                    "coding interview", "competitive programming"
                ],
                "Design Patterns": [
                    "design patterns", "software architecture", "gang of four",
                    "mvc", "mvp", "singleton", "factory", "observer", "strategy"
                ],
                "Web Development": [
                    "web development", "frontend", "backend", "full stack", "html",
                    "css", "responsive design", "web api", "rest", "graphql",
                    "microservices", "spa", "pwa"
                ],
                "Mobile Development": [
                    "mobile development", "android", "ios", "react native",
                    "flutter", "xamarin", "app development", "mobile ui"
                ],
                "Game Development": [
                    "game development", "unity", "unreal", "game engine", "3d graphics",
                    "game design", "game programming", "opengl", "directx"
                ],
                "Machine Learning & AI": [
                    "machine learning", "artificial intelligence", "deep learning",
                    "neural networks", "tensorflow", "pytorch", "keras", "scikit-learn",
                    "computer vision", "nlp", "natural language processing", "ai",
                    "data mining", "predictive modeling"
                ],
                "DevOps & Cloud": [
                    "devops", "docker", "kubernetes", "aws", "azure", "gcp",
                    "cloud computing", "ci/cd", "jenkins", "terraform", "ansible",
                    "microservices", "serverless", "infrastructure"
                ],
                "Cybersecurity": [
                    "cybersecurity", "information security", "network security",
                    "cryptography", "penetration testing", "ethical hacking",
                    "security analysis", "malware", "forensics"
                ],
                "Database": [
                    "database", "nosql", "mongodb", "redis", "cassandra",
                    "data warehouse", "big data", "hadoop", "spark"
                ],
                "Software Engineering": [
                    "software engineering", "agile", "scrum", "testing", "tdd",
                    "software development lifecycle", "requirements", "documentation",
                    "version control", "git", "design patterns", "software patterns"
                ],
                "API": [
                    "api security", "api development", "rest api", "api design", "advanced api"
                ]
            },
            "Mathematics": {
                "Calculus": [
                    "calculus", "differential", "integral", "derivatives", "limits",
                    "multivariable calculus"
                ],
                "Linear Algebra": [
                    "linear algebra", "matrices", "vectors", "eigenvalues", "eigenvectors"
                ],
                "Statistics": [
                    "statistics", "probability", "statistical analysis", "hypothesis testing",
                    "regression", "anova", "bayesian"
                ],
                "Discrete Mathematics": [
                    "discrete mathematics", "combinatorics", "graph theory", "logic",
                    "set theory", "number theory"
                ],
                "Applied Mathematics": [
                    "applied mathematics", "mathematical modeling", "numerical methods",
                    "optimization", "operations research"
                ]
            },
            "Science": {
                "Physics": [
                    "physics", "quantum", "thermodynamics", "mechanics", "electromagnetism",
                    "relativity", "particle physics", "astrophysics"
                ],
                "Chemistry": [
                    "chemistry", "organic chemistry", "inorganic chemistry", "biochemistry",
                    "physical chemistry", "analytical chemistry"
                ],
                "Biology": [
                    "biology", "molecular biology", "genetics", "ecology", "evolution",
                    "anatomy", "physiology", "microbiology", "wildlife biology"
                ],
                "Veterinary Science": [
                    "veterinary", "veterinary medicine", "animal medicine", "pet care", 
                    "avian medicine", "bird medicine", "veterinary diagnostic", "animal pathology",
                    "veterinary surgery", "clinical veterinary", "animal health", "pet health"
                ],
                "Medicine": [
                    "medicine", "medical", "pharmacology", "pathology", "clinical medicine",
                    "medical diagnosis", "medical treatment", "therapy", "healthcare"
                ],
                "Computer Science": [
                    "computer science", "theory of computation", "computational complexity",
                    "formal methods", "compiler design", "operating systems"
                ]
            },
            "Business": {
                "Management": [
                    "management", "leadership", "project management", "team management",
                    "strategic planning", "business strategy"
                ],
                "Marketing": [
                    "marketing", "digital marketing", "social media marketing",
                    "content marketing", "seo", "advertising"
                ],
                "Finance": [
                    "finance", "accounting", "financial analysis", "investment",
                    "corporate finance", "personal finance", "economics"
                ],
                "Entrepreneurship": [
                    "entrepreneurship", "startup", "business plan", "venture capital",
                    "innovation", "small business"
                ]
            },
            "Design": {
                "Graphic Design": [
                    "graphic design", "typography", "layout", "branding", "logo design",
                    "print design", "adobe", "photoshop", "illustrator", "indesign"
                ],
                "UI/UX Design": [
                    "ui design", "ux design", "user interface", "user experience",
                    "interaction design", "usability", "wireframes", "prototyping",
                    "figma", "sketch"
                ],
                "Web Design": [
                    "web design", "responsive design", "css", "html", "bootstrap",
                    "grid system", "color theory"
                ]
            },
            "Fiction": {
                "Science Fiction": [
                    "science fiction", "sci-fi", "scifi", "space opera", "cyberpunk",
                    "dystopian", "utopian", "alien", "spaceship", "future", "robot",
                    "android", "time travel", "alternate reality", "space"
                ],
                "Fantasy": [
                    "fantasy", "magic", "wizard", "dragon", "elf", "dwarf", "sword",
                    "sorcery", "medieval", "quest", "kingdom", "epic fantasy",
                    "urban fantasy", "dark fantasy", "high fantasy"
                ],
                "Mystery": [
                    "mystery", "detective", "crime", "murder", "investigation",
                    "police", "noir", "cozy mystery", "whodunit", "suspense"
                ],
                "Thriller": [
                    "thriller", "suspense", "action", "spy", "espionage", "conspiracy",
                    "psychological thriller", "techno-thriller", "medical thriller"
                ],
                "Horror": [
                    "horror", "ghost", "haunted", "supernatural", "vampire", "zombie",
                    "werewolf", "demon", "occult", "gothic", "scary", "terror"
                ],
                "Romance": [
                    "romance", "love story", "romantic", "passion", "relationship",
                    "contemporary romance", "historical romance", "paranormal romance"
                ],
                "Historical Fiction": [
                    "historical fiction", "period", "civil war", "world war", "victorian",
                    "medieval", "ancient", "19th century", "18th century"
                ],
                "Literary Fiction": [
                    "literary fiction", "literary", "classic", "contemporary fiction",
                    "modern fiction", "literary novel"
                ],
                "Young Adult": [
                    "young adult", "ya", "teen", "teenage", "coming of age",
                    "high school", "adolescent"
                ],
                "Children's Books": [
                    "children", "kids", "picture book", "early reader", "middle grade",
                    "bedtime story", "fairy tale"
                ],
                "Adventure": [
                    "adventure", "expedition", "survival", "treasure", "journey",
                    "exploration", "action adventure"
                ],
                "Western": [
                    "western", "cowboy", "frontier", "wild west", "gunslinger",
                    "saloon", "ranch", "cattle"
                ],
                "Drama": [
                    "drama", "family saga", "social", "emotional", "relationships",
                    "coming of age", "life story"
                ]
            },
            "Non-Fiction": {
                "Biography": [
                    "biography", "autobiography", "memoir", "life story", "personal story",
                    "biographical", "true story", "life of", "einstein", "jobs", "gandhi",
                    "napoleon", "churchill", "roosevelt"
                ],
                "History": [
                    "history", "historical", "ancient history", "world history",
                    "american history", "european history", "war history", "military history"
                ],
                "Science": [
                    "science", "physics", "chemistry", "biology", "astronomy",
                    "geology", "neuroscience", "psychology", "medicine", "health"
                ],
                "Self-Help": [
                    "self-help", "self improvement", "personal development", "motivation",
                    "success", "productivity", "habits", "mindfulness", "wellness"
                ],
                "Philosophy": [
                    "philosophy", "philosophical", "ethics", "morality", "existential",
                    "metaphysics", "logic", "wisdom"
                ],
                "Religion & Spirituality": [
                    "religion", "religious", "spiritual", "spirituality", "faith",
                    "god", "prayer", "meditation", "buddhism", "christianity", "islam"
                ],
                "Travel": [
                    "travel", "travel guide", "journey", "exploration", "adventure travel",
                    "guidebook", "tourism", "wanderlust"
                ],
                "True Crime": [
                    "true crime", "criminal", "murder case", "serial killer", "investigation",
                    "forensic", "police work", "crime story"
                ],
                "Politics": [
                    "politics", "political", "government", "democracy", "election",
                    "policy", "political science", "governance"
                ],
                "Social Issues": [
                    "social issues", "sociology", "society", "culture", "anthropology",
                    "social justice", "inequality", "activism"
                ],
                "Essays": [
                    "essays", "essay collection", "personal essays", "literary essays",
                    "opinion", "commentary"
                ],
                "Health & Fitness": [
                    "health", "fitness", "nutrition", "diet", "exercise", "wellness",
                    "medical", "healthcare", "mental health"
                ],
                "Parenting": [
                    "parenting", "child rearing", "family", "pregnancy", "baby",
                    "motherhood", "fatherhood"
                ],
                "Cooking": [
                    "cooking", "cookbook", "recipe", "culinary", "food", "baking",
                    "cuisine", "chef"
                ],
                "Nature": [
                    "nature", "environment", "wildlife", "conservation", "ecology",
                    "natural history", "outdoors", "hiking"
                ]
            },
            "Reference": {
                "Dictionaries": [
                    "dictionary", "lexicon", "vocabulary", "language reference"
                ],
                "Encyclopedias": [
                    "encyclopedia", "encyclopaedia", "reference", "knowledge base"
                ],
                "Manuals": [
                    "manual", "handbook", "guide", "how-to", "instruction",
                    "user guide", "tutorial"
                ],
                "Textbooks": [
                    "textbook", "academic", "course", "study guide", "educational",
                    "university", "college"
                ]
            }
        }
        
    def save_categories(self):
        """Save only additional categories (beyond hardcoded defaults) to config file."""
        try:
            # Get hardcoded defaults
            default_categories = self._get_default_categories()
            
            # Find additional categories to save
            additional_categories = {}
            
            for main_cat, subcats in self.categories.items():
                if main_cat not in default_categories:
                    # Completely new main category
                    additional_categories[main_cat] = subcats
                else:
                    # Check for new subcategories or modified keywords
                    additional_subcats = {}
                    
                    for sub_cat, keywords in subcats.items():
                        if sub_cat not in default_categories[main_cat]:
                            # New subcategory
                            additional_subcats[sub_cat] = keywords
                        else:
                            # Check if keywords were added beyond defaults
                            default_keywords = set(default_categories[main_cat][sub_cat])
                            current_keywords = set(keywords)
                            added_keywords = current_keywords - default_keywords
                            
                            if added_keywords:
                                # Save only the additional keywords
                                additional_subcats[sub_cat] = list(current_keywords)
                    
                    if additional_subcats:
                        additional_categories[main_cat] = additional_subcats
            
            # Save only additional categories
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(additional_categories, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            self.logger.error(f"Error saving categories: {e}")
            
    def get_categories(self) -> Dict[str, Dict[str, List[str]]]:
        return self.categories
        
    def categorize_file(self, filename: str) -> Optional[str]:
        filename_lower = filename.lower()
        
        # Check user corrections first (highest priority)
        if filename_lower in self.user_corrections:
            return self.user_corrections[filename_lower]
        
        best_match = None
        best_score = 0
        
        # Check for negative keywords first
        negative_hits = {}
        for main_category, neg_keywords in self.negative_keywords.items():
            hits = []
            for neg_keyword in neg_keywords:
                if neg_keyword.lower() in filename_lower:
                    hits.append(neg_keyword)
            if hits:
                negative_hits[main_category] = hits
        
        for main_category, subcategories in self.categories.items():
            # Skip if negative keywords found
            if main_category in negative_hits:
                continue
                
            for subcategory, keywords in subcategories.items():
                score = self._calculate_improved_match_score(filename_lower, keywords)
                if score > best_score:
                    best_score = score
                    best_match = f"{main_category}/{subcategory}"
                    
        # Set minimum score threshold
        if best_match and best_score >= 3:  # Require at least a score of 3
            return best_match
            
        main_category_match = self._match_main_category(filename_lower)
        if main_category_match:
            return f"{main_category_match}/General"
            
        return None
        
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
        
    def _calculate_match_score(self, filename: str, keywords: List[str]) -> int:
        score = 0
        filename_words = re.findall(r'\b\w+\b', filename.lower())
        
        for keyword in keywords:
            keyword_lower = keyword.lower().strip()
            
            # Special handling for single character keywords like " r "
            if keyword_lower.startswith(' ') and keyword_lower.endswith(' '):
                single_char = keyword_lower.strip()
                # Only match if it's a standalone word, not part of another word
                pattern = r'\b' + re.escape(single_char) + r'\b'
                if re.search(pattern, filename.lower()):
                    score += 3
                continue
            
            # Check for exact phrase match
            if keyword_lower in filename.lower():
                if ' ' in keyword_lower:
                    # Multi-word phrases get higher scores
                    score += len(keyword_lower.split()) * 3
                else:
                    # Single words need word boundary check to avoid false positives
                    pattern = r'\b' + re.escape(keyword_lower) + r'\b'
                    if re.search(pattern, filename.lower()):
                        score += 2
            
            # Check individual words in multi-word keywords
            keyword_words = keyword_lower.split()
            if len(keyword_words) > 1:
                matches = 0
                for keyword_word in keyword_words:
                    if keyword_word in filename_words:
                        matches += 1
                # Bonus for matching multiple words from a phrase
                if matches > 1:
                    score += matches
                    
        return score
        
    def _match_main_category(self, filename: str) -> Optional[str]:
        main_category_keywords = {
            "Programming": ["programming", "code", "coding", "software", "development", "computer"],
            "Mathematics": ["math", "mathematics", "mathematical", "algebra", "calculus"],
            "Science": ["science", "scientific", "research", "theory"],
            "Business": ["business", "management", "finance", "marketing", "economics"],
            "Design": ["design", "visual", "graphic", "ui", "ux"],
            "Fiction": ["fiction", "novel", "story", "fantasy", "sci-fi", "mystery", "romance", "horror"],
            "Non-Fiction": ["non-fiction", "biography", "history", "memoir", "true", "documentary"],
            "Reference": ["reference", "dictionary", "encyclopedia", "manual", "guide", "textbook"]
        }
        
        for category, keywords in main_category_keywords.items():
            for keyword in keywords:
                if keyword in filename:
                    return category
                    
        return None
        
    def add_category(self, main_category: str, subcategory: str, keywords: List[str]):
        if main_category not in self.categories:
            self.categories[main_category] = {}
            
        self.categories[main_category][subcategory] = keywords
        self.save_categories()
        
    def add_keywords(self, main_category: str, subcategory: str, new_keywords: List[str]):
        if main_category in self.categories and subcategory in self.categories[main_category]:
            existing_keywords = set(self.categories[main_category][subcategory])
            existing_keywords.update(new_keywords)
            self.categories[main_category][subcategory] = list(existing_keywords)
            self.save_categories()
            
    def remove_category(self, main_category: str, subcategory: str = None):
        if subcategory:
            if main_category in self.categories and subcategory in self.categories[main_category]:
                del self.categories[main_category][subcategory]
        else:
            if main_category in self.categories:
                del self.categories[main_category]
        self.save_categories()
        
    def get_category_suggestions(self, filename: str) -> List[Tuple[str, int]]:
        filename_lower = filename.lower()
        suggestions = []
        
        for main_category, subcategories in self.categories.items():
            for subcategory, keywords in subcategories.items():
                score = self._calculate_match_score(filename_lower, keywords)
                if score > 0:
                    category_path = f"{main_category}/{subcategory}"
                    suggestions.append((category_path, score))
                    
        suggestions.sort(key=lambda x: x[1], reverse=True)
        return suggestions[:5]
        
    def categorize_with_online_lookup(self, filename: str) -> Tuple[Optional[str], Optional[dict]]:
        """
        Categorize a file using local rules first, then online lookup as fallback.
        
        Returns:
            Tuple of (category_path, book_info_dict)
        """
        # Try local categorization first
        local_category = self.categorize_file(filename)
        if local_category:
            return local_category, None
            
        # If no local match and online lookup is available, try that
        if self.online_lookup:
            try:
                self.logger.info(f"Attempting online lookup for: {filename}")
                book_info, suggested_category = self.online_lookup.lookup_book(filename)
                
                if suggested_category:
                    self.logger.info(f"Online lookup suggested category: {suggested_category}")
                    
                    # Convert book info to dict for JSON serialization
                    book_info_dict = None
                    if book_info:
                        book_info_dict = {
                            'title': book_info.title,
                            'authors': book_info.authors,
                            'genres': book_info.genres,
                            'categories': book_info.categories,
                            'description': book_info.description[:500] if book_info.description else "",  # Truncate description
                            'isbn': book_info.isbn,
                            'publisher': book_info.publisher,
                            'publish_date': book_info.publish_date,
                            'confidence': book_info.confidence
                        }
                    
                    return suggested_category, book_info_dict
                    
            except Exception as e:
                self.logger.error(f"Online lookup failed for {filename}: {e}")
                
        return None, None
        
    def get_enhanced_suggestions(self, filename: str) -> List[Tuple[str, int, Optional[dict]]]:
        """
        Get category suggestions including online lookup results.
        
        Returns:
            List of (category_path, score, book_info_dict) tuples
        """
        # Get local suggestions first
        local_suggestions = self.get_category_suggestions(filename)
        enhanced_suggestions = [(cat, score, None) for cat, score in local_suggestions]
        
        # If we have few local suggestions, try online lookup
        if len(enhanced_suggestions) < 3 and self.online_lookup:
            try:
                book_info, suggested_category = self.online_lookup.lookup_book(filename)
                if suggested_category and book_info:
                    book_info_dict = {
                        'title': book_info.title,
                        'authors': book_info.authors,
                        'confidence': book_info.confidence
                    }
                    
                    # Add online suggestion with high score if confidence is good
                    online_score = int(book_info.confidence * 100)
                    enhanced_suggestions.append((suggested_category, online_score, book_info_dict))
                    
            except Exception as e:
                self.logger.error(f"Online lookup failed for suggestions: {e}")
                
        # Sort by score and return top suggestions
        enhanced_suggestions.sort(key=lambda x: x[1], reverse=True)
        return enhanced_suggestions[:5]