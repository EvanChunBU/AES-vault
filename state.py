import os

def get_vault_state(directory, encrypted_file):
    directory_exists = os.path.isdir(directory)
    encrypted_exists = os.path.isfile(encrypted_file)
    return(directory_exists, encrypted_exists)

def classify_vault_state(directory, encrypted_file):
    directory_exists, encrypted_exists = get_vault_state(directory, encrypted_file)
    if (directory_exists and not encrypted_exists):
        return("unlocked")
    elif (not directory_exists and encrypted_exists):
        return("locked")
    elif (directory_exists and encrypted_exists):
        return("both")
    else:
        return("missing")
