# Encrypted live workspace

Use fictional data only. This optional POSIX mode uses the native SQLCipher 4 database engine through the Python sqlcipher3 binding with native set_key support. Use an isolated environment and a trusted build of the binding. The tested binding is sqlcipher3 0.7.0. The ordinary Python sqlite3 module cannot provide live encryption.

## Start and reopen

Run the local workspace with a fresh private directory outside Git. Supply a strong passphrase interactively. Never put it in a URL, a command argument or a matter record.

```sh
contract-intel app --encrypted --data-dir ~/ci-encrypted-demo
```

The encrypted database is workspace.sqlcipher. Reopen with the same command and exact passphrase. Use the separate launch token for browser access. The passphrase must have 12–1024 characters. Whitespace and Unicode are significant. NULs, blank values and raw hexadecimal key syntax are rejected. Keep a copy in a password manager. There is no password reset.

## Behaviour and limits

- Encrypted and ordinary workspaces use distinct directories. Opening the other format, missing cipher support, damaged files and incorrect credentials stop the operation. An ordinary workspace is never converted automatically. Avoid deleting or renaming database files or their sidecars to work around an error.
- Each connection uses SQLCipher's native passphrase API and default database settings. The application reads the schema before exposing records. A wrong passphrase can produce engine diagnostics about unreadable pages. Check credentials and file integrity before retrying.
- The Python entry point is `contract_intelligence.live_store.open_encrypted(root, password)`. Pass the returned Store to the shared matter service or the grant, revoke and authenticate functions. Use the same ownership and directory restrictions as the [local workspace](LOCAL_WORKSPACE.md).
- Protect the device and its backups. Only database content at rest is covered here. The unlocked process holds the passphrase in memory. Browser sessions, export archives, downloaded documents and any plaintext backups require their own safeguards. Encryption cannot establish a user's identity or prevent access by privileged local processes.
- Keep a recovery copy of the complete private directory after clean shutdown on protected storage. Preserve file permissions, protect the passphrase separately, and test opening a restored copy in an isolated directory. A full copy also contains membership grants. Review and revoke outdated access before restarting. A [sealed logical backup](WORKSPACE_ADMIN.md) uses a separate format and its standard unseal operation creates a plaintext database.

## Encrypted recovery drill

With the optional live and vault dependencies available, use a new private destination at each step. The seal operation opens an existing encrypted workspace and writes a password-protected logical backup. The unseal operation below requests a new SQLCipher database.

```sh
contract-intel admin --encrypted --data-dir ~/ci-encrypted-demo seal --destination ~/ci-encrypted-snapshot
contract-intel admin --encrypted --data-dir ~/ci-encrypted-snapshot unseal --destination ~/ci-encrypted-recovery
contract-intel app --encrypted --data-dir ~/ci-encrypted-recovery
```

Use distinct passphrases for the live source, sealed archive and restored workspace. Keep the archive passphrase for future recovery. Review counts and historical records before switching. This logical backup never copies access grants. Reissue only the grants still required. The encrypted destination is selected at restore time. Omitting the encryption option produces an ordinary plaintext restore.

For Python integration, pass the open encrypted Store to `workspace_vault.seal(store, backup_directory, backup_password)`. Use `workspace_vault.unseal(backup_directory, fresh_directory, backup_password, live_password=new_password)` for direct encrypted recovery. The rebuild uses an in-memory database before copying into SQLCipher. No intermediate plaintext SQLite file is required.
