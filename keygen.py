import secrets

def generate_key():
    key = secrets.token_bytes(32)
    with open("vault.key", "xb") as file:
        file.write(key)
    return key

generate_key()
