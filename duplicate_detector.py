import os
import hashlib
import json
from typing import Dict, Set, Optional, List, Tuple
from datetime import datetime
from pathlib import Path
import logging


class DuplicateDetector:
    def __init__(self, checksum_file: str = "file_checksums.json", source_directory: str = None):
        self.base_checksum_file = checksum_file
        self.source_directory = source_directory
        self.checksum_file = self._determine_checksum_path()
        self.checksums = self._load_checksums()
        self.logger = logging.getLogger(__name__)
        
    def _determine_checksum_path(self) -> str:
        """Determine which checksum file to use - source directory takes precedence."""
        # If source directory is specified, prefer hidden checksum file there
        if self.source_directory and os.path.exists(self.source_directory):
            source_checksum = os.path.join(self.source_directory, f".{self.base_checksum_file}")
            if os.path.exists(source_checksum):
                return source_checksum
                
        # Check if source directory checksum should be created
        root_checksum = self.base_checksum_file
        if self.source_directory and os.path.exists(self.source_directory):
            # If root checksum exists but source doesn't, copy to source
            if os.path.exists(root_checksum):
                source_checksum = os.path.join(self.source_directory, f".{self.base_checksum_file}")
                try:
                    import shutil
                    shutil.copy2(root_checksum, source_checksum)
                    return source_checksum
                except:
                    pass
            else:
                # Create new checksum in source directory
                return os.path.join(self.source_directory, f".{self.base_checksum_file}")
                
        # Fall back to root directory
        return root_checksum
    
    def update_source_directory(self, source_directory: str):
        """Update the source directory and migrate checksums if needed."""
        if self.source_directory == source_directory:
            return
            
        old_checksums = self.checksums.copy()
        self.source_directory = source_directory
        new_checksum_path = self._determine_checksum_path()
        
        # If path changed, save current checksums and reload
        if new_checksum_path != self.checksum_file:
            self._save_checksums()  # Save to old location
            self.checksum_file = new_checksum_path
            self.checksums = self._load_checksums()
            # Merge any checksums that don't exist in new location
            for hash_key, data in old_checksums.items():
                if hash_key not in self.checksums:
                    self.checksums[hash_key] = data
            self._save_checksums()  # Save merged checksums to new location
        
    def _load_checksums(self) -> Dict[str, Dict[str, str]]:
        if os.path.exists(self.checksum_file):
            try:
                with open(self.checksum_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        return data
            except Exception as e:
                print(f"Error loading checksums: {e}")
                
        return {}
        
    def _save_checksums(self):
        try:
            with open(self.checksum_file, 'w', encoding='utf-8') as f:
                json.dump(self.checksums, f, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"Error saving checksums: {e}")
            
    def calculate_file_hash(self, file_handler, filepath: str) -> Optional[str]:
        try:
            return file_handler.get_file_hash(filepath)
        except Exception as e:
            self.logger.error(f"Error calculating hash for {filepath}: {e}")
            return None
            
    def is_duplicate(self, filepath: str, file_handler, check_existing: bool = True) -> bool:
        try:
            file_hash = self.calculate_file_hash(file_handler, filepath)
            if not file_hash:
                return False
                
            if check_existing:
                for stored_hash, file_info in self.checksums.items():
                    if stored_hash == file_hash:
                        stored_filepath = file_info.get('filepath', '')
                        if stored_filepath != filepath:
                            self.logger.info(f"Duplicate found: {filepath} matches {stored_filepath}")
                            return True
                            
            return False
            
        except Exception as e:
            self.logger.error(f"Error checking duplicate for {filepath}: {e}")
            return False
            
    def add_file(self, filepath: str, file_handler, force_update: bool = False) -> bool:
        try:
            file_hash = self.calculate_file_hash(file_handler, filepath)
            if not file_hash:
                return False
                
            filename = os.path.basename(filepath)
            file_size = self._get_file_size(file_handler, filepath)
            
            file_info = {
                'filepath': filepath,
                'filename': filename,
                'size': file_size,
                'added_date': datetime.now().isoformat(),
                'last_verified': datetime.now().isoformat()
            }
            
            if file_hash in self.checksums and not force_update:
                existing_filepath = self.checksums[file_hash].get('filepath', '')
                if existing_filepath != filepath:
                    self.logger.warning(f"Hash collision: {filepath} has same hash as {existing_filepath}")
                    self.checksums[file_hash]['duplicates'] = self.checksums[file_hash].get('duplicates', [])
                    self.checksums[file_hash]['duplicates'].append(file_info)
                else:
                    self.checksums[file_hash]['last_verified'] = datetime.now().isoformat()
            else:
                self.checksums[file_hash] = file_info
                
            self._save_checksums()
            return True
            
        except Exception as e:
            self.logger.error(f"Error adding file {filepath}: {e}")
            return False
            
    def _get_file_size(self, file_handler, filepath: str) -> int:
        try:
            if hasattr(file_handler, 'get_file_size'):
                return file_handler.get_file_size(filepath)
            else:
                return 0
        except Exception:
            return 0
            
    def remove_file(self, filepath: str) -> bool:
        try:
            hash_to_remove = None
            for file_hash, file_info in self.checksums.items():
                if file_info.get('filepath') == filepath:
                    hash_to_remove = file_hash
                    break
                    
                duplicates = file_info.get('duplicates', [])
                for i, dup_info in enumerate(duplicates):
                    if dup_info.get('filepath') == filepath:
                        duplicates.pop(i)
                        self._save_checksums()
                        return True
                        
            if hash_to_remove:
                del self.checksums[hash_to_remove]
                self._save_checksums()
                return True
                
            return False
            
        except Exception as e:
            self.logger.error(f"Error removing file {filepath}: {e}")
            return False
            
    def find_duplicates(self) -> List[Tuple[str, List[str]]]:
        duplicates = []
        
        for file_hash, file_info in self.checksums.items():
            duplicate_paths = [file_info['filepath']]
            
            if 'duplicates' in file_info:
                for dup_info in file_info['duplicates']:
                    duplicate_paths.append(dup_info['filepath'])
                    
            if len(duplicate_paths) > 1:
                duplicates.append((file_hash, duplicate_paths))
                
        return duplicates
        
    def get_duplicate_by_hash(self, file_hash: str) -> Optional[Dict]:
        return self.checksums.get(file_hash)
        
    def get_duplicates_by_filepath(self, filepath: str) -> List[str]:
        for file_hash, file_info in self.checksums.items():
            if file_info.get('filepath') == filepath:
                duplicate_paths = [filepath]
                
                if 'duplicates' in file_info:
                    for dup_info in file_info['duplicates']:
                        duplicate_paths.append(dup_info['filepath'])
                        
                return duplicate_paths[1:]
                
            duplicates = file_info.get('duplicates', [])
            for dup_info in duplicates:
                if dup_info.get('filepath') == filepath:
                    duplicate_paths = [file_info['filepath']]
                    
                    for other_dup in duplicates:
                        if other_dup['filepath'] != filepath:
                            duplicate_paths.append(other_dup['filepath'])
                            
                    return duplicate_paths
                    
        return []
        
    def verify_file_integrity(self, filepath: str, file_handler) -> bool:
        try:
            current_hash = self.calculate_file_hash(file_handler, filepath)
            if not current_hash:
                return False
                
            stored_info = None
            for file_hash, file_info in self.checksums.items():
                if file_info.get('filepath') == filepath:
                    stored_info = (file_hash, file_info)
                    break
                    
                duplicates = file_info.get('duplicates', [])
                for dup_info in duplicates:
                    if dup_info.get('filepath') == filepath:
                        stored_info = (file_hash, dup_info)
                        break
                        
            if not stored_info:
                return False
                
            stored_hash, _ = stored_info
            return current_hash == stored_hash
            
        except Exception as e:
            self.logger.error(f"Error verifying integrity for {filepath}: {e}")
            return False
            
    def cleanup_missing_files(self, file_handler):
        removed_count = 0
        
        try:
            hashes_to_remove = []
            
            for file_hash, file_info in self.checksums.items():
                filepath = file_info.get('filepath', '')
                
                if filepath and not file_handler.exists(filepath):
                    duplicates = file_info.get('duplicates', [])
                    
                    if duplicates:
                        valid_duplicate = None
                        for dup_info in duplicates:
                            dup_filepath = dup_info.get('filepath', '')
                            if dup_filepath and file_handler.exists(dup_filepath):
                                valid_duplicate = dup_info
                                break
                                
                        if valid_duplicate:
                            file_info.update(valid_duplicate)
                            remaining_duplicates = [d for d in duplicates if d != valid_duplicate]
                            if remaining_duplicates:
                                file_info['duplicates'] = remaining_duplicates
                            else:
                                file_info.pop('duplicates', None)
                        else:
                            hashes_to_remove.append(file_hash)
                    else:
                        hashes_to_remove.append(file_hash)
                        
                else:
                    duplicates = file_info.get('duplicates', [])
                    valid_duplicates = []
                    
                    for dup_info in duplicates:
                        dup_filepath = dup_info.get('filepath', '')
                        if dup_filepath and file_handler.exists(dup_filepath):
                            valid_duplicates.append(dup_info)
                            
                    if len(valid_duplicates) != len(duplicates):
                        if valid_duplicates:
                            file_info['duplicates'] = valid_duplicates
                        else:
                            file_info.pop('duplicates', None)
                            
            for file_hash in hashes_to_remove:
                del self.checksums[file_hash]
                removed_count += 1
                
            if removed_count > 0:
                self._save_checksums()
                self.logger.info(f"Cleaned up {removed_count} missing file entries")
                
        except Exception as e:
            self.logger.error(f"Error during cleanup: {e}")
            
        return removed_count
        
    def get_statistics(self) -> Dict[str, int]:
        total_files = len(self.checksums)
        total_duplicates = 0
        total_size_saved = 0
        
        for file_info in self.checksums.values():
            duplicates = file_info.get('duplicates', [])
            if duplicates:
                total_duplicates += len(duplicates)
                file_size = file_info.get('size', 0)
                total_size_saved += file_size * len(duplicates)
                
        return {
            'total_files': total_files,
            'total_duplicates': total_duplicates,
            'potential_size_saved': total_size_saved,
            'unique_files': total_files - total_duplicates
        }
        
    def export_report(self, output_file: str) -> bool:
        try:
            report = {
                'generation_date': datetime.now().isoformat(),
                'statistics': self.get_statistics(),
                'duplicate_groups': []
            }
            
            duplicates = self.find_duplicates()
            for file_hash, file_paths in duplicates:
                file_info = self.checksums.get(file_hash, {})
                group = {
                    'hash': file_hash,
                    'file_size': file_info.get('size', 0),
                    'files': file_paths
                }
                report['duplicate_groups'].append(group)
                
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False)
                
            return True
            
        except Exception as e:
            self.logger.error(f"Error exporting report: {e}")
            return False