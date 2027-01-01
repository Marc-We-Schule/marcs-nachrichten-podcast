#!/usr/bin/env python3
"""Wörter mit Zeitstempeln aus dem Podcast-Ton (faster-whisper, lokal). Aufruf: transkript.py AUDIO.m4a AUSGABE.json [modell]"""
import json, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel
audio, out = sys.argv[1], sys.argv[2]
m = WhisperModel(sys.argv[3] if len(sys.argv) > 3 else "small", device="cpu", compute_type="int8")
# Der Filter füllt winzige Zeitlücken an den Kapitelgrenzen mit Stille (siehe LUECKEN in video.py)
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", audio, "-af", "aresample=async=1:min_hard_comp=0.01:first_pts=0", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
seg, info = m.transcribe(x, language="de", word_timestamps=True, beam_size=1, condition_on_previous_text=False)
w = []
for s in seg:
    for x in s.words: w.append({"w": x.word.strip(), "s": round(x.start, 2), "e": round(x.end, 2)})
    print(round(s.end), flush=True)
json.dump(w, open(out, "w", encoding="utf-8"), ensure_ascii=False)
print("fertig", len(w), "Wörter")
