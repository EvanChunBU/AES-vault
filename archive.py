import os
from binary_format import serialize_archive

def load_file(full_path):
    with open(full_path, "rb") as file:
        before = os.fstat(file.fileno())
        data = file.read()
        after = os.fstat(file.fileno())
        current_metadata = os.lstat(full_path)
        before_metadata = metadata_tuple(before)
        current_metadata_attr = (current_metadata.st_ino, current_metadata.st_dev)
        after_metadata = metadata_tuple(after)
    if after_metadata!=before_metadata:
        raise RuntimeError(f"File changed during reading: {full_path}")
    elif len(data) != before.st_size:
        raise RuntimeError(f"File size mismatch: {full_path}. Expected {before.st_size} bytes, but read {len(data)} bytes.")
    elif current_metadata_attr != (after.st_ino, after.st_dev):
        raise RuntimeError(f"File path changed during reading: {full_path}")
    return data

def serialize_directory(directory):
    validate_source_path(directory)
    if not os.path.isdir(directory):
        raise NotADirectoryError(f"Not a Directory: {directory}")

    before_snapshot = snapshot_directory(directory)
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
    after_snapshot = snapshot_directory(directory)
    if before_snapshot != after_snapshot:
        raise RuntimeError(f"Directory changed during serialization: {directory}")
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

def snapshot_directory(directory):
    dictionary = {}
    validate_source_path(directory)
    if not os.path.isdir(directory):
        raise NotADirectoryError(f"Not a Directory: {directory}")
    directory_metadata = os.lstat(directory)
    full_directory_metadata = metadata_tuple(directory_metadata)
    dictionary["."] = full_directory_metadata
    for root, dirs, files in os.walk(directory, onerror=handle_walk_error):
        for item in dirs + files:
            full_path = os.path.join(root, item)
            validate_source_path(full_path)
            metadata = os.lstat(full_path)
            full_metadata = metadata_tuple(metadata)
            rel_path = os.path.relpath(full_path, directory)
            dictionary[rel_path] = full_metadata
    return dictionary

def metadata_tuple(metadata):
    return (metadata.st_size, metadata.st_mtime_ns, metadata.st_ctime_ns, metadata.st_ino, metadata.st_dev, metadata.st_mode)
