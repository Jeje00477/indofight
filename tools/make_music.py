#!/usr/bin/env python3
"""Susun musik orisinal IndoFight dari nol dengan sintesis (tanpa sampel, tanpa lagu orang lain).

Brief dari audio/audio-list.md:
  menu   Main Menu: megah, mengundang, gong dan synth, nuansa gamelan.
  gang   Gang Sempit: dangdut koplo elektronik, suasana kondangan prasmanan.
Tiap lagu dibuat supaya bisa diputar berulang: panjangnya pas sejumlah birama dan
ekor bunyi di akhir dililit ke awal, jadi tidak ada jeda saat diulang.

Contoh:
  python tools/make_music.py            (kedua lagu ke audio/music/ dan game/audio/)
"""
import os
import shutil
import sys
import wave

import numpy as np
from scipy.signal import lfilter

SR = 32000
NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}
rng = np.random.default_rng(7)


def hz(name):
    """'A4' atau 'G#3' -> frekuensi."""
    return 440.0 * 2 ** ((NOTE[name[:-1]] + 12 * (int(name[-1]) + 1) - 69) / 12)


def env(n, attack=0.005, decay=0.2, sustain=0.0, release=0.02):
    t = np.arange(n) / SR
    e = np.where(t < attack, t / max(attack, 1e-4), sustain + (1 - sustain) * np.exp(-(t - attack) / max(decay, 1e-4)))
    r = int(release * SR)
    if r and n > r:
        e[-r:] *= np.linspace(1, 0, r)
    return e


def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    return lfilter([1 - a], [1, -a], x)


def highpass(x, cutoff):
    return x - lowpass(x, cutoff)


# --- Instrumen -----------------------------------------------------------------------

def kendang_dhut(dur=0.22):
    """Kendang bas: pukulan telapak dengan nada turun."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 95 + 110 * np.exp(-t * 28)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.09) * 1.1


def kendang_tak(dur=0.09):
    """Kendang tak: tepukan kering di tepi kulit."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * 420 * t) * 0.5 + np.sin(2 * np.pi * 690 * t) * 0.3
    noise = highpass(rng.uniform(-1, 1, n), 1500) * 0.8
    return (tone + noise) * env(n, 0.001, 0.025)


def kendang_tung(dur=0.16):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 210 + 60 * np.exp(-t * 40)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.06) * 0.8


def tambourine(dur=0.08):
    n = int(dur * SR)
    return highpass(rng.uniform(-1, 1, n), 6000) * env(n, 0.001, 0.02) * 0.5


def kick(dur=0.3):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 48 + 120 * np.exp(-t * 35)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.12) * 1.2


