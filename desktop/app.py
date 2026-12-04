"""
tarlAI leaf checker - desktop program.

    python app.py

Get photos in (Import photos / Import folder / Fetch from rover), select one, press
Analyse. Nothing happens automatically: every action is a button press.

Why Tkinter: it comes with Python on Windows, so there is no web server or extra
GUI toolkit to install, and the code is easy to follow.

Photos are copied into the library/ folder next to this file, so the program keeps
working when the rover is switched off. Results are saved in library/results.json.
"""

import csv
import json
import shutil
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import cv2
from PIL import Image, ImageTk

import leaf_health
import rover_client

HERE = Path(__file__).resolve().parent
LIBRARY = HERE / "library"
RESULTS_FILE = LIBRARY / "results.json"
SETTINGS_FILE = HERE / "settings.json"
IMAGE_TYPES = (".jpg", ".jpeg", ".png")
PREVIEW_SIZE = (460, 345)
THUMB_SIZE = (64, 48)

# Numbers we keep from each analysis (the images are not saved, they are re-made on demand).
RESULT_KEYS = ("found", "green_pct", "yellow_pct", "brown_pct", "spots", "score", "label", "leaf_fraction")


def bgr_to_tk(image_bgr, size):
    """OpenCV image -> something Tkinter can show, shrunk to fit `size`."""
    rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    pil = Image.fromarray(rgb)
    pil.thumbnail(size)
    return ImageTk.PhotoImage(pil)


