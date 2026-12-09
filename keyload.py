import os
KEY_PATH = os.path.join(os.path.dirname(os.path.realpath(__file__)), "vault.key")

def load_key():
    with open(KEY_PATH, "rb") as file:
        data = file.read()

    if len(data) == 32:
        return data
    else:
        raise ValueError("incorrect key length")
