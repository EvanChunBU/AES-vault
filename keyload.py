def load_key():
    with open("vault.key", "rb") as file:
        data = file.read()

    if len(data) == 32:
        return data
    else:
        raise ValueError("incorrect key length")
