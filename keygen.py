import secrets
import os
from keyload import KEY_PATH

def generate_key():
    key = secrets.token_bytes(32)
    fd = os.open(KEY_PATH, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as file:
        file.write(key)
    return key

if __name__ == "__main__":
    generate_key()

