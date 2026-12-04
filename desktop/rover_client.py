"""
Talks to the rover's web server to download photos.

Uses only Python's built-in urllib, so there is nothing extra to install.
Nothing here runs by itself: the interface calls fetch_new_photos() when you press
"Fetch from rover".
"""

import json
import urllib.parse
import urllib.request
from pathlib import Path

TIMEOUT_S = 10


def _base_url(address):
    """Accepts 'tarlai.local', 'tarlai.local:8000' or 'http://192.168.1.50:8000'."""
    address = address.strip().rstrip("/")
    if not address.startswith(("http://", "https://")):
        address = "http://" + address
    if urllib.parse.urlparse(address).port is None:
        address += ":8000"
    return address


def list_photos(address):
    with urllib.request.urlopen(_base_url(address) + "/api/photos", timeout=TIMEOUT_S) as response:
        return json.load(response)


def _download(url, target):
    # Write to a temporary name first, so a broken download never looks like a real photo.
    partial = target.with_name(target.name + ".part")
    with urllib.request.urlopen(url, timeout=60) as response, open(partial, "wb") as f:
        while True:
            chunk = response.read(64 * 1024)
            if not chunk:
                break
            f.write(chunk)
    partial.replace(target)


def fetch_new_photos(address, library_dir, progress=None):
    """Download every photo (and its .json info) that is not in library_dir yet.
    progress(done, total, name) is called after each photo if given.
    Returns the list of new photo names."""
    base = _base_url(address)
    library_dir = Path(library_dir)
    library_dir.mkdir(parents=True, exist_ok=True)

    photos = list_photos(address)
    new = [p for p in photos if not (library_dir / p["name"]).exists()]
    for i, photo in enumerate(new, start=1):
        name = photo["name"]
        quoted = urllib.parse.quote(name)
        _download(f"{base}/api/photos/{quoted}", library_dir / name)
        # The info file is optional - an older photo might not have one.
        if photo.get("info") is not None:
            json_name = Path(name).with_suffix(".json").name
            with open(library_dir / json_name, "w") as f:
                json.dump(photo["info"], f, indent=2)
        if progress:
            progress(i, len(new), name)
    return [p["name"] for p in new]
