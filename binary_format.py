from pathlib import PurePosixPath
import unicodedata
MAGIC = b"AVLT"
VERSION = 1

VERSION_SIZE = 1
DIRECTORY_COUNT_SIZE = 4
FILE_COUNT_SIZE = 4
STRING_LENGTH_SIZE = 4
FILE_LENGTH_SIZE = 8

HEADER_SIZE = (
    len(MAGIC)
    + VERSION_SIZE
    + DIRECTORY_COUNT_SIZE
    + FILE_COUNT_SIZE
)

def serialize_int(number, size):
    return number.to_bytes(size, "big")

def deserialize_int(data):
    return int.from_bytes(data, "big")

def serialize_string(string):
    return (serialize_int(len(string.encode("utf-8")), STRING_LENGTH_SIZE) + string.encode("utf-8"))

def deserialize_string(data, buffer):
    length, buffer = read_bytes(data, buffer, STRING_LENGTH_SIZE)
    length = deserialize_int(length)
    length, buffer = read_bytes(data, buffer, length)
    length = length.decode("utf-8")
    return length, buffer

def serialize_bytes(data):
   return serialize_int(len(data), FILE_LENGTH_SIZE) + data

def deserialize_bytes(data, buffer):
    length, buffer = read_bytes(data, buffer, FILE_LENGTH_SIZE)
    length = deserialize_int(length)
    length, buffer = read_bytes(data, buffer, length)
    return length, buffer

def serialize_header(directory_count, file_count):
    return MAGIC + serialize_int(VERSION, VERSION_SIZE) + serialize_int(directory_count, DIRECTORY_COUNT_SIZE) + serialize_int(file_count, FILE_COUNT_SIZE)

def deserialize_header(data):
    buffer = 0
    if len(data) < HEADER_SIZE:
        raise ValueError("invalid header size")
    field1 = data[buffer: buffer + len(MAGIC)]
    buffer += len(MAGIC)
    if field1 != MAGIC:
        raise ValueError("invalid magic bytes")
    field2 = data[buffer: buffer + VERSION_SIZE]
    buffer += VERSION_SIZE
    if deserialize_int(field2) != VERSION:
        raise ValueError("invalid version")

    directory_count, buffer = read_bytes(data, buffer, DIRECTORY_COUNT_SIZE)
    directory_count = deserialize_int(directory_count)
    file_count, buffer = read_bytes(data, buffer, FILE_COUNT_SIZE)
    file_count = deserialize_int(file_count)
    return directory_count, file_count, buffer

def serialize_directories(directories):
    empty_bytes = bytes()
    for file in directories:
        empty_bytes += (serialize_string(file))
    return empty_bytes

def deserialize_directories(data, buffer, directory_count):
    empty_list = []
    seen = set()
    for _ in range(directory_count):
        directory, buffer = (deserialize_string(data, buffer))
        if directory in seen:
            raise ValueError("duplicate directory path")
        seen.add(directory)
        empty_list.append(directory)
    
    return empty_list, buffer

def serialize_files(files):
    empty_bytes = bytes()
    for key in files:
        ser_str = serialize_string(key)
        ser_byte = serialize_bytes(files[key])
        empty_bytes += ser_str + ser_byte
    return empty_bytes

def deserialize_files(data, buffer, file_count):
    dictionary = {}
    for _ in range(file_count):
        des_string, buffer = deserialize_string(data, buffer)
        des_bytes, buffer = deserialize_bytes(data, buffer)
        if des_string in dictionary:
            raise ValueError("duplicate file path")
        dictionary[des_string] = (des_bytes)

    return dictionary, buffer

def serialize_archive(directories, files):
    ser_head = serialize_header(len(directories), len(files))
    ser_dir = serialize_directories(directories)
    ser_files = serialize_files(files)
    return ser_head + ser_dir + ser_files

def deserialize_archive(data):
    directory_count, file_count, buffer = deserialize_header(data)
    remaining_bytes = len(data) - buffer
    min_directory_bytes = directory_count*STRING_LENGTH_SIZE
    min_file_bytes = file_count*(STRING_LENGTH_SIZE + FILE_LENGTH_SIZE)

    if remaining_bytes < min_directory_bytes + min_file_bytes:
        raise ValueError("invalid record counts")
    
    empty_list, buffer = deserialize_directories(data, buffer, directory_count)
    file_dictionary, buffer = deserialize_files(data, buffer, file_count)
    if buffer != len(data):
        raise ValueError("archive length mismatch")

    dictionary_set = set(file_dictionary)
    empty_set = set(empty_list)
    if empty_set & dictionary_set:
        raise ValueError("conflicting file and directory paths")


    full_list = empty_list + list(file_dictionary)
    for path in full_list:
        validate_path(path)

    validate_path_collisions(empty_list, file_dictionary)
    validate_parent_paths(empty_list, file_dictionary)

    return empty_list, file_dictionary

def read_bytes(data, buffer, size):
    if buffer < 0:
        raise ValueError("negative buffer")
    elif size < 0:
        raise ValueError("negative size")
    elif buffer + size > len(data):
        raise ValueError("requested bytes extend beyond the end of data")

    requested_bytes = data[buffer: buffer + size]
    buffer += size
    return requested_bytes, buffer

