import sys
import os
from encrypt import encrypt_directory
from decrypt import decrypt_directory
from state import classify_vault_state
from verify import verify_archive
from recovery import report_interrupted_operations
from textwrap import dedent
from cryptography.exceptions import InvalidTag

def validate_archive_location(directory, archive_parent):
    if not os.path.isdir(directory):
        return

    current_path = archive_parent
    while True:
        if os.path.samefile(current_path, directory):
            raise ValueError("Encrypted archive cannot be located inside the plaintext directory or any of its subdirectories")

        next_parent = os.path.dirname(current_path)
        if next_parent == current_path:
            break

        current_path = next_parent

def validate_vault_paths(directory, encrypted_file):
    if os.path.islink(directory) or os.path.islink(encrypted_file):
        raise ValueError("directory and file cannot be a symbolic link")

    real_absolute_directory = os.path.realpath(os.path.abspath(directory))
    real_absolute_file = os.path.realpath(os.path.abspath(encrypted_file))

    if os.path.commonpath([real_absolute_directory, real_absolute_file]) == real_absolute_directory:
        raise ValueError("Archive cannot be located inside the plaintext directory")

    elif os.path.lexists(directory) and not os.path.isdir(directory):
        raise ValueError("Plaintext path must be a directory")

    elif os.path.lexists(encrypted_file) and not os.path.isfile(encrypted_file):
        raise ValueError("Encrypted archive path must be a regular file")

    parent_rad = os.path.dirname(real_absolute_directory)
    parent_raf = os.path.dirname(real_absolute_file)

    if not os.path.isdir(parent_rad):
        raise ValueError("Plaintext parent directory does not exist or is not a directory")
    elif not os.path.isdir(parent_raf):
        raise ValueError("Archive parent directory does not exist or is not a directory")

    validate_archive_location(real_absolute_directory, parent_raf)
    return True


def main():

    if len(sys.argv) == 2:
        if sys.argv[1] in ("-h", "--help"):
            print_usage()
            return

    if len(sys.argv) == 4:
        command = sys.argv[1]
        directory = sys.argv[2]
        encrypted_file = sys.argv[3]
    else:
        print("Invalid Number of Arguments", file=sys.stderr)
        print_usage()
        sys.exit(2)

    command = command.lower()

    if command not in ("lock", "unlock", "status"):
        print("Unknown Command", file=sys.stderr)
        print_usage()
        sys.exit(2)

    try:

        validate_vault_paths(directory, encrypted_file)
        state = classify_vault_state(directory, encrypted_file)
        report_interrupted_operations(directory, encrypted_file)

        if command == "lock":
            if state == "unlocked":
                print("locking vault")
                encrypt_directory(directory, encrypted_file)
                if verify_archive(directory, encrypted_file):
                    print("Archive verification successful")
                else:
                    raise ValueError("Archive verification failed")
            else:
                raise ValueError("cannot lock vault in current state")
        elif command == "unlock":
            if state == "locked":
                print("unlocking vault")
                decrypt_directory(encrypted_file, directory)
            else:
                raise ValueError("cannot unlock vault in current state")
        elif command == "status":
            print(state)

    except InvalidTag:
        print("Error: Archive authentication failed. Incorrect key or corrupted archive", file = sys.stderr)
        sys.exit(1)

    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)

def print_usage():
    print(dedent("""\
        AES-256 Vault
        Usage:
        python3 vault.py <command> <directory> <encrypted_file>

        Commands:
        lock     Encrypt a directory and preserve the original
        unlock   Recover a directory from an encrypted archive
        status   Display the current vault state

        Options:
        -h, --help   Display this help message
        """))

if __name__ == "__main__":
    main()