def bass(freq, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    saw = 2 * ((t * freq) % 1) - 1
    return lowpass(saw, 380) * env(n, 0.004, 0.18, 0.55, 0.03) * 0.9


def organ(freq, dur, bright=1.0):
    """Organ tunggal: campuran pulsa dan gergaji dengan vibrato, khas panggung kondangan."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.6 * t) * np.clip(t * 4, 0, 1)
    phase = np.cumsum(freq * vib) / SR
    pulse = np.where((phase % 1) < 0.35, 1.0, -1.0)
    saw = 2 * (phase % 1) - 1
    x = lowpass(0.55 * pulse + 0.45 * saw, 1800 * bright)
    return x * env(n, 0.01, 0.4, 0.7, 0.04) * 0.45


def suling(freq, dur):
    """Suling bambu: sinus lembut, sedikit harmoni kedua, napas, dan vibrato lambat."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    vib = 1 + 0.009 * np.sin(2 * np.pi * 5.0 * t) * np.clip(t * 2.5, 0, 1)
    phase = np.cumsum(freq * vib) / SR
    tone = np.sin(2 * np.pi * phase) + 0.18 * np.sin(4 * np.pi * phase)
    breath = lowpass(highpass(rng.uniform(-1, 1, n), 1200), 5000) * 0.12
    return (tone + breath) * env(n, 0.05, 0.6, 0.75, 0.06) * 0.42


def saron(freq, dur):
    """Bilah gamelan: partial tak selaras yang meluruh."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 2.76 * t) * np.exp(-t * 6)
         + 0.15 * np.sin(2 * np.pi * freq * 5.4 * t) * np.exp(-t * 12))
    return x * env(n, 0.002, 0.7) * 0.5


def gong(dur=4.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * 68 * t) + 0.6 * np.sin(2 * np.pi * 69.3 * t)  # dengung "ombak"
         + 0.3 * np.sin(2 * np.pi * 136.5 * t) * np.exp(-t * 0.8) + 0.2 * np.sin(2 * np.pi * 203 * t) * np.exp(-t * 1.5))
    return x * env(n, 0.02, 1.6) * 0.9


def pad(freqs, dur):
    """Synth lebar untuk kesan megah: beberapa gergaji yang sedikit dilaras beda."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for f in freqs:
        for d in (-0.4, 0.0, 0.4):
            x += 2 * ((t * (f + d)) % 1) - 1
    x = lowpass(x / (len(freqs) * 3), 1100)
    return x * env(n, 0.35, 2.0, 0.8, 0.3) * 0.5


# --- Penyusun -----------------------------------------------------------------------

class Track:
    def __init__(self, bpm, bars):
        self.beat = 60.0 / bpm
        self.length = int(bars * 4 * self.beat * SR)
        self.buf = np.zeros(self.length + SR * 6)

    def put(self, sound, beat, gain=1.0):
        i = int(beat * self.beat * SR)
        self.buf[i:i + len(sound)] += sound * gain

    def render(self, path):
        x = self.buf[:self.length].copy()
        tail = self.buf[self.length:]
        x[:len(tail)] += tail  # ekor bunyi di akhir dililit ke awal, supaya pengulangan mulus
        x = np.tanh(x / (np.max(np.abs(x)) * 0.7 + 1e-9) * 1.2) * 0.85
        data = (x * 32767).astype("<i2")
        with wave.open(path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(data.tobytes())
        print(f"  {os.path.basename(path)}: {self.length / SR:.1f} detik")


def melody(track, inst, line, start_beat, step=0.5, gain=1.0):
    """line: daftar (nada atau None, panjang dalam step)."""
    b = start_beat
    for note, steps in line:
        if note:
            track.put(inst(hz(note), steps * step * track.beat * 1.05), b, gain)
        b += steps * step


def gang_sempit():
    """Dangdut koplo elektronik, A minor harmonik, 148 BPM, 32 birama."""
    t = Track(148, 32)
    prog = ["A", "A", "D", "A", "E", "E", "A", "A",   # A
            "D", "D", "A", "A", "F", "E", "A", "E",   # B
            "A", "A", "D", "A", "E", "E", "A", "A",   # A'
            "F", "G", "E", "A", "F", "G", "E", "E"]   # C (jembatan, menegang lalu kembali)
    minor = {"A": True, "D": True, "E": False, "F": False, "G": False}
    # Kendang koplo per birama, langkah 1/16: D dhut, T tak, U tung, . diam.
    koplo = "D..TD.T.D..TU.T."
    koplo_fill = "D.TTD.TTUUTTD.TT"
    for bar, root in enumerate(prog):
        pattern = koplo_fill if bar % 8 == 7 else koplo
        for k, ch in enumerate(pattern):
            beat = bar * 4 + k * 0.25
            if ch == "D":
                t.put(kendang_dhut(), beat)
            elif ch == "T":
                t.put(kendang_tak(), beat, 0.9)
            elif ch == "U":
                t.put(kendang_tung(), beat, 0.8)
        for k in range(8):
            t.put(tambourine(), bar * 4 + k * 0.5 + 0.25, 0.6)
        # Bagian B dan C diberi kick elektronik empat ketukan.
        if 8 <= bar < 16 or bar >= 24:
            for k in range(4):
                t.put(kick(), bar * 4 + k, 0.8)
        # Bas oktaf naik turun ala dangdut.
        low = hz(root + "2")
        for k in range(8):
            t.put(bass(low * (2 if k % 2 else 1), t.beat * 0.48), bar * 4 + k * 0.5)
        # Organ "cak": akor pendek di ketukan lemah.
        third = 3 if minor[root] else 4
        chord = [hz(root + "4") * 2 ** (s / 12) for s in (0, third, 7)]
        for k in (0.5, 1.5, 2.5, 3.5):
            for f in chord:
                t.put(organ(f, t.beat * 0.3, 0.8), bar * 4 + k, 0.35)
    # Melodi organ (A dan A'): dua frasa tanya-jawab.
    phrase_a = [("E5", 2), ("E5", 1), ("D5", 1), ("C5", 2), ("B4", 2), ("C5", 1), ("D5", 1), ("E5", 2), (None, 4),
                ("F5", 2), ("E5", 1), ("D5", 1), ("E5", 2), ("A4", 2), ("B4", 2), ("C5", 2), (None, 4),
                ("G#4", 2), ("A4", 1), ("B4", 1), ("C5", 2), ("B4", 2), ("A4", 1), ("G#4", 1), ("A4", 2), (None, 4),
                ("E5", 2), ("D5", 2), ("C5", 2), ("B4", 2), ("A4", 6), (None, 2)]
    for start in (0, 64):
        melody(t, organ, phrase_a, start)
    # Suling menjawab di bagian B.
    phrase_b = [("A5", 4), ("G#5", 2), ("F5", 2), ("E5", 6), (None, 2), ("D5", 2), ("E5", 2), ("F5", 2), ("E5", 2),
                ("C5", 6), (None, 2), ("F5", 3), ("E5", 1), ("D5", 2), ("C5", 2), ("B4", 4), ("G#4", 4),
                ("A4", 8), ("B4", 4), ("G#4", 4)]
    melody(t, suling, phrase_b, 32)
    # Jembatan: organ naik bertahap.
    phrase_c = [("A4", 2), ("C5", 2), ("F5", 4), ("B4", 2), ("D5", 2), ("G5", 4), ("G#4", 2), ("B4", 2), ("E5", 4),
                ("A4", 2), ("C5", 2), ("E5", 4), ("C5", 2), ("F5", 2), ("A5", 4), ("D5", 2), ("G5", 2), ("B5", 4),
                ("G#5", 4), ("E5", 4), ("B4", 4), ("G#4", 4)]
    melody(t, organ, phrase_c, 96, gain=1.1)
    return t


def menu():
    """Menu utama: gamelan dan synth, megah dan mengundang, 100 BPM, 16 birama."""
    t = Track(100, 16)
    chords = [["A3", "C4", "E4"], ["F3", "A3", "C4"], ["G3", "B3", "D4"], ["E3", "G#3", "B3"]]
    for bar in range(16):
        c = chords[(bar // 2) % 4]
        if bar % 2 == 0:
            t.put(pad([hz(n) for n in c], t.beat * 8), bar * 4, 0.9)
            t.put(bass(hz(c[0][:-1] + "2"), t.beat * 7.8), bar * 4, 0.7)
        if bar % 4 == 0:
            t.put(gong(), bar * 4, 0.9)
        # Kendang ringan.
        for k, ch in enumerate("D...T.D.D...T.TT" if bar % 4 == 3 else "D...T...D...T..."):
            if ch == "D":
                t.put(kendang_dhut(), bar * 4 + k * 0.25, 0.7)
            elif ch == "T":
                t.put(kendang_tak(), bar * 4 + k * 0.25, 0.5)
        if bar >= 8:
            for k in range(4):
                t.put(kick(), bar * 4 + k, 0.5)
    # Saron dan bonang: pola imbal berulang di tangga nada pentatonik.
    imbal = ["A4", "C5", "E5", "D5", "C5", "E5", "G5", "E5"]
    for i in range(16 * 8):
        t.put(saron(hz(imbal[i % 8]), t.beat * 1.2), i * 0.5, 0.45 if i % 2 else 0.6)
    lead = [("E5", 4), ("D5", 2), ("C5", 2), ("A4", 8), ("C5", 4), ("D5", 2), ("E5", 2), ("G5", 8),
            ("A5", 4), ("G5", 2), ("E5", 2), ("D5", 4), ("C5", 4), ("B4", 4), ("G#4", 4), ("A4", 8)]
    melody(t, suling, lead, 32, gain=1.1)
    return t


def main():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    out = os.path.join(root, "audio", "music")
    game = os.path.join(root, "game", "audio")
    os.makedirs(out, exist_ok=True)
    os.makedirs(game, exist_ok=True)
    for name, make in (("indofight_bgm_menu.wav", menu), ("indofight_bgm_gang.wav", gang_sempit)):
        path = os.path.join(out, name)
        make().render(path)
        shutil.copy(path, os.path.join(game, name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
