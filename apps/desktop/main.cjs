const { app, BrowserWindow, shell } = require("electron");
const path = require("node:path");

function createWindow() {
  const indexPath = app.isPackaged
    ? path.join(process.resourcesPath, "app", "web-dist", "index.html")
    : path.join(__dirname, "..", "web", "dist", "index.html");

  const window = new BrowserWindow({
    width: 1440,
    height: 920,
    minWidth: 360,
    minHeight: 600,
    backgroundColor: "#050912",
    title: "M.U.V.O.R.N",
    autoHideMenuBar: true,
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true
    }
  });

  window.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith("https://")) void shell.openExternal(url);
    return { action: "deny" };
  });
  window.loadFile(indexPath);
}

app.whenReady().then(() => {
  createWindow();
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});
