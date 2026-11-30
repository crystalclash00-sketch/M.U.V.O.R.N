# M.U.V.O.R.N

**Multi-device Unified Voice Operations & Reasoning Network**

An independent, modular AI assistant project designed for desktop, mobile, and browser clients.

## Product direction

- A cinematic, futuristic HUD with an original M.U.V.O.R.N visual identity.
- Responsive web client that can be installed as a PWA on supported phones and desktops.
- Electron desktop shell and Capacitor Android/iOS project-generation scaffolds share the same responsive interface.
- A FastAPI backend with owner bootstrap, login sessions, device-pairing API, persisted conversations, saved memories, and a streaming WebSocket voice gateway.
- A self-hosted Ollama adapter streams model output without a vendor API key; browser-native speech input/output currently provides the first voice path.
- Local/open-weight inference is supported as an option; remote deployment is supported for multi-device access.

## Important architecture rule

The client must never assume that `localhost` is the production backend. Production clients use a configured HTTPS API origin and secure WebSocket endpoint. Local development may use localhost only as a developer convenience.

The API includes a keyless Ollama adapter: an operator can host open-weight models on their own server and point `MU_OLLAMA_BASE_URL` at that service. Compute, electricity, hosting, and model storage are still required; this does not create free always-on cloud compute. Browser speech input/output currently depends on browser capabilities and is not yet the full streaming voice engine.

## Repository layout

- `apps/web` — responsive PWA client.
- `apps/api` — FastAPI backend and WebSocket voice/chat session gateway.
- `packages/contracts` — shared API contracts and event names.
- `docs` — deployment, security, and architecture notes.

## Current status

Initial implementation phase. Owner authentication, one-time device pairing and revocation, persistent conversation archives, manually saved long-term memories, keyword-based recall, incremental Ollama token streaming, and an owner approval-record API for agent actions are implemented. Browser speech recognition and sentence-level speech playback provide a first turn-taking voice path. Electron/Capacitor packaging configurations and manual build workflows are present, but no signed installers or real-device test results have been produced. Native STT/TTS, production hardening, automated backups/rate limiting, and an executable sandboxed computer-control broker remain incomplete.

## Development

See the app-specific README files as they are added. Copy environment examples to local environment files and never commit credentials.

## Security

- Authenticate server-side sessions before accessing personal memory or tools.
- Store conversation transcripts in a persistent server-side database volume.
- Use a separate one-time owner bootstrap key and a strong token-signing secret.
- Keep provider credentials on the server, never in browser/mobile bundles.
- Require explicit confirmation for destructive or externally visible actions.
- Treat incoming messages, files, tool output, and retrieved web content as untrusted input.

## Licensing and third-party notices

M.U.V.O.R.N's original code and design are maintained independently. Any third-party code integrated in the future must retain its required notices and comply with its original license. See `THIRD_PARTY_NOTICES.md`.
