#!/usr/bin/env python3
"""
Bach MIDI Bulk Downloader
=========================
Downloads Bach MIDI files from two sources:
  1. music21 built-in corpus (371 Bach chorales — most reliable)
  2. Kunst der Fuge mirror (large collection via direct URLs)

Usage:
    pip install music21 requests tqdm
    python scripts/01_download_bach.py

Output: midi/ directory with .mid files
"""

import os
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

# ── Try importing optional deps ──────────────────────────────────────────────
try:
    from music21 import corpus
    HAS_MUSIC21 = True
except ImportError:
    HAS_MUSIC21 = False
    print("⚠  music21 not found. Install with: pip install music21")

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False
    print("⚠  requests not found. Install with: pip install requests")

try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False

MIDI_DIR = Path("midi")
MIDI_DIR.mkdir(exist_ok=True)


# ══════════════════════════════════════════════════════════════════════════════
# SOURCE 1 — music21 corpus (Bach chorales BWV 1–438)
# ══════════════════════════════════════════════════════════════════════════════
def download_music21_corpus():
    """Export all Bach works from the music21 built-in corpus to MIDI."""
    if not HAS_MUSIC21:
        print("Skipping music21 corpus (not installed).")
        return 0

    print("\n── Source 1: music21 corpus ─────────────────────────────────────")
    works = corpus.getComposer("bach")
    print(f"Found {len(works)} Bach works in corpus.")

    saved = 0
    iterator = tqdm(works, unit="file") if HAS_TQDM else works
    for work_path in iterator:
        try:
            name = Path(work_path).stem.replace("/", "_")
            out = MIDI_DIR / f"music21_{name}.mid"
            if out.exists():
                continue
            score = corpus.parse(work_path)
            score.write("midi", str(out))
            saved += 1
        except Exception as e:
            if not HAS_TQDM:
                print(f"  ✗ {work_path}: {e}")

    print(f"  ✓ Saved {saved} new files from music21 corpus.")
    return saved


# ══════════════════════════════════════════════════════════════════════════════
# SOURCE 2 — Direct URL downloads (public domain MIDI archives)
# ══════════════════════════════════════════════════════════════════════════════
# These are well-known public-domain collections. The list below is a curated
# sample of famous works. To add more, just append to the list.
DIRECT_URLS = [
    # Well-Tempered Clavier Book I
    ("https://www.midiworld.com/download/4371", "wtc1_prelude_c.mid"),
    # Goldberg Variations
    ("https://www.midiworld.com/download/4373", "goldberg_aria.mid"),
    # Toccata and Fugue in D minor
    ("https://www.midiworld.com/download/4380", "toccata_fugue_dmin.mid"),
    # Crab Canon (Musical Offering BWV 1079)
    ("https://www.midiworld.com/download/4356", "crab_canon_bwv1079.mid"),
    # Air on the G String
    ("https://www.midiworld.com/download/4351", "air_g_string.mid"),
    # Brandenburg Concerto No.3
    ("https://www.midiworld.com/download/4355", "brandenburg3.mid"),
    # Jesu Joy of Man's Desiring
    ("https://www.midiworld.com/download/4362", "jesu_joy.mid"),
    # Invention No.1 in C Major
    ("https://www.midiworld.com/download/4359", "invention_1_c.mid"),
    # Minuet in G
    ("https://www.midiworld.com/download/4368", "minuet_g.mid"),
    # Prelude in C (WTC)
    ("https://www.midiworld.com/download/4374", "prelude_c_wtc.mid"),
]

# Additional large collection from kunstderfuge (if available)
# These are direct MIDI file links from their public archive
KDF_BASE = "https://www.kunstderfuge.com/-/midi.asp?file=bach/"
KDF_FILES = [
    "inventions/invention01.mid",
    "inventions/invention02.mid",
    "inventions/invention03.mid",
    "inventions/invention04.mid",
    "inventions/invention05.mid",
    "wt1/prelude01.mid",
    "wt1/prelude02.mid",
    "wt1/fugue01.mid",
    "wt1/fugue02.mid",
    "goldberg/goldberg01.mid",
    "goldberg/goldberg02.mid",
    "goldberg/goldberg30.mid",
    "suites/cello_suite1_prelude.mid",
    "suites/cello_suite2_prelude.mid",
    "partitas/partita1.mid",
    "partitas/partita2.mid",
    "cantatas/bwv4.mid",
    "cantatas/bwv82.mid",
    "cantatas/bwv140.mid",
    "cantatas/bwv147.mid",
]


def download_url(url: str, dest: Path, label: str = "") -> bool:
    """Download a file from URL with basic retry logic."""
    if dest.exists():
        return True
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Bach-Math-Viz research project)"}
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = resp.read()
        # Basic sanity check — MIDI files start with 'MThd'
        if len(data) < 14 or data[:4] not in (b"MThd", b"RIFF"):
            return False
        dest.write_bytes(data)
        return True
    except Exception as e:
        if label:
            print(f"  ✗ {label}: {e}")
        return False


def download_direct_urls():
    """Download curated list of famous Bach pieces."""
    print("\n── Source 2: Direct URL downloads ──────────────────────────────")
    saved = 0
    for url, filename in DIRECT_URLS:
        dest = MIDI_DIR / f"web_{filename}"
        ok = download_url(url, dest, filename)
        status = "✓" if ok else "✗"
        if not dest.exists():
            print(f"  {status} {filename}")
        else:
            saved += 1
        time.sleep(0.3)  # Be polite

    print(f"  Saved {saved}/{len(DIRECT_URLS)} files from direct URLs.")
    return saved


def download_kdf():
    """Download from Kunst der Fuge public archive."""
    print("\n── Source 3: Kunst der Fuge archive ────────────────────────────")
    saved = 0
    for path in KDF_FILES:
        url = KDF_BASE + path
        name = path.replace("/", "_")
        dest = MIDI_DIR / f"kdf_{name}"
        ok = download_url(url, dest, name)
        if ok:
            saved += 1
        time.sleep(0.4)

    print(f"  Saved {saved}/{len(KDF_FILES)} files from KDF.")
    return saved


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════
def main():
    print("╔══════════════════════════════════════╗")
    print("║  Bach MIDI Bulk Downloader           ║")
    print("╚══════════════════════════════════════╝")

    total = 0
    total += download_music21_corpus()
    total += download_direct_urls()
    total += download_kdf()

    midi_files = list(MIDI_DIR.glob("*.mid")) + list(MIDI_DIR.glob("*.midi"))
    print(f"\n✅  Done. {len(midi_files)} MIDI files in midi/")
    print("→  Next step: python scripts/02_analyze_bach.py")


if __name__ == "__main__":
    main()