class LeafApp:
    def __init__(self, root):
        self.root = root
        root.title("tarlAI leaf checker")
        root.geometry("1180x720")
        LIBRARY.mkdir(exist_ok=True)

        self.results = self._load_json(RESULTS_FILE, {})
        settings = self._load_json(SETTINGS_FILE, {})
        self.thumbs = {}        # Tkinter forgets images unless we keep a reference
        self.preview_refs = []

        self._build_toolbar(settings.get("rover_address", "tarlai.local:8000"))
        self._build_body()
        self.status = ttk.Label(root, text="", anchor="w", padding=(8, 4))
        self.status.pack(fill="x", side="bottom")

        self.refresh_list()
        self.set_status(f"Library: {LIBRARY}")

    # ------------------------------------------------------------------ layout

    def _build_toolbar(self, address):
        bar = ttk.Frame(self.root, padding=8)
        bar.pack(fill="x")
        ttk.Button(bar, text="Import photos…", command=self.import_files).pack(side="left")
        ttk.Button(bar, text="Import folder…", command=self.import_folder).pack(side="left", padx=4)

        ttk.Separator(bar, orient="vertical").pack(side="left", fill="y", padx=8)
        ttk.Label(bar, text="Rover:").pack(side="left")
        self.address = tk.StringVar(value=address)
        ttk.Entry(bar, textvariable=self.address, width=22).pack(side="left", padx=4)
        ttk.Button(bar, text="Fetch from rover", command=self.fetch_from_rover).pack(side="left")

        ttk.Separator(bar, orient="vertical").pack(side="left", fill="y", padx=8)
        ttk.Button(bar, text="Analyse", command=self.analyse_selected).pack(side="left")
        ttk.Button(bar, text="Analyse all", command=self.analyse_all).pack(side="left", padx=4)
        ttk.Button(bar, text="Export CSV…", command=self.export_csv).pack(side="left")
        ttk.Button(bar, text="Remove from library", command=self.remove_selected).pack(side="right")

    def _build_body(self):
        body = ttk.Frame(self.root, padding=(8, 0, 8, 0))
        body.pack(fill="both", expand=True)

        # Left: list of photos with thumbnails
        style = ttk.Style()
        style.configure("Photos.Treeview", rowheight=THUMB_SIZE[1] + 6)
        left = ttk.Frame(body)
        left.pack(side="left", fill="y")
        self.tree = ttk.Treeview(left, columns=("score", "label"), style="Photos.Treeview",
                                 selectmode="extended", height=12)
        self.tree.heading("#0", text="Photo")
        self.tree.heading("score", text="Score")
        self.tree.heading("label", text="Result")
        self.tree.column("#0", width=260)
        self.tree.column("score", width=50, anchor="center")
        self.tree.column("label", width=100)
        scroll = ttk.Scrollbar(left, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="y")
        scroll.pack(side="left", fill="y")
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.show_selected())

        # Right: original and colour overlay side by side, results underneath
        right = ttk.Frame(body, padding=(12, 0, 0, 0))
        right.pack(side="left", fill="both", expand=True)
        images = ttk.Frame(right)
        images.pack(fill="x")
        self.original_label = ttk.Label(images, text="Original", compound="top")
        self.original_label.pack(side="left", padx=(0, 8))
        self.overlay_label = ttk.Label(images, text="Analysis (green / yellow / brown)", compound="top")
        self.overlay_label.pack(side="left")

        self.result_text = tk.Text(right, height=12, wrap="word", relief="flat",
                                   font=("Segoe UI", 11))
        self.result_text.pack(fill="both", expand=True, pady=(12, 0))
        self.result_text.configure(state="disabled")

    # ------------------------------------------------------------------ helpers

    @staticmethod
    def _load_json(path, default):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return default

    def _save_results(self):
        with open(RESULTS_FILE, "w", encoding="utf-8") as f:
            json.dump(self.results, f, indent=2)

    def set_status(self, text):
        self.status.configure(text=text)
        self.root.update_idletasks()

    def photo_info(self, name):
        """The .json file the rover saved next to the photo (time, soil...), or {}."""
        return self._load_json(LIBRARY / (Path(name).stem + ".json"), {}) or {}

    def library_photos(self):
        return sorted((p for p in LIBRARY.iterdir() if p.suffix.lower() in IMAGE_TYPES),
                      key=lambda p: p.name, reverse=True)

    def selected_names(self):
        return list(self.tree.selection())

    def _thumb(self, path):
        if path.name not in self.thumbs:
            try:
                with Image.open(path) as image:
                    image.thumbnail(THUMB_SIZE)
                    self.thumbs[path.name] = ImageTk.PhotoImage(image)
            except Exception:
                return ""
        return self.thumbs[path.name]

    # ------------------------------------------------------------------ the photo list

    def refresh_list(self):
        selected = self.selected_names()
        self.tree.delete(*self.tree.get_children())
        for path in self.library_photos():
            result = self.results.get(path.name, {})
            score = result.get("score")
            self.tree.insert("", "end", iid=path.name, text="  " + path.name, image=self._thumb(path),
                             values=("" if score is None else score, result.get("label", "")))
        for name in selected:
            if self.tree.exists(name):
                self.tree.selection_add(name)

    def show_selected(self):
        names = self.selected_names()
        if not names:
            return
        name = names[0]
        try:
            image = leaf_health.load_image(LIBRARY / name)
        except ValueError as error:
            self.show_text(str(error))
            return

        result = self.results.get(name)
        if result:
            # Re-run the analysis to draw the overlay (fast, and saves storing extra images).
            full = leaf_health.analyse(image)
            self.show_images(full["image"], full["overlay"])
        else:
            self.show_images(image, None)
        self.show_text(self.describe(name, result))

    def show_images(self, original, overlay):
        self.preview_refs = [bgr_to_tk(original, PREVIEW_SIZE)]
        self.original_label.configure(image=self.preview_refs[0])
        if overlay is not None:
            self.preview_refs.append(bgr_to_tk(overlay, PREVIEW_SIZE))
            self.overlay_label.configure(image=self.preview_refs[1])
        else:
            self.overlay_label.configure(image="")

    def show_text(self, text):
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.insert("1.0", text)
        self.result_text.configure(state="disabled")

    def describe(self, name, result):
        info = self.photo_info(name)
        lines = [name]
        if info.get("taken_at"):
            lines.append(f"Taken: {info['taken_at']}")
        soil = info.get("soil")
        lines.append(f"Soil moisture: {soil['percent']} % ({soil['volts']} V)" if soil
                     else "Soil moisture: no reading taken near this photo")
        lines.append("")
        if not result:
            lines.append("Not analysed yet - press Analyse.")
        elif not result["found"]:
            lines.append("No leaf found. Try a photo where one leaf fills most of the frame,")
            lines.append("on a plain light background, in even light.")
        else:
            lines += [
                f"RESULT: {result['label']}   (score {result['score']} / 100)",
                "",
                f"Green (healthy):     {result['green_pct']} %",
                f"Yellow (stress):     {result['yellow_pct']} %",
                f"Brown/dark (damage): {result['brown_pct']} %",
                f"Brown spots:         {result['spots']}",
                f"Leaf covers {round(result['leaf_fraction'] * 100)} % of the photo",
            ]
        lines += ["", "This is a simple colour estimate, not a disease diagnosis. Shadows, "
                      "coloured light and green or brown backgrounds can fool it."]
        return "\n".join(lines)

    # ------------------------------------------------------------------ getting photos in

    def _copy_in(self, source):
        """Copy one photo (and its .json info, if next to it) into the library."""
        target = LIBRARY / source.name
        if target.exists():
            return False  # already have it
        shutil.copy2(source, target)
        info = source.with_suffix(".json")
        if info.exists():
            shutil.copy2(info, LIBRARY / info.name)
        return True

    def import_files(self):
        paths = filedialog.askopenfilenames(
            title="Choose leaf photos", filetypes=[("Images", "*.jpg *.jpeg *.png"), ("All files", "*.*")])
        self._import([Path(p) for p in paths])

    def import_folder(self):
        folder = filedialog.askdirectory(title="Choose a folder of leaf photos (e.g. the unzipped download)")
        if folder:
            self._import([p for p in Path(folder).iterdir() if p.suffix.lower() in IMAGE_TYPES])

    def _import(self, paths):
        if not paths:
            return
        added = sum(1 for p in paths if self._copy_in(p))
        self.refresh_list()
        self.set_status(f"Imported {added} new photo(s), skipped {len(paths) - added} already in the library.")

    def fetch_from_rover(self):
        address = self.address.get()
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump({"rover_address": address}, f)
        self.set_status(f"Connecting to {address} …")
        try:
            new = rover_client.fetch_new_photos(
                address, LIBRARY,
                progress=lambda i, n, name: self.set_status(f"Downloading {i}/{n}: {name}"))
        except Exception as error:
            self.set_status("Fetch failed.")
            messagebox.showerror("Fetch from rover",
                                 f"Could not get photos from {address}.\n\n{error}\n\n"
                                 "Is the rover on, and is this computer on the same Wi-Fi?")
            return
        self.refresh_list()
        self.set_status(f"Fetched {len(new)} new photo(s) from the rover.")

    def remove_selected(self):
        names = self.selected_names()
        if not names:
            return
        if not messagebox.askyesno("Remove", f"Remove {len(names)} photo(s) from the library?\n"
                                             "(Photos on the rover are not touched.)"):
            return
        for name in names:
            for path in (LIBRARY / name, LIBRARY / (Path(name).stem + ".json")):
                if path.exists():
                    path.unlink()
            self.results.pop(name, None)
        self._save_results()
        self.refresh_list()

    # ------------------------------------------------------------------ analysis

    def _analyse(self, name):
        result = leaf_health.analyse_file(LIBRARY / name)
        self.results[name] = {k: result[k] for k in RESULT_KEYS}
        return result

    def analyse_selected(self):
        names = self.selected_names()
        if not names:
            messagebox.showinfo("Analyse", "Select a photo in the list first.")
            return
        for i, name in enumerate(names, start=1):
            self.set_status(f"Analysing {i}/{len(names)}: {name}")
            self._analyse(name)
        self._save_results()
        self.refresh_list()
        self.show_selected()
        self.set_status(f"Analysed {len(names)} photo(s).")

    def analyse_all(self):
        names = [p.name for p in self.library_photos()]
        for i, name in enumerate(names, start=1):
            self.set_status(f"Analysing {i}/{len(names)}: {name}")
            self._analyse(name)
            self.root.update()  # keep the window responsive during a long run
        self._save_results()
        self.refresh_list()
        self.show_selected()
        self.set_status(f"Analysed all {len(names)} photo(s).")

    def export_csv(self):
        if not self.results:
            messagebox.showinfo("Export", "Nothing analysed yet.")
            return
        path = filedialog.asksaveasfilename(title="Save results", defaultextension=".csv",
                                            initialfile="leaf_results.csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return
        # utf-8-sig so Excel opens it with the right characters.
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["file", "taken_at", "soil_percent", "green_pct", "yellow_pct",
                             "brown_pct", "spots", "score", "label"])
            for name in sorted(self.results):
                r = self.results[name]
                info = self.photo_info(name)
                soil = info.get("soil") or {}
                writer.writerow([name, info.get("taken_at", ""), soil.get("percent", ""),
                                 r["green_pct"], r["yellow_pct"], r["brown_pct"], r["spots"],
                                 "" if r["score"] is None else r["score"], r["label"]])
        self.set_status(f"Saved {path}")


if __name__ == "__main__":
    root = tk.Tk()
    LeafApp(root)
    root.mainloop()
