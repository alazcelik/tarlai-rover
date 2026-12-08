#!/usr/bin/env python3
"""Native desktop launcher for tarlAI Studio.

Serves app/web over a loopback HTTP server (with exact MIME types and HTTP Range
support for video and WebAssembly/ONNX assets) and opens it inside a native
Windows WebView2 window via pywebview, falling back to the system browser if
WebView2 / pywebview is unavailable.
"""

from __future__ import annotations

import argparse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import inspect
import os
from pathlib import Path
import signal
import sys
import threading
from urllib.parse import unquote, urlsplit
import webbrowser

HOST = "127.0.0.1"
PREFERRED_PORT = 18472
WINDOW_TITLE = "tarlAI Studio"
WINDOW_WIDTH = 1360
WINDOW_HEIGHT = 860
WINDOW_MIN_SIZE = (1024, 680)
CHUNK_SIZE = 64 * 1024

# Explicit MIME table so Windows registry quirks (e.g. .js -> text/plain) never
# break ES scripts, WebAssembly streaming, ONNX models, or HTML5 video seeking.
MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".htm": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".mjs": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".ico": "image/x-icon",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".ttf": "font/ttf",
    ".json": "application/json; charset=utf-8",
    ".wasm": "application/wasm",
    ".onnx": "application/octet-stream",
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".md": "text/markdown; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
}


def find_web_root() -> Path:
    """Return the resolved path to the bundled or source web directory."""
    if getattr(sys, "frozen", False):
        return (Path(sys._MEIPASS) / "web").resolve()  # type: ignore[attr-defined]
    return (Path(__file__).resolve().parent.parent / "web").resolve()


def mime_for_path(path: Path) -> str:
    """Return the exact HTTP Content-Type for a static asset path."""
    return MIME_TYPES.get(path.suffix.lower(), "application/octet-stream")


def parse_byte_range(range_header: str | None, file_size: int) -> tuple[str, int, int] | None:
    """Parse an HTTP Range header against file_size.

    Returns:
      - None if no valid single-byte range header was provided (serve 200 OK).
      - ("ok", start, end) for a satisfiable inclusive byte range (206).
      - ("unsatisfiable", 0, 0) for a syntactically valid but unsatisfiable range (416).
    """
    if not range_header:
        return None
    raw = range_header.strip()
    if not raw.lower().startswith("bytes="):
        return None
    spec = raw[6:].strip()
    if not spec or "," in spec or spec.count("-") != 1:
        return None

    start_part, end_part = (part.strip() for part in spec.split("-", 1))
    if not start_part and not end_part:
        return None

    if not start_part:
        if not end_part.isdigit():
            return None
        suffix_len = int(end_part)
        if suffix_len <= 0 or file_size <= 0:
            return ("unsatisfiable", 0, 0)
        start = max(0, file_size - suffix_len)
        end = file_size - 1
        return ("ok", start, end)

    if not start_part.isdigit():
        return None
    start = int(start_part)
    if end_part:
        if not end_part.isdigit():
            return None
        end = int(end_part)
        if end < start:
            return None
    else:
        end = file_size - 1

    if file_size <= 0 or start >= file_size:
        return ("unsatisfiable", 0, 0)
    return ("ok", start, min(end, file_size - 1))


