import sys
from encrypt import encrypt_directory
from decrypt import decrypt_directory
from state import classify_vault_state
from verify import verify_archive

state = classify_vault_state("SecureVault", "vault-folder.enc")

if len(sys.argv) == 2:
    command = sys.argv[1]
else:
    raise ValueError("Invalid Number of Arguments")

if command.lower() == "lock":
    if state == "unlocked":
        print("locking vault")
        encrypt_directory("SecureVault", "vault-folder.enc")
        if verify_archive("SecureVault", "vault-folder.enc"):
            print("Archive verification successful")
        else:
            raise ValueError("Archive verification failed")
    else:
        raise ValueError("cannot lock vault in current state")
elif command.lower() == "unlock":
    if state == "locked":
        print("unlocking vault")
        decrypt_directory("vault-folder.enc", "SecureVault")
    else:
        raise ValueError("cannot unlock vault in current state")
elif command.lower() == "status":
    print(state)
else:
    raise ValueError("Unknown Command")

