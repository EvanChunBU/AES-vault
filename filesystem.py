import os
import ctypes
import sys

def sync_directory(directory):
    directory_fd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(directory_fd)
    finally:
        os.close(directory_fd)

def rename_noreplace(source, destination):
    if sys.platform != "darwin":
        raise NotImplementedError("Exclusive directory rename is currently only supported on macOS")
    libc = ctypes.CDLL(None, use_errno=True)
    rename_function = libc.renamex_np
    rename_function.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
    rename_function.restype = ctypes.c_int
    RENAME_EXCL = 0x00000004

    source_bytes = os.fsencode(source)
    destination_bytes = os.fsencode(destination)

    if b"\x00" in source_bytes or b"\x00" in destination_bytes:
        raise ValueError("Source or destination path contains a null byte")

    result = rename_function(source_bytes, destination_bytes, RENAME_EXCL)
    if result != 0:
        error_code = ctypes.get_errno()
        raise OSError(error_code, os.strerror(error_code))
