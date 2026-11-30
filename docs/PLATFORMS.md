# Desktop and mobile packaging

## Shared client

The responsive web app is the shared UI. It is packaged through:
- PWA installation in supported desktop/mobile browsers.
- Electron for Windows, macOS, and Linux desktop installers.
- Capacitor for Android and iOS native project generation.

## Configure the server URL

Browser/PWA deployment behind the same domain can leave `VITE_API_BASE_URL` empty. A packaged native app must be built with `VITE_API_BASE_URL` set to the public HTTPS origin of the M.U.V.O.R.N server; the voice WebSocket URL is derived as WSS.

## Desktop builds

```bash
cd apps/web
npm install
npm run build
cd ../desktop
npm install
npm run dist:win
# or npm run dist:mac / npm run dist:linux
```

Build on the target operating system for the most reliable native signing and packaging. Signing/notarization credentials are not included.

## Android and iOS project generation

```bash
cd apps/web
npm install
npm run build
npm run cap:add:android
npm run cap:sync
```

For iOS, run `npm run cap:add:ios` on macOS with Xcode installed, then open the generated project in Xcode. Android builds require Android Studio/SDK. App-store signing, provisioning, privacy disclosures, and store review remain owner tasks.

## Voice caveat

The current browser voice path uses Web Speech Recognition and browser speech synthesis. Native Android/iOS builds need native speech-recognition and text-to-speech adapters, and Electron may require a local STT/TTS service. Do not treat packaging scaffolds as proof that native voice works on every device.
