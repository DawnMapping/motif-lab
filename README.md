# Bach Mathematical Pattern Visualizer

Interactive website that downloads Bach MIDI files, analyzes them for
mathematical patterns (Fibonacci, golden ratio, intervals, motifs), and
visualizes everything in a browser.

Live demo runs on GitHub Pages with embedded demo data (no setup needed).
Add real Bach data by running the two Python scripts below.

---

## Quick Start — Deploy to GitHub Pages (5 minutes)

### Step 1 — Create a GitHub repository

1. Go to [github.com/new](https://github.com/new)
2. Name it `bach-math-viz` (or anything)
3. Leave it **Public**
4. Click **Create repository**

### Step 2 — Push this project

```bash
cd bach-math-viz          # the folder you downloaded from Claude

git init
git add .
git commit -m "Initial Bach visualizer"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/bach-math-viz.git
git push -u origin main
```

### Step 3 — Enable GitHub Pages

1. Go to your repo → **Settings** → **Pages**
2. Source: **Deploy from a branch**
3. Branch: `main` / `/ (root)`
4. Click **Save**

Your site is live at `https://YOUR_USERNAME.github.io/bach-math-viz`
(takes ~60 seconds to build).

The site works immediately with a demo piece (Bach Prelude in C Major).

---

## Add Real Bach Data

### Install Python dependencies

```bash
pip install music21 requests tqdm
```

`music21` is the key library — it includes 371 Bach chorales built-in and
handles MIDI parsing.

### Download MIDI files

```bash
python scripts/01_download_bach.py
```

This downloads from three sources:
- **music21 corpus** — 371 Bach chorales (most reliable, built-in)
- **Direct URL downloads** — famous orchestral/keyboard works
- **Kunst der Fuge archive** — large collection of suites and inventions

Output: `midi/` folder with `.mid` files.

### Analyze and generate JSON

```bash
python scripts/02_analyze_bach.py
```

Options:
```bash
python scripts/02_analyze_bach.py --limit 50    # analyze first 50 only
python scripts/02_analyze_bach.py --force       # re-analyze existing files
```

Output: `data/` folder with one `.json` per piece + `data/index.json`.

### Push the data and redeploy

```bash
git add data/
git commit -m "Add analyzed Bach data"
git push
```

GitHub Pages rebuilds automatically. The sidebar will now show all your pieces.

---

## What the Visualizations Show

### Piano Roll
Each note is a colored rectangle. X = time (beats), Y = pitch.
Colors distinguish voices/parts. The piano key strip on the left
shows octave markers.

### Pitch Distribution
Bar chart of all 12 pitch classes (C, C#, D … B).
Bach's tonal pieces show a clear hierarchy around the tonic and dominant.

### Interval Histogram
Frequency of melodic intervals (steps between consecutive melody notes).
- Green = steps (m2, M2) — smooth melodic motion
- Orange = small leaps (m3, M3, P4, P5) — characteristic Bach leaps
- Red = large leaps — dramatic tension

Bach's melody lines famously balance stepwise motion with purposeful leaps.

### Mathematics — Golden Ratio (φ = 1.618…)
The piece is divided at the golden ratio point (61.8% through).
Note density before vs. after is compared to φ.
Many Bach works show near-golden-ratio proportions, possibly unconsciously.

### Mathematics — Fibonacci Section Analysis
The piece is sliced into N equal sections (N = Fibonacci number: 2, 3, 5, 8 …).
The ratio of note counts in adjacent slices is compared to φ.
Fibonacci numbers appear throughout Bach's counterpoint in phrase lengths
and voice entry spacings.

### Mathematics — Circle of Fifths
Key areas detected throughout the piece, shown as wedges.
Bach modulates systematically through related keys, often tracing
paths along the circle of fifths.

### Motifs
The most repeated 4-note melodic patterns (interval sequences).
- `+2` = up 2 semitones (major second)
- `-1` = down 1 semitone (half step)
Bach's fugues and inventions are built on a small number of recurring motifs.

---

## Project Structure

```
bach-math-viz/
├── index.html              ← The entire website (self-contained)
├── scripts/
│   ├── 01_download_bach.py ← Bulk MIDI downloader
│   └── 02_analyze_bach.py  ← MIDI → JSON analyzer
├── midi/                   ← Downloaded MIDI files (created by script)
├── data/                   ← Analysis JSON files  (created by script)
│   ├── index.json
│   └── *.json
└── README.md
```

The `index.html` file is entirely self-contained — it uses CDN libraries
(D3.js, Tone.js) and includes embedded demo data, so it works on GitHub
Pages with no build step.

---

## Technical Notes

- **MIDI source**: All music is from public domain archives (Bach died 1750).
  The music21 chorales are from the Bach Gesellschaft edition (1851–1900).
- **Audio playback**: Uses the Web Audio API via Tone.js with a triangle-wave
  synthesizer. No audio files are needed.
- **Math libraries**: Pure JavaScript — no numpy or scipy needed in the browser.
  All pattern analysis runs in Python at analysis time and is stored in JSON.

---

## Extending the Project

### Add more sources
Edit `DIRECT_URLS` in `01_download_bach.py` with any public-domain MIDI URLs.

### Add more analyses
Edit `analyze_file()` in `02_analyze_bach.py` — any data you add to the JSON
will be available in the website's `d.analysis` object.

### Add a new visualization tab
1. Add a `<button class="tab" data-panel="myview">` in `index.html`
2. Add a `<div class="panel" id="panel-myview">` block
3. Add a `renderMyView(d)` function called from `renderAllCharts()`

---

## License

Code: MIT. Music: Public domain (Bach died 1750).
