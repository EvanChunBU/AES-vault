import os

def find_recovery_directories(parent_directory):
    empty_list = []
    for entry in os.listdir(parent_directory):
        if entry.startswith("recovery-"):
            full_path = os.path.join(parent_directory, entry)
            if not os.path.isdir(full_path) or os.path.islink(full_path):
                continue
            empty_list.append(full_path)
    return empty_list

def find_temporary_archives(encrypted_file):
    absolute_path = os.path.abspath(encrypted_file)
    parent_directory = os.path.dirname(absolute_path)
    filename = os.path.basename(encrypted_file)

    empty_list = []
    for entry in os.listdir(parent_directory):
        if entry.startswith(filename + ".") and entry.endswith(".tmp"):
            random_identifier = entry[len(filename) + 1:-4]
            if len(random_identifier) != 16 or not all(character in "0123456789abcdef" for character  in random_identifier):
                continue
            full_path = os.path.join(parent_directory, entry)
            if not os.path.isfile(full_path) or os.path.islink(full_path):
                continue
            empty_list.append(full_path)

    return empty_list

def report_interrupted_operations(output_directory, encrypted_file):
    absolute_path = os.path.abspath(output_directory)
    parent_directory = os.path.dirname(absolute_path)
    recovered = find_recovery_directories(parent_directory)
    temporary = find_temporary_archives(encrypted_file)

    if not ((recovered) or (temporary)):
        return

    print("Warning: Potential interrupted operations detected")
    if temporary:
        print("Temporary encrypted archives:\n")
        for entry in temporary:
            print(f" {entry}")

    if recovered:
        print("Temporary plaintext recovery directories:\n")
        for entry in recovered:
            print(f" {entry}")

    print("No files have been modified or removed")
