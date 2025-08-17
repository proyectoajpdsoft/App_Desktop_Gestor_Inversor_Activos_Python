# utils/encryption.py

from cryptography.fernet import Fernet
import os

# Fichero para guardar la clave. Guárdalo de forma segura.
KEY_FILE = "secret.key"

def _generate_key():
    """Genera una clave y la guarda en un fichero."""
    key = Fernet.generate_key()
    with open(KEY_FILE, "wb") as key_file:
        key_file.write(key)
    return key

def _load_key():
    """Carga la clave desde el fichero, o la genera si no existe."""
    if not os.path.exists(KEY_FILE):
        return _generate_key()
    with open(KEY_FILE, "rb") as key_file:
        return key_file.read()

def encrypt_password(password):
    """Encripta una contraseña."""
    if not password:
        return ""
    key = _load_key()
    f = Fernet(key)
    encrypted_password = f.encrypt(password.encode())
    return encrypted_password.decode()

def decrypt_password(encrypted_password):
    """Desencripta una contraseña."""
    if not encrypted_password:
        return ""
    key = _load_key()
    f = Fernet(key)
    try:
        decrypted_password = f.decrypt(encrypted_password.encode())
        return decrypted_password.decode()
    except Exception as e:
        print(f"Error al desencriptar: {e}")
        return "" # Devuelve vacío si la clave ha cambiado o el texto es inválido