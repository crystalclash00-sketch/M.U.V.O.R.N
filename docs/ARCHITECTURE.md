# M.U.V.O.R.N architecture

## Runtime topology

```text
Desktop browser / installed PWA / future desktop shell
                      |
                 HTTPS + WSS
                      |
            Web client / reverse proxy
                      |
                 FastAPI API
             /        |         \
         Chat      Voice      Device sessions
           |          |             |
      Model adapter  STT/TTS     Auth + pairing
           |
   Local or hosted inference
```

## Cross-device strategy

The first client is a responsive Progressive Web App. It shares one interface across desktop browsers and mobile browsers and can be installed where the platform supports PWA installation. A native desktop wrapper and native mobile packaging are separate delivery targets; they are not implied by a web build.

## Backend reliability requirements

- Production API origin must be configurable and reachable over HTTPS.
- Voice transport uses secure WebSockets (WSS) behind the same reverse proxy.
- Health checks must distinguish API availability from model readiness.
- Provider adapters must have timeouts, cancellation, bounded retries, and clear error states.
- Conversation and device state must be stored server-side before multi-device sync is considered complete.
- Authentication, authorization, rate limits, audit logs, and encrypted secret storage are mandatory before public deployment.

## Model and speech providers

The API currently has no model or speech provider configured. Add provider adapters behind stable interfaces rather than coupling the UI to one vendor. For a no-third-party-key setup, the operator must host compatible open-weight models and speech services on hardware with sufficient compute. A hosted endpoint still requires infrastructure and operating costs.

## Safety boundaries

Tools that delete data, send communications, spend money, change security settings, or affect another person must require explicit user confirmation and appropriate authorization.