def validate_parent_paths(directories, files):
    key_set = set()
    for key in files:
        key = normalize_path(key)
        key_set.add(key)

    all_paths = directories + list(files)

    for path in all_paths:
        path = PurePosixPath(path)
        for parent in path.parents:
            parent = str(parent)
            parent = normalize_path(parent)
            if parent in key_set:
                raise ValueError("parent path is a file")

def validate_path(path):
    if path == "":
        raise ValueError("empty path")
    pure_path = PurePosixPath(path)

    if (pure_path.is_absolute()):
        raise ValueError("absolute path")

    components = path.split("/")
    for component in components:
        if component in ("", ".", ".."):
            raise ValueError("invalid path component")

    if "\x00" in path:
        raise ValueError("null byte in path")

def validate_path_collisions(directories, files):
    seen = set()
    full_list = directories + list(files)
    for path in full_list:
        path = normalize_path(path)
        if path in seen:
            raise ValueError("normalized path collision")
        else:
            seen.add(path)

def normalize_path(path):
    path = unicodedata.normalize("NFC", path)
    path = path.casefold()
    path = unicodedata.normalize("NFC", path)
    return path

if __name__ == "__main__":
    directories = ["Documents", "Images", "Empty"]

    files = {
        "notes.txt": b"Hello",
        "Documents/homework.txt": b"Homework",
        "Images/image.png": b"\xff\x00\xab",
        "empty.txt": b"",
        "안녕.txt": b"Unicode test"
    }

    data = serialize_archive(directories, files)
    recovered_dirs, recovered_files = deserialize_archive(data)

    assert recovered_dirs == directories
    assert recovered_files == files

    print("Round-trip test passed")

    data = serialize_archive([], {})
    recovered_dirs, recovered_files = deserialize_archive(data)

    assert recovered_dirs == []
    assert recovered_files == {}
    assert len(data) == HEADER_SIZE

    print("Empty archive test passed")

    data = serialize_archive([], {"notes.txt": b"Hello"})

    try:
        deserialize_archive(data[:-2])
    except ValueError:
        print("Truncated archive test passed")
    else:
        raise AssertionError("Truncated archive was accepted")

    invalid_headers = {
    "Incomplete header": b"AVLT",
    "Invalid magic": b"FAIL" + serialize_header(0, 0)[4:],
    "Invalid version": MAGIC + b"\xff" + serialize_header(0, 0)[5:],
    "Invalid record counts": serialize_header(1000, 2000)
    }

    for name, data in invalid_headers.items():
        try:
            deserialize_archive(data)
        except ValueError:
            print(f"{name} test passed")
        else:
            raise AssertionError(f"{name} was accepted")

    invalid_paths = {
        "Duplicate directories": serialize_archive(
            ["Documents", "Documents"], {}
        ),

        "File-directory conflict": serialize_archive(
            ["Documents"], {"Documents": b"Hello"}
        ),

        "Parent path conflict": serialize_archive(
            ["Documents/School"], {"Documents": b"Hello"}
        ),

        "Case-insensitive collision": serialize_archive(
            [], {"Notes.txt": b"A", "notes.txt": b"B"}
        ),

        "Unicode collision": serialize_archive(
            [], {"\u00e9.txt": b"A", "e\u0301.txt": b"B"}
        ),

        "Normalized parent conflict": serialize_archive(
            ["documents/School"], {"Documents": b"Hello"}
        )
    }

    for name, data in invalid_paths.items():
        try:
            deserialize_archive(data)
        except ValueError as error:
            print(f"{name} test passed: {error}")
        else:
            raise AssertionError(f"{name} was accepted")

    data = (
        serialize_header(0, 2)
        + serialize_string("notes.txt")
        + serialize_bytes(b"Hello")
        + serialize_string("notes.txt")
        + serialize_bytes(b"World")
    )

    try:
        deserialize_archive(data)
    except ValueError as error:
        print(f"Duplicate file test passed: {error}")
    else:
        raise AssertionError("Duplicate file was accepted")

    unsafe_paths = [
        "",
        "../notes.txt",
        "/notes.txt",
        "Documents/../notes.txt",
        ".",
        "Documents/./notes.txt",
        "Documents//notes.txt",
        "Documents/",
        "notes\x00.txt"
    ]

    for path in unsafe_paths:
        data = serialize_archive([], {path: b"Hello"})

        try:
            deserialize_archive(data)
        except ValueError as error:
            print(f"Unsafe path {path!r} test passed: {error}")
        else:
            raise AssertionError(f"Unsafe path {path!r} was accepted")

    data = serialize_archive([], {"notes.txt": b"Hello"})
    data += b"unexpected data"

    try:
        deserialize_archive(data)
    except ValueError as error:
        print(f"Trailing data test passed: {error}")
    else:
        raise AssertionError("Trailing data was accepted")

    data = (
        serialize_header(1, 0)
        + serialize_int(1, STRING_LENGTH_SIZE)
        + b"\xff"
    )

    try:
        deserialize_archive(data)
    except UnicodeDecodeError:
        print("Invalid UTF-8 test passed")
    else:
        raise AssertionError("Invalid UTF-8 was accepted")

    try:
        deserialize_bytes(b"\x00\x00", 0)
    except ValueError:
        print("Truncated length prefix test passed")
    else:
        raise AssertionError("Truncated length prefix was accepted")