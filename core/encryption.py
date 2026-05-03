import os
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
from config import KEY_FILE, DATABASE_DIR

class EncryptionManager:
    def __init__(self):
        self.fernet = None
        self.salt = None
    
    def generate_key(self):
        return Fernet.generate_key()
    
    def save_key(self, key):
        with open(KEY_FILE, 'wb') as f:
            f.write(key)
    
    def load_key(self):
        if os.path.exists(KEY_FILE):
            with open(KEY_FILE, 'rb') as f:
                return f.read()
        return None
    
    def derive_key_from_password(self, password, salt=None):
        if salt is None:
            salt = os.urandom(16)
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
            backend=default_backend()
        )
        
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key, salt
    
    def encrypt(self, data):
        if not self.fernet:
            raise ValueError("加密密钥未初始化")
        
        if isinstance(data, str):
            data = data.encode('utf-8')
        
        return self.fernet.encrypt(data)
    
    def decrypt(self, encrypted_data):
        if not self.fernet:
            raise ValueError("加密密钥未初始化")
        
        if isinstance(encrypted_data, str):
            encrypted_data = encrypted_data.encode('utf-8')
        
        return self.fernet.decrypt(encrypted_data).decode('utf-8')
    
    def set_key(self, key):
        self.fernet = Fernet(key)
    
    def is_key_set(self):
        return self.fernet is not None

# 全局加密管理器实例
encryption_manager = EncryptionManager()
