# M.U.V.O.R.N delivery roadmap

## Foundation committed
- Responsive PWA interface for desktop and mobile screens.
- FastAPI service with health reporting and an Ollama-compatible, no-vendor-key chat adapter.
- Same-origin reverse-proxy container layout and CI build checks.
- Browser-native speech input/output as an early capability.

## Required next engineering milestones
1. Add authentication, device pairing, authorization, rate limiting, audit events, and persistent storage.
2. Add robust model-provider interfaces, streaming token responses, cancellation, conversation history, and memory.
3. Add streaming STT/TTS adapters and full-duplex WebSocket voice sessions; browser speech APIs remain only a fallback.
4. Add permissioned tools with explicit confirmation for high-impact operations.
5. Add native desktop packaging and Android/iOS distribution paths, then test on real hardware.
6. Add deployment health checks, observability, backups, and recovery tests.

A milestone is complete only after code, automated checks, and a reproducible test are present.
