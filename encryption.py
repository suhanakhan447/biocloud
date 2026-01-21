# encryption.py
import hashlib
import os
from cryptography.fernet import Fernet
import base64

class FileEncryptor:
    def __init__(self, key=None):
        # Generate or use provided key
        if key:
            self.key = key
        else:
            self.key = Fernet.generate_key()
        
        self.cipher = Fernet(self.key)
    
    def encrypt_file(self, input_path, output_path):
        """Encrypt a file and return hash"""
        try:
            # Read file content
            with open(input_path, 'rb') as f:
                data = f.read()
            
            # Calculate hash
            file_hash = hashlib.sha256(data).hexdigest()
            
            # Encrypt data
            encrypted_data = self.cipher.encrypt(data)
            
            # Write encrypted file
            with open(output_path, 'wb') as f:
                f.write(encrypted_data)
            
            return {
                'success': True,
                'hash': file_hash,
                'original_size': len(data),
                'encrypted_size': len(encrypted_data)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def decrypt_file(self, input_path, output_path):
        """Decrypt a file"""
        try:
            # Read encrypted data
            with open(input_path, 'rb') as f:
                encrypted_data = f.read()
            
            # Decrypt data
            decrypted_data = self.cipher.decrypt(encrypted_data)
            
            # Write decrypted file
            with open(output_path, 'wb') as f:
                f.write(decrypted_data)
            
            return {
                'success': True,
                'size': len(decrypted_data)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

# Create a global encryptor instance
encryptor = FileEncryptor()