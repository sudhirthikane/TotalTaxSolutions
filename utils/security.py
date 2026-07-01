import os
from cryptography.fernet import Fernet

KEY_FILE = "secret.key"

def _load_or_generate_key():
    """Loads the encryption key from file, or generates a new one if it doesn't exist."""
    if not os.path.exists(KEY_FILE):
        key = Fernet.generate_key()
        with open(KEY_FILE, "wb") as key_file:
            key_file.write(key)
    with open(KEY_FILE, "rb") as key_file:
        return key_file.read()

# Initialize the global cipher suite
try:
    _cipher_suite = Fernet(_load_or_generate_key())
except Exception as e:
    print(f"CRITICAL ERROR: Failed to initialize encryption suite. {e}")
    _cipher_suite = None

def encrypt_data(data: str) -> str:
    """
    Encrypts raw string data (e.g., PAN, JSON state) using AES-256.
    Returns a secure string cipher.
    """
    if not data or not _cipher_suite:
        return data
    try:
        encoded_text = data.encode('utf-8')
        encrypted_text = _cipher_suite.encrypt(encoded_text)
        return encrypted_text.decode('utf-8')
    except Exception as e:
        print(f"Encryption failed: {e}")
        return ""

def decrypt_data(encrypted_data: str) -> str:
    """
    Decrypts the AES-256 cipher back into raw string data.
    """
    if not encrypted_data or not _cipher_suite:
        return encrypted_data
    try:
        decrypted_text = _cipher_suite.decrypt(encrypted_data.encode('utf-8'))
        return decrypted_text.decode('utf-8')
    except Exception as e:
        print(f"Decryption failed (Invalid Key or Corrupted Data): {e}")
        return ""
