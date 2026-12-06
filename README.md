# AES Vault

A Python-based encrypted directory archive utility featuring AES-256-GCM authenticated encryption, a custom versioned binary archive protocol, atomic filesystem operations, integrity verification, and defensive recovery mechanisms.

## Overview

AES Vault is a local encryption utility designed to archive, encrypt, verify, and reconstruct directory trees.

Rather than relying on existing archive formats or Python's `pickle` serialization, AES Vault implements a custom binary protocol for representing directory structures, relative file paths, and raw file contents.

The project explores applied cryptography, binary data representation, operating system interoperability, filesystem consistency, and defensive software engineering.

**Project status:** Functional command-line application. Core functionality, end-to-end integration, regression testing, and simulated failure testing have been completed on macOS.

This project is educational and has not undergone an independent security audit.

## Features

### Cryptography

- AES-256-GCM authenticated encryption using the Python `cryptography` library.
- Cryptographically secure 256-bit key generation.
- Random 96-bit nonces.
- Authentication and rejection of modified ciphertext.
- Incorrect-key detection through authentication failure.
- Separate local encryption key storage.

### Binary Archive Protocol

- Custom versioned, length-prefixed binary serialization.
- Big-endian integer encoding.
- Preservation of nested directories, empty directories, empty files, and binary data.
- Support for Unicode filenames and filenames containing spaces.
- Detection of malformed headers, truncated records, and unexpected trailing data.
- Duplicate record and conflicting path detection.
- Unicode normalization and case-insensitive path collision checks.

### Filesystem Safety

- Symbolic link and unsupported filesystem object rejection.
- File modification detection using filesystem metadata.
- Directory consistency checks through before-and-after metadata snapshots.
- File identity verification using device and inode information.
- Path traversal prevention.
- Detection of conflicting source and archive locations.
- Filesystem identity comparisons to detect case-insensitive directory aliases.
- Filesystem traversal error propagation.

### Atomic Encryption and Recovery

- Temporary encrypted archive creation.
- Archive verification before publication.
- Exclusive archive publication using filesystem hard links.
- File and directory synchronization using `fsync()`.
- Temporary plaintext recovery directories.
- Recovered content verification before publication.
- Atomic, non-overwriting directory publication using macOS `renamex_np()`.
- Native C interoperability through Python's `ctypes` module.
- Exception-aware cleanup of incomplete operations.
- Preservation of published data following synchronization failures.
- Detection and reporting of potential interrupted-operation artifacts.

### Command-Line Interface

- User-defined directory and archive paths.
- Case-insensitive commands.
- Vault state classification.
- Help and usage messages.
- User-friendly error reporting.
- Standard error stream diagnostics.
- Process exit codes for automation and scripting.

## Architecture

The encryption pipeline:

    Source directory
          |
    Filesystem validation
          |
    Directory metadata snapshot
          |
    Custom binary serialization
          |
    Consistency verification
          |
    AES-256-GCM encryption
          |
    Temporary encrypted archive
          |
    Synchronization and verification
          |
    Exclusive archive publication
          |
    Final encrypted archive

The recovery pipeline:

    Encrypted archive
          |
    AES-GCM authentication and decryption
          |
    Binary parsing and path validation
          |
    Temporary recovery directory
          |
    File reconstruction
          |
    File and directory synchronization
          |
    Recovered content verification
          |
    Atomic exclusive directory rename
          |
    Final recovered directory

## Project Structure

    aes-vault/
    ├── archive.py
    ├── binary_format.py
    ├── decrypt.py
    ├── encrypt.py
    ├── filesystem.py
    ├── keygen.py
    ├── keyload.py
    ├── recovery.py
    ├── state.py
    ├── vault.py
    ├── verify.py
    ├── requirements.txt
    ├── README.md
    └── .gitignore

| Module | Responsibility |
|---|---|
| `archive.py` | Directory traversal, serialization, metadata snapshots, and modification detection |
| `binary_format.py` | Binary protocol encoding, decoding, validation, and parser tests |
| `encrypt.py` | AES-GCM encryption and atomic archive publication |
| `decrypt.py` | Authenticated decryption, reconstruction, verification, and safe recovery |
| `filesystem.py` | Filesystem synchronization and native macOS exclusive renaming |
| `keygen.py` | Cryptographically secure key generation |
| `keyload.py` | Encryption key loading and length validation |
| `recovery.py` | Detection and reporting of potential interrupted operations |
| `state.py` | Vault state classification |
| `vault.py` | Command-line interface and argument validation |
| `verify.py` | Archive and source directory integrity comparison |

## Custom Binary Archive Format

AES Vault uses a versioned, length-prefixed binary protocol with big-endian integer encoding.

### Archive header

