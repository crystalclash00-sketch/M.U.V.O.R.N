# Deployment notes

## 1. Prepare the server

Use a machine you control with Docker Engine and the Compose plugin. For access from both PC and mobile, it must remain reachable over the internet or your private network. A device that is powered off cannot serve the assistant.

Copy the API environment template:

```bash
cp apps/api/.env.example apps/api/.env
```

Generate two different random secrets and place them in `apps/api/.env`:
- `MU_TOKEN_SECRET`: at least 32 random characters, used to sign login sessions.
- `MU_BOOTSTRAP_KEY`: at least 16 random characters, used only to create the first owner account.

Example generation on Linux/macOS:

```bash
openssl rand -hex 32
openssl rand -hex 24
```

Never commit `apps/api/.env`, share these values in chat, or reuse the same value for both secrets.

## 2. Configure a self-hosted model (no vendor API key)

You can run Ollama in the included private Docker profile or install it on a private host. For the included container, set in `apps/api/.env`:

```dotenv
MU_OLLAMA_BASE_URL=http://host.docker.internal:11434
MU_OLLAMA_MODEL=qwen2.5:7b
```

Start the included model service and download the model:\n\n```bash\ndocker compose --profile local-model up --build -d\ndocker compose exec ollama ollama pull qwen2.5:3b\n```\n\nIf Ollama runs directly on the host instead, set `MU_OLLAMA_BASE_URL=http://host.docker.internal:11434`. Never expose the Ollama port directly to the public internet. The model download and inference require storage, electricity, and capable hardware.

## 3. Start the services

```bash
docker compose up --build -d
```

The API database is stored in the named `muvorn-data` Docker volume. Back up this volume regularly; removing it destroys stored accounts, sessions, conversations, and memories.

## 4. Create the owner account

Open the web client through the server's HTTPS domain. Choose **First-time server setup**, enter the one-time `MU_BOOTSTRAP_KEY`, choose a username, and set a strong password (12+ characters). Owner creation is allowed only once.

Afterward, sign in on other devices with the same account, or generate an eight-digit one-time pairing code from a signed-in device and choose **Pair this device** on the new device. Pairing codes expire after five minutes.

## 5. Public deployment checklist

Before making the service available outside a trusted private network:
- Put a TLS reverse proxy in front of the web container and use HTTPS/WSS only.
- Configure firewall rules; expose only the HTTPS ingress.
- Keep the database volume private and create tested backups.
- Set a strong unique token secret and bootstrap key.
- Add rate limiting and monitoring at the reverse proxy/API layer.
- Review access logs and rotate secrets if a device is lost.
- Do not expose the model server's private port publicly.

Verify `https://your-domain.example/v1/health`. The health endpoint distinguishes API/database readiness from model readiness.

## Local development

Localhost is supported only as a developer convenience. Production clients use the same-origin API behind Nginx or a configured HTTPS API base URL; they never hard-code localhost.

## Current limitations

- Chat text streams from the Ollama server through the authenticated WebSocket voice gateway.
- Speech recognition and speech playback currently use browser-native capabilities. Browser support and permissions vary by device; this is not yet a native, low-latency audio codec/STT/TTS stack.
- Authentication, owner bootstrap, device-pairing API, persistent SQLite conversations, and saved memories are implemented as an initial foundation. Device-pairing UX, advanced rate limiting, PostgreSQL deployment, backups automation, and production penetration testing remain.
- Agent skills are catalogued but computer-control execution is disabled until a sandboxed permission broker exists.
- Native Windows/macOS/Linux and Android/iOS packages are not yet built or device-tested.
