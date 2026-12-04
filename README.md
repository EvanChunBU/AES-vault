# AES Vault

A Python-based encrypted directory vault featuring AES-256-GCM authenticated encryption, a custom versioned binary archive protocol, integrity verification, and defensive filesystem validation.

## Overview

AES Vault is a local encryption project designed to archive, encrypt, verify, and reconstruct directory trees. Instead of relying on Python's `pickle` serialization, it implements a custom binary format for storing file paths, directory structures, and raw file contents.

The project explores applied cryptography, binary data representation, filesystem operations, and defensive software engineering.

**Status:** Under active development. Core encryption, decryption, and archive recovery have passed initial end-to-end tests. This project has not undergone an independent security audit and is not intended for production use.

## Features

- AES-256-GCM authenticated encryption using the Python `cryptography` library.
- Cryptographically secure 256-bit key generation and random 96-bit nonces.
- Custom binary serialization and deserialization without `pickle`.
- Preservation of nested directories, empty directories, empty files, and binary file contents.
- Archive integrity verification against original file contents and directory paths.
- Rejection of malformed headers, truncated records, and unexpected trailing data.
- Path traversal prevention and detection of duplicate or conflicting paths.
- Unicode normalization and case-insensitive path collision detection.
- Rejection of symbolic links and unsupported filesystem objects.
- Filesystem traversal error propagation to reduce the risk of incomplete archives.
- Command-line interface for vault operations and state inspection.

## Architecture

```mermaid
flowchart TD
    A[Source directory] --> B[Filesystem validation]
    B --> C[Custom binary serialization]
    C --> D[AES-256-GCM encryption]
    D --> E[Encrypted archive]
    E --> F[Authenticated decryption]
    F --> G[Binary parsing and path validation]
    G --> H[Directory recovery]
```

## Custom Binary Archive Format

The archive uses a versioned, length-prefixed binary protocol with big-endian integer encoding.

### Header

| Field | Size | Description |
| --- | ---: | --- |
| Magic bytes | 4 bytes | `AVLT` archive identifier |
| Version | 1 byte | Binary format version (currently 1) |
| Directory count | 4 bytes | Number of directory records |
| File count | 4 bytes | Number of file records |

### Directory records

| Field | Size |
| --- | --- |
| Path length | 4 bytes |
| UTF-8 relative path | Variable |

### File records

| Field | Size |
| --- | --- |
| Path length | 4 bytes |
| UTF-8 relative path | Variable |
| File content length | 8 bytes |
| Raw file contents | Variable |

The serialized archive is encrypted using AES-GCM. The encrypted file contains the 12-byte nonce followed by the ciphertext and its authentication tag.

## Project Structure

```text
aes-vault/
├── archive.py          # Directory traversal and serialization
├── binary_format.py    # Binary protocol, parsing, validation, and tests
├── encrypt.py          # AES-GCM encryption
├── decrypt.py          # Authenticated decryption and directory recovery
├── keygen.py           # Cryptographically secure key generation
├── keyload.py          # Key loading and length validation
├── verify.py           # Archive integrity verification
├── state.py            # Vault state classification
├── vault.py            # Command-line interface
├── requirements.txt    # Python dependencies (when included)
└── .gitignore          # Excludes keys, private data, and generated files
```

## Getting Started

### Installation

Use Python 3 on macOS or a compatible POSIX environment. The project has been developed and tested on macOS.

```bash
git clone https://github.com/EvanChunBU/aes-vault.git
cd aes-vault
python3 -m venv .venv
source .venv/bin/activate
python -m pip install cryptography
```

If `requirements.txt` is present, dependencies can alternatively be installed with `python -m pip install -r requirements.txt`.

### Generate a key

```bash
python keygen.py
```

This generates a local `vault.key` file. Keep this key private and securely backed up. Losing the key can make encrypted archives unrecoverable. Do not overwrite an existing key used by your archives.

### Encrypt a disposable demonstration directory

```bash
mkdir -p DemoVault/Documents
printf 'Example data\n' > DemoVault/Documents/example.txt
python -c 'from encrypt import encrypt_directory; encrypt_directory("DemoVault", "demo.enc")'
```

Use a fresh output filename. Keep the original directory intact.

### Verify the encrypted archive

```bash
python -c 'from verify import verify_archive; print(verify_archive("DemoVault", "demo.enc"))'
```

Expected result: `True` if the directory and archive match.

### Recover the directory

Choose a new output directory that does not already exist.

```bash
python -c 'from decrypt import decrypt_directory; decrypt_directory("demo.enc", "DemoRecovered")'
diff -r DemoVault DemoRecovered
```

A successful `diff` with no output indicates matching file contents and directory structure. Do not delete the original files based solely on this test.

## Testing

The binary archive tests can be run with:

```bash
python binary_format.py
```

Implemented tests cover:

- Valid and empty archive round trips.
- Truncated archives, malformed headers, and invalid record counts.
- Duplicate file and directory records.
- File-directory and parent-path conflicts.
- Unicode and case-insensitive path collisions.
- Unsafe paths, invalid UTF-8, and trailing data.

Manual end-to-end tests have also covered encryption and recovery, modified file detection, ciphertext tampering, missing source directories, traversal error propagation, symbolic links, and named pipes.

## Security Considerations and Limitations

- Encryption uses an established cryptographic library rather than a custom cipher.
- Authentication failures prevent tampered ciphertext from being accepted.
- Keys, encrypted archives, and private plaintext files are excluded from version control.
- Archive verification compares file contents and directory paths; it does not verify all filesystem metadata.
- The format does not preserve permissions, ownership, timestamps, extended attributes, or hard-link relationships.
- Archives are currently processed in memory, limiting suitability for large directory trees.
- Concurrent filesystem changes, atomic archive creation, and crash-safe recovery require further work.
- Automatic plaintext deletion is not enabled. Always retain independent backups and use disposable files for testing.
- Earlier pickle-based archives are not compatible with the current binary archive parser.

## Roadmap

- [x] AES-256-GCM encryption and authenticated decryption
- [x] Custom binary archive format
- [x] Defensive parsing and path validation
- [x] Archive integrity verification
- [x] Initial end-to-end testing
- [x] Symbolic link and special-file rejection
- [ ] File modification detection during reads
- [ ] Stronger filesystem validation and concurrency safeguards
- [ ] Atomic archive creation and safe recovery
- [ ] Crash recovery and interruption testing
- [ ] Additional automated integration tests
- [ ] Complete vault lifecycle management

## Technical Skills

Python · Applied Cryptography · Binary Serialization · Filesystem Programming · Defensive Programming · Data Integrity · Software Testing · CLI Development · Git

## Author

Evan Chun — Computer Science student at Boston University.

[GitHub](https://github.com/EvanChunBU) | [LinkedIn](https://www.linkedin.com/in/evan-chun-a688a23aa/)
