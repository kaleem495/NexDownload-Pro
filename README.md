# NexDownload Pro — Windows source project

This is a working source-code implementation, not a visual-only mockup. It is an early development release (0.2.0), not yet a signed or precompiled Windows installer. It uses the aria2 download engine over its local JSON-RPC interface and a Chrome Manifest V3 extension that forwards supported HTTP/HTTPS URLs to the desktop app.

## Current implemented functionality
- Windows desktop UI built with PySide6.
- aria2-based HTTP/HTTPS download engine.
- Multi-connection settings (4/8/16/32), when the server supports byte ranges.
- Download queue, live speed/progress, pause, resume and remove.
- Choose download folder.
- Dark/light theme.
- Chrome extension toolbar popup and right-click link/page actions.
- Optional Chrome auto-capture (off by default).
- Localhost-only browser bridge protected by a random token.

## Important limitations
- Download acceleration is not guaranteed. The origin server must support range requests and must not impose a lower limit.
- This version does not claim universal video-site support. It only forwards ordinary accessible HTTP/HTTPS URLs. It does not bypass DRM, authentication, paywalls or site restrictions.
- The browser bridge uses a local token. Do not share that token.
- The extension is unpacked for local testing; Chrome Web Store publication requires a developer account and review.
- This source ZIP does not include a precompiled aria2 binary or a signed Windows installer. Those must be built/tested on a Windows machine.

## 1. Install prerequisites
1. Install 64-bit Python 3.11 or newer.
2. Install aria2 for Windows and ensure `aria2c.exe` is on PATH.
3. Open PowerShell in this folder and run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 2. Run the desktop application

```powershell
cd app
python main.py
```

The first run creates `%APPDATA%\NexDownloadPro\config.json`. The `rpc_secret` value in that file is the Browser Bridge Token. Copy it into the Chrome extension popup.

## 3. Install the Chrome extension
1. Open `chrome://extensions`.
2. Turn on **Developer mode**.
3. Choose **Load unpacked**.
4. Select the `extension` folder.
5. Click the extension icon, paste the `rpc_secret` value from `%APPDATA%\NexDownloadPro\config.json`, and save.
6. Use right-click **Download with NexDownload Pro** on a direct download link.
7. Optional: enable automatic capture in the popup. Keep it off if you want Chrome to handle normal downloads.

The desktop application must be running for the browser bridge to accept downloads.

## 4. Build a Windows executable

Run from the project root in PowerShell:

```powershell
pip install pyinstaller
pyinstaller --noconfirm --clean --windowed --name NexDownloadPro app/main.py
```

Copy `aria2c.exe` next to the generated executable or include it using PyInstaller `--add-binary` and update packaging paths. Test on a clean Windows 10 and Windows 11 64-bit machine before distributing.

## 5. Release checklist
- Test direct downloads from servers that support HTTP range requests.
- Test servers that do not support range requests.
- Test pause/resume after closing and reopening the app.
- Test long filenames, unicode filenames and duplicate names.
- Test Chrome bridge with desktop app closed and running.
- Test Windows 10 and Windows 11.
- Scan release artifacts and sign the installer if distributing publicly.

## Project layout
- `app/main.py` — desktop UI, aria2 process, localhost browser bridge.
- `app/rpc.py` — aria2 JSON-RPC client.
- `extension/` — Chrome extension.
- `scripts/` — packaging helper scripts.


## 6. Build an installer (on Windows)
1. Run `scripts\setup_windows.ps1` from PowerShell.
2. Run `scripts\build_windows.ps1`. It runs the included RPC unit test and creates `dist\NexDownloadPro\`.
3. Install Inno Setup 6.
4. Open `NexDownloadPro.iss` in Inno Setup and compile it.
5. Test the generated installer on clean Windows 10 and Windows 11 64-bit machines.

The installer script packages the application and extension files. aria2 remains a separately installed dependency in this early release; the setup script installs it using Windows Package Manager where available.

## 7. Run the included unit test
```powershell
py -m unittest discover -s tests -v
```


## 8. Automated Windows build (recommended for beginners)
This repository includes `.github/workflows/windows-release.yml`. It builds on a real Windows GitHub Actions runner, bundles aria2 into the app, runs the unit tests, creates a Windows x64 installer with Inno Setup, and packages the Chrome extension.

To use it:
1. Create a GitHub account and a new empty repository.
2. Upload the contents of this project to that repository.
3. Open the repository's **Actions** tab and enable workflows if GitHub asks.
4. Select **Build NexDownload Pro for Windows** and click **Run workflow**.
5. When the run completes, open the run and download the `NexDownloadPro-Windows-Release` artifact.
6. Extract that artifact. It contains the Windows setup executable and Chrome extension ZIP.

For a public GitHub Release, push a version tag such as `v0.3.0`. The workflow then attaches the installer, extension ZIP and standalone EXE to the release.

This pipeline is included but has not been executed from this ChatGPT session. Do not treat the generated installer as tested until the Windows workflow succeeds and the resulting app has been installed and exercised on Windows 10 and Windows 11.
