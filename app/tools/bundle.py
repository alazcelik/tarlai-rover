#!/usr/bin/env python3
"""
bundle.py - turn a web page made of many files into ONE self-contained .html file.

Why: the Studio (computer app) should open with a double-click, without starting a web server.
A browser opening a page from disk (file://) can still load other files next to it, but you would
have to copy the whole app/web folder around. One file is easier to share, e-mail or put on a USB stick.

What it does, step by step:
  1. Every <link rel="stylesheet" href="x.css"> becomes a <style> block with the CSS inside.
     @import url(other.css) inside that CSS is followed and inlined too.
     url(...) inside CSS (fonts, pictures) becomes a "data URL" (the file itself, written as text).
  2. Every <script src="x.js"></script> becomes a <script> block with the code inside.
  3. Every text like 'assets/photos/corn.jpg' anywhere in the HTML/JS is replaced by the data URL
     of that picture. That covers <img src="assets/..."> and paths written in the JavaScript.
  4. Pictures that are NOT written out in full anywhere (for example a path the JavaScript glues
     together from pieces), plus demo videos, ONNX Runtime WASM, and AI models/metadata,
     go into window.ASSET_DATA, and window.assetUrl(path) looks them up.

Usage:
  python3 bundle.py <input.html> <output.html>
Only the Python standard library is used, so it runs anywhere Python 3 runs.
"""
import base64
import json
import mimetypes
import os
import re
import sys

# File types we know how to embed, with the type name the browser expects.
MIME = {
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
    ".webp": "image/webp", ".svg": "image/svg+xml", ".ico": "image/x-icon",
    ".woff2": "font/woff2", ".woff": "font/woff", ".ttf": "font/ttf",
    ".wasm": "application/wasm", ".onnx": "application/octet-stream", ".json": "application/json",
    ".mp4": "video/mp4", ".webm": "video/webm",
}
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")
VIDEO_EXT = (".mp4", ".webm")
WASM_EXT = (".wasm",)
MODEL_EXT = (".onnx", ".json")

warnings = []


def warn(msg):
    warnings.append(msg)
    print("  warning: " + msg, file=sys.stderr)


def is_external(url):
    """http://, https://, //cdn..., data: and blob: links are left alone."""
    return re.match(r"^([a-z]+:|//|#)", url, re.I) is not None


_data_cache = {}


def data_url(path):
    """Read a file and return it as data:<type>;base64,<content>."""
    path = os.path.normpath(path)
    if path not in _data_cache:
        ext = os.path.splitext(path)[1].lower()
        mime = MIME.get(ext) or mimetypes.guess_type(path)[0] or "application/octet-stream"
        with open(path, "rb") as f:
            _data_cache[path] = "data:%s;base64,%s" % (mime, base64.b64encode(f.read()).decode("ascii"))
    return _data_cache[path]


def read_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def inline_css(css_path, seen=None):
    """Return the CSS of css_path with @imports and url(...) resolved."""
    seen = seen or set()
    css_path = os.path.normpath(css_path)
    if css_path in seen:            # protects against a.css importing b.css importing a.css
        return ""
    seen.add(css_path)
    folder = os.path.dirname(css_path)
    css = read_text(css_path)

    # @import url(fonts.css);  or  @import "fonts.css";
    def do_import(m):
        target = m.group(1) or m.group(2)
        if is_external(target):
            warn("%s imports an online file (%s); it will need internet" % (css_path, target))
            return m.group(0)
        return inline_css(os.path.join(folder, target), seen)
    css = re.sub(r"""@import\s+(?:url\(\s*['"]?([^'")]+)['"]?\s*\)|['"]([^'"]+)['"])\s*;""", do_import, css)

    # url(../assets/fonts/x.woff2)  -> url(data:font/woff2;base64,...)
    def do_url(m):
        target = m.group(1).strip()
        if is_external(target):
            return m.group(0)
        clean = target.split("#")[0].split("?")[0]
        full = os.path.join(folder, clean)
        if not os.path.isfile(full):
            warn("%s points to a missing file: %s" % (css_path, target))
            return m.group(0)
        return 'url("%s")' % data_url(full)
    css = re.sub(r"""url\(\s*['"]?([^'")]+)['"]?\s*\)""", do_url, css)
    return css


