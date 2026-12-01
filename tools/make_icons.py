#!/usr/bin/env python3
"""Ikon grid 64 x 64 tiap karakter, dipotong dari gambar dasar canonical (aturan seni 2):
kepala dan bahu, tanpa perbesaran, jadi palet dan ukuran pikselnya sama dengan sprite.

Contoh:
  python tools/make_icons.py
"""
import os
import shutil

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
# Titik tengah potongan di kanvas 160 x 160: sekitar dagu, supaya kepala dan bahu masuk.
CENTERS = {"emak-emak": (80, 72), "abang-ojol": (80, 62)}
SIZE = 64


def main():
    for name, (cx, cy) in CENTERS.items():
        base = Image.open(os.path.join(ROOT, "art", "characters", name, f"indofight_char_{name}_base.png")).convert("RGBA")
        half = SIZE // 2
        icon = base.crop((cx - half, cy - half, cx + half, cy + half))
        out = os.path.join(ROOT, "art", "characters", name, f"indofight_char_{name}_icon.png")
        icon.save(out)
        shutil.copy(out, os.path.join(ROOT, "game", "characters", name, "icon.png"))
        print(f"  {name}: {os.path.relpath(out, ROOT)}")


if __name__ == "__main__":
    main()