| Field | Size | Description |
|---|---:|---|
| Magic bytes | 4 bytes | `AVLT` identifier |
| Version | 1 byte | Binary protocol version |
| Directory count | 4 bytes | Number of directory records |
| File count | 4 bytes | Number of file records |

Total header size: 13 bytes.

The current binary protocol version is 1.

### Directory record

| Field | Size |
|---|---:|
| Path length | 4 bytes |
| UTF-8 relative directory path | Variable |

### File record

| Field | Size |
|---|---:|
| Path length | 4 bytes |
| UTF-8 relative file path | Variable |
| File content length | 8 bytes |
| Raw file contents | Variable |

### Encrypted archive layout

    +----------------+----------------------+----------------+
    | Nonce          | Encrypted payload    | GCM tag        |
    | 12 bytes       | Variable length      | 16 bytes       |
    +----------------+----------------------+----------------+

The serialized binary archive is encrypted using AES-256-GCM. The authentication tag is generated and verified by the cryptographic library.

The encryption key is stored separately and is not embedded in the archive.

## Installation

### Requirements

- macOS
- Python 3 (developed and tested using Python 3.14)
- Python `cryptography` library
- A filesystem supporting the required hard-link and exclusive-rename operations

Atomic directory recovery currently depends on a native macOS filesystem API.

### Setup

    git clone https://github.com/EvanChunBU/aes-vault.git
    cd aes-vault

    python3 -m venv .venv
    source .venv/bin/activate

    python -m pip install -r requirements.txt

### Generate an encryption key

    python3 keygen.py
    chmod 600 vault.key

This generates a local 32-byte encryption key stored in `vault.key`.

Keep the key private and securely backed up. Losing the key can make encrypted archives permanently unrecoverable.

Do not replace an existing key used by previously encrypted archives.

## Command-Line Usage

    python3 vault.py <command> <directory> <encrypted_file>

| Command | Description |
|---|---|
| `lock` | Encrypt a directory while preserving the original |
| `unlock` | Recover a directory from an encrypted archive |
| `status` | Display the current vault state |
| `-h`, `--help` | Display usage information |

### Display help

    python3 vault.py --help

### Encrypt a directory

Create a disposable demonstration directory outside the project repository:

    mkdir -p ../DemoVault/Documents
    printf 'Example data\n' > ../DemoVault/Documents/example.txt

Inspect its initial state:

    python3 vault.py status ../DemoVault ../demo.enc

Encrypt the directory:

    python3 vault.py lock ../DemoVault ../demo.enc

Expected output:

    locking vault
    Archive verification successful

The original directory remains intact.

### Recover an encrypted directory

Choose a destination that does not already exist.

    python3 vault.py unlock ../DemoRecovered ../demo.enc

Compare the original and recovered directories:

    diff -r ../DemoVault ../DemoRecovered

No output from `diff` indicates matching file contents and directory structure.

### Inspect vault state

    python3 vault.py status ../DemoVault ../demo.enc

## Vault States

| State | Plaintext directory | Encrypted archive |
|---|---|---|
| `unlocked` | Exists | Missing |
| `locked` | Missing | Exists |
| `both` | Exists | Exists |
| `missing` | Missing | Missing |

Vault states describe filesystem existence, not cryptographic validity.

Because AES Vault intentionally preserves original plaintext and encrypted archives, successful encryption and recovery normally result in the `both` state.

The `lock` command creates an encrypted copy. It does not make the original plaintext inaccessible.

## Process Exit Codes

| Code | Meaning |
|---:|---|
| 0 | Successful execution |
| 1 | Operational failure |
| 2 | Invalid command-line usage |

These exit codes allow the application to be integrated into shell scripts and automated workflows.

## Atomic Filesystem Operations

### Encryption

Encrypted data is initially written to a uniquely named temporary file.

The temporary archive is synchronized and verified against the source directory before being published using an exclusive filesystem hard-link operation.

Existing encrypted archives are not overwritten.

### Recovery

Authenticated archive contents are reconstructed inside a temporary recovery directory.

The recovered files and directory structure are synchronized and verified before publication.

On macOS, the application calls the native `renamex_np()` function through Python's `ctypes` foreign function interface, using the `RENAME_EXCL` flag to prevent overwriting existing destinations.

This addresses destination conflicts that can occur between initial validation and final publication.

### Failure Handling

If an operation fails before publication, the application attempts to remove the incomplete temporary artifact.

If synchronization fails after publication, the published data is preserved and the failure is reported.

Cleanup failures are reported without replacing the original operational exception.

These mechanisms reduce the risk of partial publication and accidental overwriting, but do not guarantee durability under every possible hardware, filesystem, or operating system failure.

## Interrupted Operation Detection

Unexpected process termination or filesystem errors can leave temporary artifacts behind.

