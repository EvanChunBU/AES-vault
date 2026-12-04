import os
from binary_format import serialize_archive

def load_file(full_path):
    with open(full_path, "rb") as file:
        data = file.read()
    return data

def serialize_directory(directory):
    validate_source_path(directory)
    if not os.path.isdir(directory):
        raise NotADirectoryError(f"Not a Directory: {directory}")
    archive = {}
    directories = []
    for root, dirs, files in os.walk(directory, onerror = handle_walk_error):
        for filename in files:
            full_path = os.path.join(root, filename)
            validate_source_path(full_path)
            data = load_file(full_path)
            relpath = os.path.relpath(full_path, directory)
            archive[relpath] = data
        for item in dirs:
            full_path = os.path.join(root, item)
            validate_source_path(full_path)
            relpath = os.path.relpath(full_path, directory)
            directories.append(relpath)
    
    serialized_payload = serialize_archive(directories, archive)
    return serialized_payload

def handle_walk_error(error):
    raise error

def validate_source_path(path):
    if os.path.islink(path):
        raise ValueError(f"Supplied path is a symbolic link: {path}")
    elif not os.path.exists(path):
        raise FileNotFoundError(f"Path does not exist: {path}")
    elif not (os.path.isfile(path) or os.path.isdir(path)):
        raise ValueError(f"Unsupported filesystem object: {path}")
