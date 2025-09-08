import os
import shutil
import hashlib
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Optional
import tempfile

# Optional imports
try:
    import ftplib
    FTP_AVAILABLE = True
except ImportError:
    FTP_AVAILABLE = False

try:
    import paramiko
    import stat
    SSH_AVAILABLE = True
except ImportError:
    SSH_AVAILABLE = False

try:
    from smb.SMBConnection import SMBConnection
    from smb import smb_structs
    SMB_AVAILABLE = True
except ImportError:
    SMB_AVAILABLE = False


class FileHandler(ABC):
    @abstractmethod
    def connect(self) -> bool:
        pass
    
    @abstractmethod
    def test_connection(self) -> bool:
        pass
    
    @abstractmethod
    def list_files(self, path: str, recursive: bool = False) -> List[str]:
        pass
    
    @abstractmethod
    def exists(self, path: str) -> bool:
        pass
    
    @abstractmethod
    def create_directories(self, path: str) -> bool:
        pass
    
    @abstractmethod
    def copy_file(self, src: str, dest: str) -> bool:
        pass
    
    @abstractmethod
    def move_file(self, src: str, dest: str) -> bool:
        pass
    
    @abstractmethod
    def get_file_hash(self, path: str) -> str:
        pass
    
    @abstractmethod
    def disconnect(self):
        pass
    
    def move(self, src: str, dest: str) -> bool:
        """Move file from src to dest path."""
        return self.move_file(src, dest)
    
    def listdir(self, path: str) -> List[str]:
        """List items in directory."""
        raise NotImplementedError("listdir method not implemented for this file handler")
    
    def rmdir(self, path: str) -> bool:
        """Remove empty directory."""
        raise NotImplementedError("rmdir method not implemented for this file handler")
    
    def walk(self, path: str, topdown: bool = True):
        """Walk directory tree similar to os.walk."""
        # Default implementation using listdir - can be overridden for efficiency
        try:
            items = self.listdir(path)
            dirs = []
            files = []
            
            for item in items:
                item_path = os.path.join(path, item).replace('\\', '/')
                if self.is_directory(item_path):
                    dirs.append(item)
                else:
                    files.append(item)
            
            if topdown:
                yield path, dirs, files
                
            for dir_name in dirs:
                dir_path = os.path.join(path, dir_name).replace('\\', '/')
                yield from self.walk(dir_path, topdown)
                
            if not topdown:
                yield path, dirs, files
                
        except Exception:
            return
    
    def is_directory(self, path: str) -> bool:
        """Check if path is a directory."""
        raise NotImplementedError("is_directory method not implemented for this file handler")


