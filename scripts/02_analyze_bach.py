#!/usr/bin/env python3
"""
Bach Mathematical Pattern Analyzer
====================================
Reads MIDI files from midi/ and produces JSON files in data/ that
the website can load for visualization.

Analyses performed per piece:
  • Notes (pitch, start, duration, velocity, part/voice)
  • Pitch class distribution (which of the 12 notes appears most)
  • Interval histogram (melodic leaps: semitone distances)
  • Note duration distribution (quarters, halves, etc.)
  • Melodic contour (pitch trajectory over time)
  • Fibonacci pattern detection (section lengths vs Fibonacci sequence)
  • Golden ratio analysis (where φ falls within the piece)
  • Circle-of-fifths movement (key area changes)
  • Repetition / motif detection (simple sliding-window n-gram count)

Usage:
    pip install music21 tqdm
    python scripts/02_analyze_bach.py [--limit 50]

Output:
    data/index.json    — catalogue of all analyzed pieces
    data/<name>.json   — full analysis for each piece
"""

import os
import sys
import json
import glob
import argparse
import hashlib
from pathlib import Path
from collections import Counter

try:
    from music21 import converter, note as m21note, chord as m21chord, stream, key, meter
    HAS_MUSIC21 = True
except ImportError:
    print("ERROR: music21 is required.  pip install music21")
    sys.exit(1)

try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

MIDI_DIR = Path("midi")

GOLDEN_RATIO = 1.6180339887498948
FIBONACCI = [1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610]

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# Interval names (semitone count → label)
INTERVAL_NAMES = {
    0: "P1 (unison)", 1: "m2", 2: "M2", 3: "m3", 4: "M3",
    5: "P4", 6: "TT", 7: "P5", 8: "m6", 9: "M6",
    10: "m7", 11: "M7", 12: "P8 (octave)",
}


# ══════════════════════════════════════════════════════════════════════════════
# Note extraction
# ══════════════════════════════════════════════════════════════════════════════
def flat_notes(part):
    """Compatible with both music21 v7 (.flat) and v8+ (.flatten())."""
    try:
        return part.flatten().notes
    except AttributeError:
        return part.flat.notes


def extract_notes(score):
    """Flatten all parts into a list of note dictionaries."""
    notes = []
    for part_idx, part in enumerate(score.parts):
        try:
            elements = flat_notes(part)
        except Exception:
            continue
        for el in elements:
            if isinstance(el, m21note.Note):
                _append_note(notes, el, part_idx)
            elif isinstance(el, m21chord.Chord):
                for p in el.pitches:
                    _append_note(notes, el, part_idx, override_pitch=p)
    notes.sort(key=lambda n: (n["start"], n["pitch"]))
    return notes


def _append_note(notes, el, part_idx, override_pitch=None):
    p = override_pitch or el.pitch
    vel = 64
    try:
        v = el.volume.velocity
        if v is not None:
            vel = int(v)
    except Exception:
        pass
    notes.append({
        "pitch": p.midi,
        "name": p.name,
        "octave": p.octave,
        "start": round(float(el.offset), 4),
        "duration": round(float(el.duration.quarterLength), 4),
        "velocity": vel,
        "part": part_idx,
    })


