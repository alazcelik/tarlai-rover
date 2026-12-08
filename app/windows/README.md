# tarlAI Studio for Windows

Standalone native desktop wrapper (`tarlAI-Studio.exe`) for tarlAI Studio, powered by Microsoft Edge WebView2 via `pywebview`.

> **Runtime requirement:** Microsoft Edge WebView2 Runtime comes preinstalled on Windows 11 and most Windows 10 systems (if unavailable, `tarlAI-Studio` falls back to opening in the default web browser).

## Run from source

From the repository root on Windows (Python 3.10+):

```powershell
pip install -r app/windows/requirements.txt
python app/windows/tarlai_studio.py
```

Optional flags:

- `--debug` — enable local HTTP request logs and WebView DevTools.
- `--port <N>` — choose a preferred loopback port (defaults to `18472`, falling back to an ephemeral port if busy so `localStorage` and IndexedDB custom AI models stay persistent across launches).
- `--browser` — open Studio in the default web browser instead of WebView2.

## Build `tarlAI-Studio.exe`

On Windows:

```powershell
pip install -r app/windows/requirements.txt
python app/windows/build_exe.py
```

The build script stages `app/web` into `app/web-build` (excluding test files, `.map` files, and hidden files), packages a single-file windowed executable into `app/dist/tarlAI-Studio.exe` with `app/windows/tarlai.ico`, and cleans `app/windows/build/` afterward.
