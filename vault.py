import sys
import os
from encrypt import encrypt_directory
from decrypt import decrypt_directory
from state import classify_vault_state
from verify import verify_archive
from recovery import report_interrupted_operations
from textwrap import dedent
from cryptography.exceptions import InvalidTag
from keyload import KEY_PATH

def validate_protected_location(directory, protected_directory):
    if not os.path.isdir(directory):
        return

    current_path = protected_directory
    while True:
        if os.path.samefile(current_path, directory):
            raise ValueError("Cannot encrypt a directory containing protected vault resources")

        next_parent = os.path.dirname(current_path)
        if next_parent == current_path:
            break

        current_path = next_parent

def get_archive_path(directory):
    abspath = os.path.abspath(directory)
    if abspath == "/" or abspath == "//":
        raise ValueError("Invalid Directory")
    abspath += (".enc")
    return abspath

def get_directory_path(archive):
    abspath = os.path.abspath(archive)
    if not abspath.endswith(".enc"):
        raise ValueError("Invalid Archive")
    abspath = abspath[:-4]
    base = os.path.basename(abspath)
    if base == "" or base == "." or base == "..":
        raise ValueError("empty destination name or root directory destination")
    return abspath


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
    real_absolute_path = os.path.realpath(os.path.abspath(__file__))
    application_directory = os.path.dirname(real_absolute_path)
    real_key_path = os.path.realpath(os.path.abspath(KEY_PATH))
    key_directory = os.path.dirname(real_key_path)

    if real_absolute_directory == "/":
        raise ValueError("Root directory is not a valid vault path")

    elif os.path.commonpath([real_absolute_directory, application_directory]) == real_absolute_directory:
        raise ValueError("Cannot lock/unlock application")
    
    elif os.path.commonpath([real_absolute_directory, real_absolute_file]) == real_absolute_directory:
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
    validate_protected_location(real_absolute_directory, application_directory)
    validate_protected_location(real_absolute_directory, key_directory)

    if os.path.exists(real_absolute_file) and os.path.exists(real_key_path):
        if (os.path.samefile(real_absolute_file, real_key_path)):
            raise ValueError("The encryption key cannot be used as an encrypted archive")

    return True


def main():

    if len(sys.argv) == 2:
        if sys.argv[1] in ("-h", "--help"):
            print_usage()
            return

    if len(sys.argv) in (3,4):
        command = sys.argv[1]
        command = command.lower()
    else:
        print("Invalid command length", file = sys.stderr)
        print_usage()
        sys.exit(2)
    
    if command not in ("lock", "unlock", "status"):
        print("Unknown Command", file=sys.stderr)
        print_usage()
        sys.exit(2)

    try:

        if command == "lock" or command == "status":
            if len(sys.argv) == 4:
                directory = sys.argv[2]
                encrypted_file = sys.argv[3]

            elif len(sys.argv) == 3:
                directory = sys.argv[2]
                encrypted_file = get_archive_path(directory)

        elif command == "unlock":
            if len(sys.argv) == 4:
                encrypted_file = sys.argv[2]
                directory = sys.argv[3]

            elif len(sys.argv) == 3:
                encrypted_file = sys.argv[2]
                directory = get_directory_path(sys.argv[2])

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

        USAGE
            python3 vault.py lock <directory> [encrypted_file]
            python3 vault.py unlock <encrypted_file> [directory]
            python3 vault.py status <directory> [encrypted_file]

        COMMANDS
            lock      Encrypt a directory into an AES-256 archive.
            unlock    Recover a directory from an encrypted archive.
            status    Display the current vault state.

        DESTINATIONS
            Automatic:
                If no destination is specified, the output is created
                alongside the source using its corresponding name.

            Custom:
                Specify a second path to choose the output location.

        EXAMPLES
            Lock in the same location:
                python3 vault.py lock ~/Desktop/Documents

            Lock to a custom location:
                python3 vault.py lock ~/Desktop/Documents ~/Downloads/Backup.enc

            Unlock in the same location:
                python3 vault.py unlock ~/Desktop/Documents.enc

            Unlock to a custom location:
                python3 vault.py unlock ~/Desktop/Documents.enc ~/Downloads/Documents

            Check vault status:
                python3 vault.py status ~/Desktop/Documents

        VAULT STATES
            unlocked    Only the plaintext directory exists.
            locked      Only the encrypted archive exists.
            both        Both the directory and archive exist.
            missing     Neither the directory nor archive exists.

        OPTIONS
            -h, --help  Display this help message.

        NOTES
            Existing destinations will not be overwritten.
            Original files are preserved after encryption and decryption.
            The original encryption key is required for recovery.
        """))

if __name__ == "__main__":
    main()
