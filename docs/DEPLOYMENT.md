# Deployment notes

## Container deployment

1. Install Docker Engine and the Compose plugin on a server you control.
2. Copy `.env.example` to `.env` and set the public origin and desired port.
3. Build and start with `docker compose up --build -d`.
4. Put a TLS reverse proxy (for example, Caddy or an equivalent managed ingress) in front of the web port.
5. Configure DNS and HTTPS, then verify `https://your-domain.example/v1/health`.

The current API is a foundation, not a production-ready public service. The chat endpoint intentionally returns `model_not_configured`. Authentication, authorization, persistent storage, model/STT/TTS adapters, rate limiting, and operational monitoring must be implemented before exposing personal data or enabling tools.

## Local development

Localhost is supported only as a developer convenience. Production clients must not hard-code localhost; they call the configured same-origin API or a configured HTTPS API base URL.
