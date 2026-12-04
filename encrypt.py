import secrets
from keyload import load_key
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from archive import serialize_directory

def encrypt_directory(directory, output_file):
    key = load_key()
    nonce = secrets.token_bytes(12)
    plaintext = serialize_directory(directory)


    cipher = AESGCM(key)
    ciphertext = cipher.encrypt(nonce, plaintext, None)
    encrypted_data = nonce + ciphertext

    with open(output_file, "xb") as file:
        file.write(encrypted_data)

