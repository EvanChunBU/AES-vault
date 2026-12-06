import secrets
import os
from filesystem import sync_directory
from keyload import load_key
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from archive import serialize_directory
from verify import verify_archive

def encrypt_directory(directory, output_file):
    key = load_key()
    nonce = secrets.token_bytes(12)
    plaintext = serialize_directory(directory)

    cipher = AESGCM(key)
    ciphertext = cipher.encrypt(nonce, plaintext, None)
    encrypted_data = nonce + ciphertext
    temporary_file = output_file + "." + secrets.token_hex(8) + (".tmp")

    temporary_created = False
    published = False

    try:
        with open(temporary_file, "xb") as file:
            temporary_created = True
            file.write(encrypted_data)
            file.flush()
            os.fsync(file.fileno())

        if not verify_archive(directory, temporary_file):
            raise RuntimeError(f"Temporary archive verification failed: {temporary_file}")

        os.link(temporary_file, output_file)
        published = True
        parent_directory = os.path.dirname(os.path.abspath(output_file))
        sync_directory(parent_directory)
        os.unlink(temporary_file)
        sync_directory(parent_directory)
    except Exception:
        try:
            if (temporary_created and not published):
                os.unlink(temporary_file)
        except OSError as cleanup_error:
            print(f"Warning: Failed to remove temporary archive '{temporary_file}': {cleanup_error}")
        raise
