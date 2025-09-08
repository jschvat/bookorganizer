import json
import os
import time
from typing import Dict, Any, Optional
from datetime import datetime
import logging


class ConfigManager:
    def __init__(self, config_file: str = "config.json", source_directory: str = None):
        self.base_config_file = config_file
        self.source_directory = source_directory
        self.config_file = self._determine_config_path()
        self.config = self._load_config()
        self.logger = logging.getLogger(__name__)
        
    def _determine_config_path(self) -> str:
        """Determine which config file to use - source directory takes precedence."""
        # If source directory is specified, prefer hidden config file there
        if self.source_directory and os.path.exists(self.source_directory):
            source_config = os.path.join(self.source_directory, f".{self.base_config_file}")
            if os.path.exists(source_config):
                return source_config
                
        # Check if source directory config should be created
        root_config = self.base_config_file
        if self.source_directory and os.path.exists(self.source_directory):
            # If root config exists but source doesn't, copy to source
            if os.path.exists(root_config):
                source_config = os.path.join(self.source_directory, f".{self.base_config_file}")
                try:
                    import shutil
                    shutil.copy2(root_config, source_config)
                    return source_config
                except:
                    pass
            else:
                # Create new config in source directory
                return os.path.join(self.source_directory, f".{self.base_config_file}")
                
        # Fall back to root directory
        return root_config
    
    def update_source_directory(self, source_directory: str):
        """Update the source directory and migrate config if needed."""
        if self.source_directory == source_directory:
            return
            
        old_config = self.config.copy()
        self.source_directory = source_directory
        new_config_path = self._determine_config_path()
        
        # If path changed, save current config and reload
        if new_config_path != self.config_file:
            self.save_config()  # Save to old location
            self.config_file = new_config_path
            self.config = self._load_config()
            # Merge any settings that don't exist in new location
            for key, value in old_config.items():
                if key not in self.config:
                    self.config[key] = value
            self.save_config()  # Save merged config to new location
        
    def _get_default_config(self) -> Dict[str, Any]:
        return {
            "connections": {},
            "last_connection": {
                "type": "local",
                "name": ""
            },
            "organization": {
                "recursive": True,
                "move_files": True,
                "create_structure": True,
                "auto_categorize": True,
                "prompt_on_conflicts": True,
                "prompt_on_duplicates": True
            },
            "categories": {
                "auto_save": True,
                "backup_on_changes": True
            },
            "duplicate_detection": {
                "enabled": True,
                "hash_algorithm": "sha256",
                "auto_cleanup": False
            },
            "ui": {
                "theme": "default",
                "window_size": "900x700",
                "auto_refresh": True,
                "log_level": "INFO"
            },
            "paths": {
                "last_source": "",
                "last_destination": "",
                "default_organization_root": ""
            }
        }
        
    def _load_config(self) -> Dict[str, Any]:
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    loaded_config = json.load(f)
                    
                default_config = self._get_default_config()
                self._merge_config(default_config, loaded_config)
                return default_config
                
            except Exception as e:
                print(f"Error loading config: {e}")
                
        return self._get_default_config()
        
    def _merge_config(self, default: Dict[str, Any], loaded: Dict[str, Any]):
        for key, value in loaded.items():
            if key in default:
                if isinstance(value, dict) and isinstance(default[key], dict):
                    self._merge_config(default[key], value)
                else:
                    default[key] = value
                    
    def save_config(self) -> bool:
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            self.logger.error(f"Error saving config: {e}")
            return False
            
    def get(self, key_path: str, default: Any = None) -> Any:
        keys = key_path.split('.')
        value = self.config
        
        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default
            
    def set(self, key_path: str, value: Any) -> bool:
        keys = key_path.split('.')
        config_ref = self.config
        
        try:
            for key in keys[:-1]:
                if key not in config_ref:
                    config_ref[key] = {}
                config_ref = config_ref[key]
                
            config_ref[keys[-1]] = value
            return self.save_config()
        except Exception as e:
            self.logger.error(f"Error setting config value: {e}")
            return False
            
    def save_connection(self, name: str, connection_config: Dict[str, Any]) -> bool:
        if 'connections' not in self.config:
            self.config['connections'] = {}
            
        self.config['connections'][name] = connection_config
        return self.save_config()
        
    def get_connection(self, name: str) -> Optional[Dict[str, Any]]:
        return self.config.get('connections', {}).get(name)
        
    def get_all_connections(self) -> Dict[str, Dict[str, Any]]:
        return self.config.get('connections', {})
        
    def delete_connection(self, name: str) -> bool:
        if name in self.config.get('connections', {}):
            del self.config['connections'][name]
            return self.save_config()
        return False
        
    def set_last_connection(self, conn_type: str, name: str = "") -> bool:
        self.config['last_connection'] = {
            'type': conn_type,
            'name': name
        }
        return self.save_config()
        
    def get_last_connection(self) -> Dict[str, str]:
        return self.config.get('last_connection', {'type': 'local', 'name': ''})
        
    def update_paths(self, source: str = None, destination: str = None) -> bool:
        if source:
            self.set('paths.last_source', source)
        if destination:
            self.set('paths.last_destination', destination)
        return True
        
    def get_organization_settings(self) -> Dict[str, Any]:
        return self.config.get('organization', {})
        
    def update_organization_settings(self, settings: Dict[str, Any]) -> bool:
        if 'organization' not in self.config:
            self.config['organization'] = {}
            
        self.config['organization'].update(settings)
        return self.save_config()
        
    def backup_config(self, backup_file: str = None) -> bool:
        if not backup_file:
            timestamp = int(time.time())
            backup_file = f"{self.config_file}.backup.{timestamp}"
            
        try:
            import shutil
            shutil.copy2(self.config_file, backup_file)
            return True
        except Exception as e:
            self.logger.error(f"Error creating backup: {e}")
            return False
            
    def restore_config(self, backup_file: str) -> bool:
        try:
            import shutil
            shutil.copy2(backup_file, self.config_file)
            self.config = self._load_config()
            return True
        except Exception as e:
            self.logger.error(f"Error restoring backup: {e}")
            return False
            
    def reset_to_defaults(self) -> bool:
        self.config = self._get_default_config()
        return self.save_config()
        
    def export_settings(self, export_file: str) -> bool:
        try:
            export_data = {
                'config': self.config,
                'export_date': datetime.now().isoformat(),
                'version': '1.0'
            }
            
            with open(export_file, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            self.logger.error(f"Error exporting settings: {e}")
            return False
            
    def import_settings(self, import_file: str) -> bool:
        try:
            with open(import_file, 'r', encoding='utf-8') as f:
                import_data = json.load(f)
                
            if 'config' in import_data:
                self.config = import_data['config']
                return self.save_config()
            else:
                self.logger.error("Invalid import file format")
                return False
        except Exception as e:
            self.logger.error(f"Error importing settings: {e}")
            return False