class StudioHTTPRequestHandler(BaseHTTPRequestHandler):
    """Static file handler with exact MIME headers and HTTP Range support."""

    protocol_version = "HTTP/1.1"
    server_version = "tarlAIStudio/1.0"

    def log_message(self, format: str, *args: object) -> None:
        if getattr(self.server, "debug", False) and sys.stderr is not None:
            super().log_message(format, *args)

    def do_HEAD(self) -> None:
        self._serve(send_body=False)

    def do_GET(self) -> None:
        self._serve(send_body=True)

    def _resolve_target(self) -> Path | None:
        req_path = unquote(urlsplit(self.path).path or "/")
        if req_path in ("", "/"):
            rel = "studio.html"
        else:
            rel = req_path.lstrip("/")

        web_root: Path = self.server.web_root  # type: ignore[attr-defined]
        candidate = (web_root / rel).resolve()
        if not candidate.is_relative_to(web_root):
            return None
        if candidate.is_dir():
            index = (candidate / "studio.html").resolve()
            if index.is_relative_to(web_root) and index.is_file():
                return index
            index = (candidate / "index.html").resolve()
            if index.is_relative_to(web_root) and index.is_file():
                return index
            return None
        if not candidate.is_file():
            return None
        return candidate

    def _serve(self, send_body: bool) -> None:
        target = self._resolve_target()
        if target is None:
            self.send_error(HTTPStatus.NOT_FOUND, "File not found")
            return

        try:
            stat = target.stat()
            file_size = stat.st_size
            mime_type = mime_for_path(target)
            range_result = parse_byte_range(self.headers.get("Range"), file_size)

            if range_result is not None and range_result[0] == "unsatisfiable":
                self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Range", f"bytes */{file_size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return

            if range_result is not None and range_result[0] == "ok":
                _, start, end = range_result
                length = end - start + 1
                self.send_response(HTTPStatus.PARTIAL_CONTENT)
                self.send_header("Content-Type", mime_type)
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
                self.send_header("Content-Length", str(length))
                self.send_header("Last-Modified", self.date_time_string(stat.st_mtime))
                self.end_headers()
                if send_body and length > 0:
                    self._stream_range(target, start, length)
                return

            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", mime_type)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(file_size))
            self.send_header("Last-Modified", self.date_time_string(stat.st_mtime))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            if send_body and file_size > 0:
                self._stream_range(target, 0, file_size)
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            # Normal when <video> seeks or closes buffered range requests early.
            self.close_connection = True
        except OSError:
            if not self.headers_sent:
                self.send_error(HTTPStatus.INTERNAL_SERVER_ERROR, "Read failed")
            else:
                self.close_connection = True

    def _stream_range(self, target: Path, start: int, length: int) -> None:
        with target.open("rb") as fh:
            if start:
                fh.seek(start)
            remaining = length
            while remaining > 0:
                chunk = fh.read(min(CHUNK_SIZE, remaining))
                if not chunk:
                    break
                self.wfile.write(chunk)
                remaining -= len(chunk)


class StudioHTTPServer(ThreadingHTTPServer):
    """Loopback multi-threaded HTTP server serving the Studio web directory."""

    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, server_address: tuple[str, int], web_root: Path, debug: bool = False) -> None:
        self.web_root = web_root.resolve()
        self.debug = debug
        super().__init__(server_address, StudioHTTPRequestHandler)


def start_http_server(
    web_root: Path,
    preferred_port: int = PREFERRED_PORT,
    debug: bool = False,
) -> tuple[StudioHTTPServer, threading.Thread, int]:
    """Bind the loopback HTTP server on preferred_port (falling back to port 0) and start it."""
    ports_to_try = [preferred_port, 0] if preferred_port else [0]
    last_err: OSError | None = None
    server: StudioHTTPServer | None = None

    for candidate_port in ports_to_try:
        try:
            server = StudioHTTPServer((HOST, candidate_port), web_root=web_root, debug=debug)
            break
        except OSError as exc:
            last_err = exc

    if server is None:
        assert last_err is not None
        raise last_err

    actual_port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, name="tarlai-http", daemon=True)
    thread.start()
    return server, thread, actual_port


def get_storage_dir() -> str | None:
    """Return a writable per-user directory for persistent WebView2 storage."""
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or Path.home())
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))

    target = base / "tarlAI-Studio" / "webview"
    try:
        target.mkdir(parents=True, exist_ok=True)
        probe = target / ".write-probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return str(target)
    except OSError:
        return None


def _ensure_std_streams() -> None:
    """Prevent crashes in PyInstaller --windowed builds where stdout/stderr are None."""
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")


