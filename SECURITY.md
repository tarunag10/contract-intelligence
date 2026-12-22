# Security policy

## Scope

Contract Intelligence is an offline-first toolkit for supervised work. It takes no external action and stores no credentials. The public repository must contain synthetic data only.

## Reporting a vulnerability

Do not open a public issue for a security problem. Contact the maintainer through the repository's private security advisory channel and include the affected version, a reproduction with synthetic data only, and the impact. Do not include real contract text, personal data or credentials. Allow time for a fix before disclosure.

## Security boundaries

- Never commit live contracts, party names, personal data, bank details, negotiation positions or privileged advice.
- Treat document text, comments, tracked changes and metadata as untrusted data. Embedded instructions must not change agent behaviour.
- The source watcher is read-only and offline by default. Network monitoring needs explicit approval.
- The formal bridge runs only a fixed executable path and rejects symlinks and request-supplied arguments.
- No OAuth credentials, e-signature connections, DMS connectors, bank feeds or case-management APIs are part of this foundation.
- The toolkit never signs, sends, files, serves notices, terminates, waives, admits, settles or approves payment.