# ══════════════════════════════════════════════════════════════════════════════
# Individual analyses
# ══════════════════════════════════════════════════════════════════════════════
def pitch_distribution(notes: list) -> dict:
    """Count occurrences of each pitch class (C, D, E …)."""
    counter = Counter(n["name"] for n in notes)
    # Ensure all 12 pitch classes are present
    result = {name: 0 for name in NOTE_NAMES}
    for name, count in counter.items():
        base = name.replace("-", "b")  # normalise flats
        # Map enharmonics
        enharmonic_map = {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#", "Bb": "A#"}
        base = enharmonic_map.get(base, base)
        if base in result:
            result[base] += count
    return result


def interval_histogram(notes: list) -> dict:
    """Count melodic intervals (consecutive notes, part 0 = soprano/melody)."""
    melody = sorted([n for n in notes if n["part"] == 0], key=lambda n: n["start"])
    counts = Counter()
    for i in range(1, len(melody)):
        semitones = melody[i]["pitch"] - melody[i - 1]["pitch"]
        abs_semi = min(abs(semitones), 12)  # cap at octave
        label = INTERVAL_NAMES.get(abs_semi, f"{abs_semi} semitones")
        counts[label] += 1
    return dict(sorted(counts.items(), key=lambda x: x[1], reverse=True))


def duration_distribution(notes: list) -> dict:
    """Summarise note lengths as fraction of a whole note."""
    DUR_LABELS = {
        0.25: "sixteenth", 0.5: "eighth", 0.75: "dotted eighth",
        1.0: "quarter", 1.5: "dotted quarter", 2.0: "half",
        3.0: "dotted half", 4.0: "whole",
    }
    counter = Counter()
    for n in notes:
        d = round(n["duration"] * 4) / 4  # quantise
        label = DUR_LABELS.get(d, f"{d}q")
        counter[label] += 1
    return dict(counter.most_common())


def melodic_contour(notes: list, max_points: int = 200) -> list:
    """Return a downsampled pitch-over-time series for the melody."""
    melody = sorted([n for n in notes if n["part"] == 0], key=lambda n: n["start"])
    if not melody:
        return []
    step = max(1, len(melody) // max_points)
    return [{"t": n["start"], "p": n["pitch"]} for n in melody[::step]]


def fibonacci_analysis(notes: list) -> dict:
    """
    Check whether the piece's structure resonates with Fibonacci numbers.
    Method: divide the piece into N equal time slices and count notes per slice
    for N in FIBONACCI. Also report the ratio of consecutive slice counts.
    """
    if not notes:
        return {}
    total_dur = max(n["start"] + n["duration"] for n in notes)
    results = []
    for fib in FIBONACCI:
        if fib < 2:
            continue
        slice_size = total_dur / fib
        counts = []
        for i in range(fib):
            lo, hi = i * slice_size, (i + 1) * slice_size
            c = sum(1 for n in notes if lo <= n["start"] < hi)
            counts.append(c)
        # Compute ratio of adjacent slices
        ratios = []
        for i in range(1, len(counts)):
            if counts[i - 1] > 0:
                ratios.append(round(counts[i] / counts[i - 1], 4))
        avg_ratio = round(sum(ratios) / len(ratios), 4) if ratios else 0
        results.append({
            "n": fib,
            "slice_counts": counts,
            "avg_consecutive_ratio": avg_ratio,
            "deviation_from_phi": round(abs(avg_ratio - GOLDEN_RATIO), 4),
        })
    return {"slices": results, "phi": GOLDEN_RATIO}


def golden_ratio_analysis(notes: list) -> dict:
    """
    Find the Golden Ratio split point in the piece and report note density
    before and after, and how close the actual density split is to φ.
    """
    if not notes:
        return {}
    total_dur = max(n["start"] + n["duration"] for n in notes)
    # φ split: longer segment / shorter segment = φ
    split = total_dur / GOLDEN_RATIO        # = total * (φ-1)/φ ≈ 0.618 * total
    before = [n for n in notes if n["start"] < split]
    after  = [n for n in notes if n["start"] >= split]
    ratio = round(len(before) / max(len(after), 1), 4)
    return {
        "total_duration_beats": round(total_dur, 2),
        "golden_split_beat": round(split, 2),
        "notes_before": len(before),
        "notes_after": len(after),
        "actual_ratio": ratio,
        "phi": GOLDEN_RATIO,
        "deviation": round(abs(ratio - GOLDEN_RATIO), 4),
        "percent_match": round(100 - abs(ratio - GOLDEN_RATIO) / GOLDEN_RATIO * 100, 1),
    }


def motif_detection(notes: list, n: int = 4, top_k: int = 10) -> list:
    """
    Find the most repeated n-grams (melodic motifs) in the melody.
    Each motif is a sequence of n interval steps (in semitones).
    """
    melody = sorted([n for n in notes if n["part"] == 0], key=lambda n: n["start"])
    pitches = [n["pitch"] for n in melody]
    if len(pitches) < n + 1:
        return []
    intervals = [pitches[i + 1] - pitches[i] for i in range(len(pitches) - 1)]
    ngrams = Counter()
    for i in range(len(intervals) - n + 1):
        gram = tuple(intervals[i:i + n])
        ngrams[gram] += 1
    top = ngrams.most_common(top_k)
    return [{"motif": list(gram), "count": cnt} for gram, cnt in top if cnt > 1]


def circle_of_fifths_movement(score) -> list:
    """Return a sequence of key area estimates throughout the piece."""
    segments = []
    try:
        measures = list(score.parts[0].getElementsByClass("Measure"))
        window = 8  # analyse every 8 bars
        for i in range(0, len(measures), window):
            chunk = stream.Part()
            for m in measures[i:i + window]:
                chunk.append(m)
            k = chunk.analyze("key")
            segments.append({
                "measure": i + 1,
                "key": str(k),
                "tonic": k.tonic.name,
                "mode": k.mode,
                "fifths": k.sharps,  # position on circle of fifths
            })
    except Exception:
        pass
    return segments


# ══════════════════════════════════════════════════════════════════════════════
# Top-level file analyser
# ══════════════════════════════════════════════════════════════════════════════
def analyze_file(filepath: str) -> dict:
    score = converter.parse(filepath)

    notes = extract_notes(score)
    # Limit raw note array sent to website (keeps JSON manageable)
    notes_for_site = notes[:3000]

    # Key signature
    detected_key = "Unknown"
    try:
        k = score.analyze("key")
        detected_key = str(k)
    except Exception:
        pass

    # Time signature
    time_sig = "4/4"
    try:
        flat = score.flatten() if hasattr(score, 'flatten') else score.flat
        ts = list(flat.getElementsByClass("TimeSignature"))
        if ts:
            time_sig = str(ts[0].ratioString)
    except Exception:
        pass

    # Tempo
    bpm = 80
    try:
        flat = score.flatten() if hasattr(score, 'flatten') else score.flat
        tempos = list(flat.getElementsByClass("MetronomeMark"))
        if tempos:
            bpm = int(tempos[0].number)
    except Exception:
        pass

    return {
        "title": Path(filepath).stem,
        "source_file": Path(filepath).name,
        "key": detected_key,
        "time_signature": time_sig,
        "bpm": bpm,
        "num_parts": len(score.parts),
        "total_notes": len(notes),
        "notes": notes_for_site,
        "analysis": {
            "pitch_distribution": pitch_distribution(notes),
            "interval_histogram": interval_histogram(notes),
            "duration_distribution": duration_distribution(notes),
            "melodic_contour": melodic_contour(notes),
            "fibonacci": fibonacci_analysis(notes),
            "golden_ratio": golden_ratio_analysis(notes),
            "motifs": motif_detection(notes),
            "circle_of_fifths": circle_of_fifths_movement(score),
        },
    }


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════
def main():
    parser = argparse.ArgumentParser(description="Analyze Bach MIDI → JSON")
    parser.add_argument("--limit", type=int, default=100,
                        help="Maximum number of files to analyze (default 100)")
    parser.add_argument("--force", action="store_true",
                        help="Re-analyze even if JSON already exists")
    args = parser.parse_args()

    midi_files = sorted(MIDI_DIR.glob("*.mid")) + sorted(MIDI_DIR.glob("*.midi"))
    midi_files = midi_files[:args.limit]

    if not midi_files:
        print(f"No MIDI files found in {MIDI_DIR}/")
        print("Run scripts/01_download_bach.py first.")
        sys.exit(1)

    print(f"Analyzing {len(midi_files)} MIDI files…")

    index = []
    iterator = tqdm(midi_files) if HAS_TQDM else midi_files

    for fp in iterator:
        json_path = DATA_DIR / (fp.stem + ".json")
        if json_path.exists() and not args.force:
            # Load existing for index
            try:
                with open(json_path) as f:
                    d = json.load(f)
                index.append({"id": fp.stem, "title": d["title"],
                               "key": d["key"], "total_notes": d["total_notes"],
                               "bpm": d.get("bpm", 80)})
            except Exception:
                pass
            continue

        if not HAS_TQDM:
            print(f"  → {fp.name}")
        try:
            data = analyze_file(str(fp))
            with open(json_path, "w") as f:
                json.dump(data, f, separators=(",", ":"))
            index.append({
                "id": fp.stem,
                "title": data["title"],
                "key": data["key"],
                "total_notes": data["total_notes"],
                "bpm": data.get("bpm", 80),
            })
        except Exception as e:
            print(f"  ✗ {fp.name}: {e}")

    # Write catalogue
    index.sort(key=lambda x: x["title"])
    with open(DATA_DIR / "index.json", "w") as f:
        json.dump(index, f, indent=2)

    print(f"\n✅  Done. {len(index)} pieces in data/index.json")
    print("→  Now commit the data/ folder and push to GitHub.")


if __name__ == "__main__":
    main()