def bundle(html_path, out_path):
    root = os.path.dirname(os.path.abspath(html_path))
    html = read_text(html_path)

    # 1. Stylesheets -> <style>
    def do_link(m):
        tag = m.group(0)
        if not re.search(r"""rel\s*=\s*['"]?stylesheet""", tag, re.I):
            return tag                         # e.g. <link rel="icon">: handled by step 3
        href = re.search(r"""href\s*=\s*['"]([^'"]+)['"]""", tag, re.I)
        if not href or is_external(href.group(1)):
            return tag
        full = os.path.join(root, href.group(1))
        if not os.path.isfile(full):
            warn("stylesheet not found: " + href.group(1))
            return tag
        css = inline_css(full)
        return "<style>/* %s */\n%s\n</style>" % (href.group(1), css.replace("</style", "<\\/style"))
    html = re.sub(r"<link\b[^>]*>", do_link, html, flags=re.I)

    # 2. Scripts -> inline <script>
    def do_script(m):
        attrs = m.group(1)
        src = re.search(r"""src\s*=\s*['"]([^'"]+)['"]""", attrs, re.I)
        if is_external(src.group(1)):
            warn("online script kept as a link (needs internet): " + src.group(1))
            return m.group(0)
        full = os.path.join(root, src.group(1))
        if not os.path.isfile(full):
            warn("script not found: " + src.group(1))
            return m.group(0)
        js = read_text(full)
        # The text "</script" inside the code would end the <script> block early. "<\/script" means the same in JS.
        js = re.sub(r"</(script)", r"<\\/\1", js, flags=re.I)
        other = re.sub(r"""\s*\bsrc\s*=\s*['"][^'"]+['"]""", "", attrs, flags=re.I)
        return "<script%s>/* %s */\n%s\n</script>" % (other, src.group(1), js)
    html = re.sub(r"<script\b([^>]*\bsrc\s*=[^>]*)>\s*</script>", do_script, html, flags=re.I)

    # 3. Every literal "assets/....png|jpg|svg" path -> data URL.
    #    (?<![\w/.-]) makes sure we match the start of a path, not the middle of "x/assets/..".
    used = set()

    def do_asset(m):
        rel = m.group(2)
        full = os.path.join(root, rel)
        if not os.path.isfile(full):
            warn("picture not found: " + rel)
            return m.group(0)
        used.add(os.path.normpath(rel))
        return data_url(full)
    asset_re = re.compile(r"(?<![\w/.-])(\./)?(assets/[\w./-]+?\.(?:png|jpe?g|gif|webp|svg))", re.I)
    html = asset_re.sub(do_asset, html)

    # 4. Assets that were never written out in full (unused images in assets/, plus demo videos,
    #    ONNX Runtime WASM, and AI models/metadata): keep them in a lookup table so dynamic
    #    paths and fetch()/video calls can resolve them via window.assetUrl(path).
    extra = {}

    def collect_assets(sub_parts, exts, skip_used=False):
        base = os.path.join(root, *sub_parts)
        if not os.path.isdir(base):
            return
        for folder, _dirs, files in os.walk(base):
            for name in sorted(files):
                if not name.lower().endswith(exts):
                    continue
                full = os.path.join(folder, name)
                norm = os.path.normpath(os.path.relpath(full, root))
                if skip_used and norm in used:
                    continue
                key = norm.replace(os.sep, "/")
                extra[key] = data_url(full)

    collect_assets(("assets",), IMAGE_EXT, skip_used=True)
    collect_assets(("assets", "video"), VIDEO_EXT)
    collect_assets(("vendor", "ort"), WASM_EXT)
    collect_assets(("models",), MODEL_EXT)

    lines = ["window.ASSET_DATA = {"]
    lines += ["  %s: %s," % (json.dumps(k), json.dumps(v)) for k, v in sorted(extra.items())]
    lines += ["};",
              "// assetUrl(path): the data URL for a bundled asset like 'assets/photos/corn.jpg' or 'models/leaf.onnx'.",
              "// In this one-file version assets live inside the page; anything unknown is returned unchanged.",
              "window.assetUrl = function (p) { return window.ASSET_DATA[String(p).replace(/^(\\.\\/)+/, '')] || p; };"]
    shim = "<script>/* bundled assets (added by tools/bundle.py) */\n" + "\n".join(lines) + "\n</script>\n"
    # Put it first in <head> so every other script can use it.
    if re.search(r"<head[^>]*>", html, re.I):
        html = re.sub(r"(<head[^>]*>)", lambda m: m.group(1) + "\n" + shim, html, count=1, flags=re.I)
    else:
        html = shim + html

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    size = os.path.getsize(out_path)
    print("  %s  (%.1f MB, %d pictures inlined, %d in ASSET_DATA)"
          % (out_path, size / 1e6, len(used), len(extra)))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    bundle(sys.argv[1], sys.argv[2])
