# Security model and current gaps

## Implemented foundation

- Owner bootstrap is one-time and requires a server-side setup secret.
- Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes.
- Session tokens are HMAC-signed and checked against revocable server-side session rows.
- Paired devices can be listed and their sessions revoked.
- WebSocket voice sessions authenticate with a bearer token in the first protocol message; tokens are not placed in the URL.
- Conversations, saved memories, and approval records are scoped by user ID.
- Tool requests are recorded as pending and expire. Approval records do not execute computer actions.
- Production deployment guidance requires HTTPS/WSS and a private model endpoint.

## Required before public production use

- Add distributed rate limiting for login, bootstrap, and pairing-code claims.
- Add encrypted backups and a tested restore procedure; SQLite data on the server volume is not encrypted by this application.
- Add security monitoring, audit export, and alerting for suspicious login/device events.
- Review reverse-proxy trust and forwarded client IP configuration.
- Consider PostgreSQL for multi-instance deployment and stronger concurrent-write workloads.
- Add a sandboxed tool broker with a strict allowlist and per-action authorization before enabling computer control.
- Run dependency scanning, threat modeling, and penetration testing.

## Data handling

The server stores complete conversation messages so the owner can reopen past chats. Selected messages can also be saved as long-term memory notes. Keyword-based recall may include relevant snippets from older conversations in the model prompt. Protect the database volume and backups as personal data.

Do not put secrets in frontend environment variables, browser bundles, repository files, screenshots, or chat messages. Keep `apps/api/.env` on the server and out of version control.
