import os
import tempfile
import shutil
import sys
from binary_format import deserialize_archive
from keyload import load_key
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from archive import handle_walk_error
from archive import serialize_directory
from filesystem import sync_directory, rename_noreplace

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
    output_directory = os.path.abspath(output_directory)
    if os.path.lexists(output_directory):
        raise FileExistsError(f"Recovery destination already exists: {output_directory}")

    parent_directory = os.path.dirname(output_directory)

    decrypted = decrypt_data(input_file)
    directories, archive = deserialize_archive(decrypted)
    temporary_directory = tempfile.mkdtemp(prefix="recovery-", dir=parent_directory)
    published = False
    try:
        base_path = os.path.realpath(temporary_directory)

        for file in directories:
            new_path = os.path.join(temporary_directory, file)
            resolved_new_path = validate_path(base_path, new_path)
            os.makedirs(resolved_new_path, exist_ok=True)

        for path, data in archive.items():
            new_path = os.path.join(temporary_directory, path)

            new_resolved_path = validate_path(base_path, new_path)
            file_parent_directory = os.path.dirname(new_resolved_path)
            os.makedirs(file_parent_directory, exist_ok=True)

            with open(new_resolved_path, "xb") as file:
                file.write(data)
                file.flush()
                os.fsync(file.fileno())

        sync_recovered_directories(temporary_directory)
        if not verify_recovered_directory(temporary_directory, directories, archive):
            raise RuntimeError(f"Recovered directory verification failed: {temporary_directory}")

        rename_noreplace(temporary_directory, output_directory)
        published = True
        sync_directory(parent_directory)
    except Exception:
        try:
            if not published:
                shutil.rmtree(temporary_directory)
        except OSError as cleanup_error:
            print(f"cleanup error for {temporary_directory}, {cleanup_error}", file=sys.stderr)
        raise

def decrypt_data(input_file):
    data = load_encrypted_data(input_file)
    nonce = data[0:12]
    ciphertext = data[12:]
    key = load_key()
    cipher = AESGCM(key)
    return cipher.decrypt(nonce, ciphertext, None)

def sync_recovered_directories(directory):
    for root, _, _ in os.walk(directory, topdown=False, onerror=handle_walk_error):
        sync_directory(root)

def verify_recovered_directory(directory, expected_dirs, expected_files):
    serialized_files = serialize_directory(directory)
    recovered_dir, recovered_files = deserialize_archive(serialized_files)
    directories_match =  set(recovered_dir) == set(expected_dirs)
    files_match = (expected_files) == (recovered_files)
    return files_match and directories_match
