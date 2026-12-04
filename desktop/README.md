# tarlAI leaf checker (computer program)

Imports leaf photos taken by the rover and gives each one a simple health estimate.
Nothing is automatic: you press a button for every step.

## Install (Windows)

1. Install Python 3.11 or newer from <https://www.python.org/downloads/>.
   On the first installer screen, tick **"Add python.exe to PATH"**. (The Microsoft Store
   "python" shortcut is not enough.)
2. Open PowerShell in this `desktop` folder and run:

```bash
python -m venv .venv
```

```bash
.venv\Scripts\pip install -r requirements.txt
```

3. Check it works (draws three test leaves and analyses them; should end with "All checks passed."):

```bash
.venv\Scripts\python tests\analyse_sample.py
```

## Run

```bash
.venv\Scripts\python app.py
```

## Using it

1. **Get photos in**, either way:
   - **Import photos… / Import folder…**: photos you downloaded from the phone page (unzip the
     "Download all" zip first). If the `.json` info files are next to the photos, they are imported too.
   - **Fetch from rover**: type the rover's address (for example `tarlai.local:8000` or
     `192.168.1.50:8000`) and press the button. It downloads only photos you don't have yet.
     The computer must be on the same Wi-Fi as the rover.
2. Select a photo and press **Analyse**, or press **Analyse all**.
3. **Export CSV…** saves every result in a spreadsheet file.

Photos are copied into `library/`, and results are kept in `library/results.json`.

## How the health estimate works

1. It finds the leaf: the biggest "plant-coloured" area in the photo.
2. It sorts each leaf pixel into **green** (healthy), **yellow** (stress, chlorosis) or
   **brown/dark** (dead tissue, spots).
3. Score = 100 − 1 × yellow % − 2 × brown %. 80 or more = **Healthy**, 55–79 = **Mild stress**,
   below 55 = **Unhealthy**.

All thresholds are in [analysis_config.py](analysis_config.py), with comments, so you can tune them.

**This is a colour estimate, not a disease diagnosis.** It gets confused by:

- brown soil or green grass behind the leaf (it may think the background is leaf),
- strong shadows, sunset light or coloured light,
- several overlapping leaves.

For the best results, tilt the camera so **one leaf fills most of the frame**, in even daylight,
with a plain, light background if you can. Check the "Analysis" picture: the white outline shows
what it thought the leaf was.

## Later: a real AI model

The analysis lives only in `leaf_health.py` (`analyse(image) -> dict`). A trained model (for example
one trained on the PlantVillage leaf-disease dataset) can replace it later by returning the same dict,
without changing the interface.
