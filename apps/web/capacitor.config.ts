import type { CapacitorConfig } from "@capacitor/cli";

const config: CapacitorConfig = {
  appId: "com.muvorn.assistant",
  appName: "M.U.V.O.R.N",
  webDir: "dist",
  bundledWebRuntime: false,
  android: { allowMixedContent: false },
  ios: { contentInset: "automatic" }
};

export default config;
