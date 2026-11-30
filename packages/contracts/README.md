# API and event contracts

Base path: `/v1`. All endpoints below require a bearer session unless marked public.

## Public bootstrap and health
- `GET /health` — API, database, and model readiness.
- `POST /auth/bootstrap` — create the first owner account once, using the server-side setup key.
- `POST /auth/login` — username/password login.
- `POST /auth/devices/pair/claim` — claim a short-lived eight-digit code from an authenticated owner device.

## Authenticated identity and devices
- `GET /auth/me`
- `POST /auth/logout`
- `GET /auth/devices`
- `DELETE /auth/devices/{device_id}`
- `POST /auth/devices/pair/start`

## Conversations and memory
- `POST /chat` — non-streaming text response; saves each user/assistant message.
- `GET /conversations`
- `GET /conversations/{conversation_id}/messages`
- `GET /memories?q=...`
- `POST /memories`
- `DELETE /memories/{memory_id}`

## Skills and permission records
- `GET /skills`
- `GET /actions/pending`
- `POST /actions/request`
- `POST /actions/{approval_id}/decision`

Permission decisions are records only. No computer action is executed by this foundation.

## WebSocket voice protocol

Endpoint: `/v1/voice`. The client must send an authentication packet immediately after opening the socket:

```json
{ "type": "auth", "token": "<bearer-session-token>" }
```

After an `authenticated` session status, send recognized user speech as text:

```json
{ "type": "user.transcript", "text": "Hello M.U.V.O.R.N", "conversation_id": null }
```

Server events:
- `session.status` — authenticated transport status.
- `assistant.start` — begins a model response and supplies the conversation ID.
- `assistant.delta` — incremental text chunk from Ollama.
- `assistant.done` — response completed.
- `error` — typed error code and safe message.

The browser client currently obtains speech text through browser-native Speech Recognition and speaks sentence chunks through browser-native Speech Synthesis. The WebSocket streams model text; this contract is not yet a raw-audio streaming protocol.
