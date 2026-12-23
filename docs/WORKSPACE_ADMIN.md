# Local workspace administration

Use the [local workspace](LOCAL_WORKSPACE.md) with fictional data on a trusted POSIX machine. The OS account controlling the private directory controls all local administration. These commands are local only. Use a new path outside any Git checkout, on private storage with an existing trusted parent. No symlinks, shared drives or automatic cloud sync. The examples assume an existing workspace at ~/ci-fictional.

## Back up and restore

```sh
contract-intel admin --data-dir ~/ci-fictional backup --destination ~/ci-snapshot-01
contract-intel admin --data-dir ~/ci-snapshot-01 restore --destination ~/ci-recovered-01
contract-intel app --data-dir ~/ci-recovered-01
```

Stop the server before recovery or migration. Use a different fresh destination for every attempt. Never open the snapshot itself as a live workspace. Backup reads a consistent database snapshot and rebuilds the revision history and heads into an owner-only directory. It omits member credentials and does not back up exports or unrelated files. Every revision and head is checked. The snapshot contains a SQLite file and a manifest with schema version, matter and revision counts and SHA-256. Keep the reported checksum separately. Restore checks file permissions, schema, database integrity, revision chains, counts and digest, then verifies the copy. Compare the counts, historical records and one export before switching directories.

Neither artifact is encrypted. The digest detects accidental changes but cannot establish authenticity when an attacker controls both files. Protect backup media and keep a known-good copy separately. If verification fails, stop, preserve evidence, investigate and retry from a trusted source into another new directory. Do not use partial outputs. Grants deliberately do not survive this restore, preventing revival of revoked tokens. Reissue only necessary permissions.

## Upgrade and rollback

New workspaces use schema 2. Schema 1 supports the original matter operations but has no persistent grants. To migrate an existing schema-1 workspace, stop the server and run once.

```sh
contract-intel admin --data-dir ~/ci-fictional migrate --destination ~/ci-before-upgrade
```

Migration verifies a schema-1 backup before adding the members table and changing the version within one transaction. A failed schema or integrity check rolls back the transaction. Unexpected schemas are refused. To roll back after a committed migration, leave the upgraded copy untouched and restore the pre-upgrade backup into a new directory. Check post-upgrade activity before switching, since later writes will be absent. Do not edit SQLite files or reset version numbers manually.

## Named local access

```sh
contract-intel admin --data-dir ~/ci-fictional grant --user sample-editor --role editor
contract-intel admin --data-dir ~/ci-fictional grant --user sample-reviewer --role reviewer
contract-intel admin --data-dir ~/ci-fictional revoke --user sample-editor
```

Grant returns a random bearer token once. Only its digest is stored. Enter it in the local interface in place of the launch token. Avoid logs, shell arguments, URLs, clipboard history and shared terminals. Tokens persist across restarts until revoked or replaced. Granting again to the same case-sensitive username rotates the token. Revocation affects subsequent requests, not in-flight operations or previously downloaded copies. Keep the per-launch owner token private. Check the effective role with GET /api/v1/session using the X-Workspace-Token header.

| Role | Read all workspace matters | Create or revise counter | Record draft choices | Download archives |
|---|---|---|---|---|
| viewer | Yes | No | No | No |
| editor | Yes | Yes | No | Yes |
| reviewer | Yes | No | Yes | Yes |
| admin | Yes | Yes | Yes | Yes |

Named HTTP permissions are workspace-wide. A viewer can still copy material they can read. Use separate data directories and server instances for separate groups. A token from one does not grant access to another. Stateless tools operate on supplied input. The admin HTTP role cannot grant membership through the browser. Filesystem owners and processes running as them can bypass these controls. This pilot provides neither tenant isolation nor independent identity proof. Keep the service loopback-only and do not use real client data.

## Optional encrypted backup

Use `seal` when the backup itself needs password protection. Install the optional Python `cryptography` dependency in the same environment as the command. Existing plain backup, restore and migration commands remain unchanged.

```sh
contract-intel admin --data-dir ~/ci-fictional seal --destination ~/ci-vault-01
contract-intel admin --data-dir ~/ci-vault-01 unseal --destination ~/ci-recovered-02
```

Choose a fresh private destination each time. Enter the passphrase interactively. Use a long, randomly generated passphrase, 12–1024 characters, and keep it separately in a secure password manager. The exact text, including any spaces and Unicode characters, must be supplied on restore. There is no password reset. Test recovery before relying on a backup.

- The backup directory contains only `workspace.vault`. The tool verifies revision history, excludes local login grants and encrypts the records in memory. Keep the reported checksum separately to identify the right snapshot. Store the encrypted backup and the password separately.
- Unseal checks authenticity before creating the destination and verifies the history again during recovery. A damaged file or wrong passphrase stops recovery. Use a trusted copy and a new destination after any failure. Check the restored history before reissuing grants.
- Format M01-VAULT-1 uses the cryptography library's Scrypt (N = 131072, r = 8, p = 1, 16-byte random salt) and AES-256-GCM (12-byte random nonce and 16-byte tag). The format identifier, salt and nonce are authenticated. The plaintext payload limit is 64 MiB, including JSON and revision metadata. Allow memory for the key derivation, multiple in-memory buffers and SQLite verification.
- Only the vault file is encrypted. The source, restored SQLite database, exported documents, plain migration backup and process memory remain sensitive. Use protected local storage and a trusted device. The file length and returned counts are visible. Backups cannot establish that a snapshot is the newest one. Never direct plain backup commands at a vault directory.