AES Vault detects potential leftovers such as:

    recovery-xxxxxxxx/
    vault.enc.a1b2c3d4e5f67890.tmp

Detected artifacts are reported before vault operations.

The application does not automatically delete, restore, or publish these artifacts. A matching filename does not establish that an artifact is valid or belongs to a previously interrupted operation.

Temporary recovery directories may contain unencrypted data and should be treated as sensitive.

## Testing

### Binary protocol tests

    python3 binary_format.py

Parser testing covers:

- Valid and empty archive round trips.
- Invalid magic bytes and unsupported format versions.
- Truncated records and malformed headers.
- Invalid record counts.
- Duplicate file and directory records.
- File-directory conflicts.
- Parent-path conflicts.
- Unicode and case-insensitive path collisions.
- Unsafe relative paths.
- Invalid UTF-8.
- Unexpected trailing data.

### Filesystem validation tests

- Missing source directories.
- Symbolic links and broken symbolic links.
- Unsupported filesystem objects, including named pipes.
- File modifications during reading.
- File replacement detection.
- Directory changes during serialization.
- Conflicting source and archive paths.
- Case-insensitive filesystem aliases.
- Existing destination rejection.

### Fault injection testing

Python's `unittest.mock` was used to simulate failures during encryption and recovery.

Tested scenarios include:

- Archive verification failure.
- Recovered directory verification failure.
- File synchronization failure.
- Exclusive rename failure.
- Destination creation immediately before publication.
- Post-publication synchronization failure.
- Temporary artifact cleanup failure.
- Incorrect encryption keys.
- Modified authentication tags.

### End-to-end integration testing

Complete CLI-based encryption and recovery tests have successfully covered:

- Nested directory reconstruction.
- Empty directory preservation.
- Text and binary file recovery.
- Unicode filenames.
- Filenames containing spaces.
- Archive authentication failure.
- Overwrite prevention.
- CLI argument validation.
- Process exit codes.
- Interrupted operation reporting.

Recovered data was compared using recursive directory comparisons and SHA-256 file hashes.

All planned final regression tests passed during development on macOS.

## Security Considerations and Limitations

- Encryption uses an established cryptographic library rather than a custom cipher.
- AES-GCM provides confidentiality and authentication when keys and nonces are handled correctly.
- Encryption keys must be protected and independently backed up.
- The application does not provide automatic plaintext deletion or secure erasure.
- Archive verification compares directory structure and file contents, not every aspect of filesystem metadata.
- Permissions, ownership, timestamps, extended attributes, ACLs, and hard-link relationships are not preserved.
- Archives are processed in memory, limiting suitability for very large directory trees.
- Metadata consistency checks are not equivalent to a true filesystem snapshot.
- Concurrent or malicious filesystem changes are not comprehensively prevented.
- Filesystem synchronization does not guarantee persistence across every possible power-loss scenario.
- Interrupted operations can leave temporary plaintext on disk.
- Atomic directory recovery currently requires macOS.
- Earlier pickle-based archives are incompatible with the current binary archive parser.
- `.gitignore` excludes known development artifacts but cannot protect arbitrary user-created paths or files already tracked by Git.
- The project has not undergone an independent security audit and should not be relied upon as the sole protection or backup for critical data.

## Development Roadmap

- [x] AES-256-GCM encryption and authenticated decryption
- [x] Custom versioned binary archive protocol
- [x] Defensive parsing and path validation
- [x] Archive integrity verification
- [x] Symbolic link and special-file rejection
- [x] File modification detection
- [x] Directory consistency checks
- [x] Atomic encrypted archive publication
- [x] Atomic directory recovery
- [x] Native operating system interoperability
- [x] Destination race condition testing
- [x] Exception-aware cleanup
- [x] Interrupted operation detection and reporting
- [x] Dynamic command-line interface
- [x] End-to-end integration and regression testing

### Potential Future Improvements

- Streaming encryption for large directory trees.
- Linux and Windows compatibility.
- Expanded automated test suite.
- Stronger filesystem isolation and concurrency safeguards.
- Improved key management.
- Explicit interrupted-operation recovery commands.
- Optional, carefully designed vault lifecycle management.
- Graphical user interface.

## Technical Skills Demonstrated

Python · Applied Cryptography · AES-GCM · Binary Protocol Design · Serialization · Filesystem Programming · POSIX Operations · C Interoperability · Foreign Function Interfaces · Atomic Operations · Race Condition Mitigation · Exception Handling · Fault Injection · Data Integrity · CLI Development · Software Testing · Git

## Author

Evan Chun

Computer Science and Mathematics student at Boston University.

[GitHub](https://github.com/EvanChunBU) | [LinkedIn](https://www.linkedin.com/in/evan-chun-a688a23aa/)