def _show_error(message: str) -> None:
    if os.name == "nt":
        try:
            import ctypes

            ctypes.windll.user32.MessageBoxW(0, message, WINDOW_TITLE, 0x10)
            return
        except Exception:
            pass
    if sys.stderr is not None:
        print(f"ERROR: {message}", file=sys.stderr)


def _supports_kwarg(fn: object, name: str) -> bool:
    try:
        params = inspect.signature(fn).parameters  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return False
    return name in params or any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())


def _launch_browser_and_wait(url: str, debug: bool = False) -> None:
    webbrowser.open(url)
    if debug or (sys.stdout is not None and sys.stdout.isatty()):
        print(f"{WINDOW_TITLE} running at {url} (press Ctrl+C to quit)")

    stop_event = threading.Event()

    def _on_signal(_signum: int, _frame: object) -> None:
        stop_event.set()

    for sig in (signal.SIGINT, getattr(signal, "SIGTERM", None)):
        if sig is not None:
            try:
                signal.signal(sig, _on_signal)
            except (OSError, ValueError):
                pass

    try:
        while not stop_event.wait(timeout=0.5):
            pass
    except KeyboardInterrupt:
        pass


def _launch_webview(url: str, debug: bool = False) -> bool:
    """Open Studio in pywebview. Returns False if pywebview/WebView2 cannot start."""
    try:
        import webview  # type: ignore[import-not-found]
    except Exception:
        return False

    try:
        if hasattr(webview, "settings"):
            webview.settings["ALLOW_DOWNLOADS"] = True
    except Exception:
        pass

    create_kwargs: dict[str, object] = {
        "width": WINDOW_WIDTH,
        "height": WINDOW_HEIGHT,
        "min_size": WINDOW_MIN_SIZE,
    }
    if _supports_kwarg(webview.create_window, "background_color"):
        create_kwargs["background_color"] = "#14231A"
    if _supports_kwarg(webview.create_window, "text_select"):
        create_kwargs["text_select"] = True

    def ensure_window() -> None:
        if not getattr(webview, "windows", None):
            webview.create_window(WINDOW_TITLE, url, **create_kwargs)

    start_kwargs: dict[str, object] = {}
    if _supports_kwarg(webview.start, "debug"):
        start_kwargs["debug"] = debug
    if _supports_kwarg(webview.start, "private_mode"):
        start_kwargs["private_mode"] = False
    storage_dir = get_storage_dir()
    if storage_dir and _supports_kwarg(webview.start, "storage_path"):
        start_kwargs["storage_path"] = storage_dir

    ensure_window()
    try:
        webview.start(gui="edgechromium", **start_kwargs)
        return True
    except Exception:
        ensure_window()
        try:
            webview.start(**start_kwargs)
            return True
        except Exception:
            return False


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Launch tarlAI Studio desktop app.")
    parser.add_argument("--debug", action="store_true", help="Enable HTTP logs and WebView DevTools.")
    parser.add_argument(
        "--port",
        type=int,
        default=PREFERRED_PORT,
        help=f"Preferred loopback port (default: {PREFERRED_PORT}, falls back to ephemeral if busy).",
    )
    parser.add_argument(
        "--browser",
        action="store_true",
        help="Open in the default web browser instead of the native WebView2 window.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    _ensure_std_streams()
    args = parse_args(argv)

    web_root = find_web_root()
    if not (web_root / "studio.html").is_file():
        _show_error(f"Could not locate Studio web files in:\n{web_root}")
        return 1

    server, _thread, port = start_http_server(
        web_root=web_root,
        preferred_port=args.port,
        debug=args.debug,
    )
    url = f"http://{HOST}:{port}/studio.html"

    try:
        if args.browser or not _launch_webview(url, debug=args.debug):
            _launch_browser_and_wait(url, debug=args.debug)
    finally:
        server.shutdown()
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
