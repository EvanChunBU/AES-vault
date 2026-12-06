from binary_format import deserialize_archive
from archive import serialize_directory
from decrypt import decrypt_data

def verify_archive(directory, encrypted_file):
    original_dirs, original_files = deserialize_archive(serialize_directory(directory))
    dec_data = decrypt_data(encrypted_file)
    recovered_dirs, recovered_files = deserialize_archive(dec_data)
    files_match =  (original_files) == (recovered_files)
    directories_match = set(original_dirs) == set(recovered_dirs)
    return files_match and directories_match
