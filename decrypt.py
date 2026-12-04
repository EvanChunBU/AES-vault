import os
from binary_format import deserialize_archive
from keyload import load_key
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def load_encrypted_data(filename):
    with open(filename, "rb") as file:
        data = file.read()
    return data

def validate_path(base_path, target_path):
    resolved_path = os.path.realpath(target_path)
    common_path = os.path.commonpath([resolved_path, base_path])
    if common_path != base_path:
        raise ValueError("Invalid recovery path")
    return resolved_path

def decrypt_directory(input_file, output_directory):

    decrypted = decrypt_data(input_file)
    base_path = os.path.realpath(output_directory)
    directories, archive = deserialize_archive(decrypted)
    os.makedirs(base_path, exist_ok=True)

    for file in directories:
        new_path = os.path.join(output_directory, file)
        resolved_new_path = validate_path(base_path, new_path)
        os.makedirs(resolved_new_path, exist_ok=True)

    for path, data in archive.items():
        new_path = os.path.join(output_directory, path)

        new_resolved_path = validate_path(base_path, new_path)
        parent_directory = os.path.dirname(new_resolved_path)
        os.makedirs(parent_directory, exist_ok=True)

        with open(new_resolved_path, "xb") as file:
            file.write(data)

def decrypt_data(input_file):
    data = load_encrypted_data(input_file)
    nonce = data[0:12]
    ciphertext = data[12:]
    key = load_key()
    cipher = AESGCM(key)
    return cipher.decrypt(nonce, ciphertext, None)