class LocalFileHandler(FileHandler):
    def __init__(self):
        self.connected = True
        
    def connect(self) -> bool:
        return True
        
    def test_connection(self) -> bool:
        return True
        
    def list_files(self, path: str, recursive: bool = False) -> List[str]:
        files = []
        path_obj = Path(path)
        
        if not path_obj.exists():
            return files
            
        if recursive:
            for file_path in path_obj.rglob('*'):
                if file_path.is_file():
                    files.append(str(file_path))
        else:
            for file_path in path_obj.iterdir():
                if file_path.is_file():
                    files.append(str(file_path))
                    
        return files
        
    def exists(self, path: str) -> bool:
        return Path(path).exists()
        
    def create_directories(self, path: str) -> bool:
        try:
            Path(path).mkdir(parents=True, exist_ok=True)
            return True
        except Exception:
            return False
            
    def copy_file(self, src: str, dest: str) -> bool:
        try:
            shutil.copy2(src, dest)
            return True
        except Exception:
            return False
            
    def move_file(self, src: str, dest: str) -> bool:
        try:
            shutil.move(src, dest)
            return True
        except Exception:
            return False
            
    def get_file_hash(self, path: str) -> str:
        sha256_hash = hashlib.sha256()
        try:
            with open(path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(chunk)
            return sha256_hash.hexdigest()
        except Exception:
            return ""
            
    def disconnect(self):
        pass
    
    def move(self, src: str, dest: str) -> bool:
        """Move file from src to dest path."""
        return self.move_file(src, dest)
    
    def listdir(self, path: str) -> List[str]:
        """List items in directory."""
        try:
            return os.listdir(path)
        except Exception:
            return []
    
    def rmdir(self, path: str) -> bool:
        """Remove empty directory."""
        try:
            os.rmdir(path)
            return True
        except Exception:
            return False
    
    def is_directory(self, path: str) -> bool:
        """Check if path is a directory."""
        return os.path.isdir(path)


class SMBFileHandler(FileHandler):
    def __init__(self, host: str, port: int, username: str, password: str, share: str, domain: str = ""):
        if not SMB_AVAILABLE:
            raise ImportError("SMB support not available. Install with: pip install pysmb")
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.share = share
        self.domain = domain
        self.connection = None
        self.connected = False
        
    def connect(self) -> bool:
        try:
            self.connection = SMBConnection(
                self.username, 
                self.password, 
                "client_machine", 
                self.host, 
                domain=self.domain,
                use_ntlm_v2=True
            )
            self.connected = self.connection.connect(self.host, self.port)
            return self.connected
        except Exception:
            return False
            
    def test_connection(self) -> bool:
        try:
            if self.connect():
                self.disconnect()
                return True
            return False
        except Exception:
            return False
            
    def list_files(self, path: str, recursive: bool = False) -> List[str]:
        files = []
        if not self.connected:
            return files
            
        try:
            items = self.connection.listPath(self.share, path)
            for item in items:
                if item.filename not in ['.', '..']:
                    full_path = f"{path}/{item.filename}".replace('//', '/')
                    if not item.isDirectory:
                        files.append(full_path)
                    elif recursive and item.isDirectory:
                        files.extend(self.list_files(full_path, recursive=True))
        except Exception:
            pass
            
        return files
        
    def exists(self, path: str) -> bool:
        if not self.connected:
            return False
            
        try:
            dirname = os.path.dirname(path)
            filename = os.path.basename(path)
            items = self.connection.listPath(self.share, dirname)
            return any(item.filename == filename for item in items)
        except Exception:
            return False
            
    def create_directories(self, path: str) -> bool:
        if not self.connected:
            return False
            
        try:
            parts = path.strip('/').split('/')
            current_path = ""
            
            for part in parts:
                current_path = f"{current_path}/{part}" if current_path else part
                if not self.exists(current_path):
                    self.connection.createDirectory(self.share, current_path)
            return True
        except Exception:
            return False
            
    def copy_file(self, src: str, dest: str) -> bool:
        return self._transfer_file(src, dest, move=False)
        
    def move_file(self, src: str, dest: str) -> bool:
        return self._transfer_file(src, dest, move=True)
        
    def _transfer_file(self, src: str, dest: str, move: bool = False) -> bool:
        if not self.connected:
            return False
            
        try:
            with tempfile.NamedTemporaryFile() as temp_file:
                with open(temp_file.name, 'wb') as f:
                    self.connection.retrieveFile(self.share, src, f)
                
                with open(temp_file.name, 'rb') as f:
                    self.connection.storeFile(self.share, dest, f)
                    
                if move:
                    self.connection.deleteFiles(self.share, src)
                    
            return True
        except Exception:
            return False
            
    def get_file_hash(self, path: str) -> str:
        if not self.connected:
            return ""
            
        try:
            sha256_hash = hashlib.sha256()
            with tempfile.NamedTemporaryFile() as temp_file:
                with open(temp_file.name, 'wb') as f:
                    self.connection.retrieveFile(self.share, path, f)
                
                with open(temp_file.name, 'rb') as f:
                    for chunk in iter(lambda: f.read(4096), b""):
                        sha256_hash.update(chunk)
                        
            return sha256_hash.hexdigest()
        except Exception:
            return ""
            
    def disconnect(self):
        if self.connection:
            self.connection.close()
            self.connected = False


class FTPFileHandler(FileHandler):
    def __init__(self, host: str, port: int, username: str, password: str):
        if not FTP_AVAILABLE:
            raise ImportError("FTP support not available. This should be built-in with Python.")
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.connection = None
        self.connected = False
        
    def connect(self) -> bool:
        try:
            self.connection = ftplib.FTP()
            self.connection.connect(self.host, self.port)
            self.connection.login(self.username, self.password)
            self.connected = True
            return True
        except Exception:
            return False
            
    def test_connection(self) -> bool:
        try:
            if self.connect():
                self.disconnect()
                return True
            return False
        except Exception:
            return False
            
    def list_files(self, path: str, recursive: bool = False) -> List[str]:
        files = []
        if not self.connected:
            return files
            
        try:
            original_cwd = self.connection.pwd()
            self.connection.cwd(path)
            
            items = []
            self.connection.retrlines('LIST', items.append)
            
            for item in items:
                parts = item.split()
                if len(parts) >= 9:
                    filename = ' '.join(parts[8:])
                    full_path = f"{path}/{filename}".replace('//', '/')
                    
                    if item.startswith('d'):
                        if recursive and filename not in ['.', '..']:
                            files.extend(self.list_files(full_path, recursive=True))
                    else:
                        files.append(full_path)
                        
            self.connection.cwd(original_cwd)
        except Exception:
            pass
            
        return files
        
    def exists(self, path: str) -> bool:
        if not self.connected:
            return False
            
        try:
            size = self.connection.size(path)
            return size is not None
        except Exception:
            return False
            
    def create_directories(self, path: str) -> bool:
        if not self.connected:
            return False
            
        try:
            parts = path.strip('/').split('/')
            current_path = ""
            
            for part in parts:
                current_path = f"{current_path}/{part}" if current_path else f"/{part}"
                try:
                    self.connection.mkd(current_path)
                except ftplib.error_perm:
                    pass
            return True
        except Exception:
            return False
            
    def copy_file(self, src: str, dest: str) -> bool:
        return self._transfer_file(src, dest, move=False)
        
    def move_file(self, src: str, dest: str) -> bool:
        return self._transfer_file(src, dest, move=True)
        
    def _transfer_file(self, src: str, dest: str, move: bool = False) -> bool:
        if not self.connected:
            return False
            
        try:
            with tempfile.NamedTemporaryFile() as temp_file:
                with open(temp_file.name, 'wb') as f:
                    self.connection.retrbinary(f'RETR {src}', f.write)
                
                with open(temp_file.name, 'rb') as f:
                    self.connection.storbinary(f'STOR {dest}', f)
                    
                if move:
                    self.connection.delete(src)
                    
            return True
        except Exception:
            return False
            
    def get_file_hash(self, path: str) -> str:
        if not self.connected:
            return ""
            
        try:
            sha256_hash = hashlib.sha256()
            
            def update_hash(data):
                sha256_hash.update(data)
                
            self.connection.retrbinary(f'RETR {path}', update_hash)
            return sha256_hash.hexdigest()
        except Exception:
            return ""
            
    def disconnect(self):
        if self.connection:
            try:
                self.connection.quit()
            except Exception:
                pass
            self.connected = False


class SSHFileHandler(FileHandler):
    def __init__(self, host: str, port: int, username: str, password: str, key_file: str = None):
        if not SSH_AVAILABLE:
            raise ImportError("SSH support not available. Install with: pip install paramiko")
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.key_file = key_file
        self.ssh_client = None
        self.sftp_client = None
        self.connected = False
        
    def connect(self) -> bool:
        try:
            self.ssh_client = paramiko.SSHClient()
            self.ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            if self.key_file:
                key = paramiko.RSAKey.from_private_key_file(self.key_file)
                self.ssh_client.connect(self.host, self.port, self.username, pkey=key)
            else:
                self.ssh_client.connect(self.host, self.port, self.username, self.password)
                
            self.sftp_client = self.ssh_client.open_sftp()
            self.connected = True
            return True
        except Exception:
            return False
            
    def test_connection(self) -> bool:
        try:
            if self.connect():
                self.disconnect()
                return True
            return False
        except Exception:
            return False
            
    def list_files(self, path: str, recursive: bool = False) -> List[str]:
        files = []
        if not self.connected:
            return files
            
        try:
            items = self.sftp_client.listdir_attr(path)
            for item in items:
                full_path = f"{path}/{item.filename}".replace('//', '/')
                
                if stat.S_ISREG(item.st_mode):
                    files.append(full_path)
                elif recursive and stat.S_ISDIR(item.st_mode):
                    files.extend(self.list_files(full_path, recursive=True))
        except Exception:
            pass
            
        return files
        
    def exists(self, path: str) -> bool:
        if not self.connected:
            return False
            
        try:
            self.sftp_client.stat(path)
            return True
        except Exception:
            return False
            
    def create_directories(self, path: str) -> bool:
        if not self.connected:
            return False
            
        try:
            parts = path.strip('/').split('/')
            current_path = ""
            
            for part in parts:
                current_path = f"{current_path}/{part}" if current_path else f"/{part}"
                try:
                    self.sftp_client.mkdir(current_path)
                except Exception:
                    pass
            return True
        except Exception:
            return False
            
    def copy_file(self, src: str, dest: str) -> bool:
        if not self.connected:
            return False
            
        try:
            stdin, stdout, stderr = self.ssh_client.exec_command(f'cp "{src}" "{dest}"')
            return stdout.channel.recv_exit_status() == 0
        except Exception:
            return False
            
    def move_file(self, src: str, dest: str) -> bool:
        if not self.connected:
            return False
            
        try:
            stdin, stdout, stderr = self.ssh_client.exec_command(f'mv "{src}" "{dest}"')
            return stdout.channel.recv_exit_status() == 0
        except Exception:
            return False
            
    def get_file_hash(self, path: str) -> str:
        if not self.connected:
            return ""
            
        try:
            stdin, stdout, stderr = self.ssh_client.exec_command(f'sha256sum "{path}"')
            result = stdout.read().decode().strip()
            return result.split()[0] if result else ""
        except Exception:
            return ""
            
    def disconnect(self):
        if self.sftp_client:
            self.sftp_client.close()
        if self.ssh_client:
            self.ssh_client.close()
        self.connected = False