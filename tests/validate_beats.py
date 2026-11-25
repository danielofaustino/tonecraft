"""Valida o detector com 'musica' sintetica de batidas conhecidas, andamento fixo e variavel (ao vivo). Nao usa hardware."""
import sys, tempfile, subprocess
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); sys.dont_write_bytecode = True
import beats as B
sr = 44100
def song(bpm0, bpm1, sec, intro, seed):
    r = np.random.default_rng(seed); x = r.normal(0, .02, sec * sr); t, times = intro, []
    while t < sec - 1:
        times.append(t); bpm = bpm0 + (bpm1 - bpm0) * t / sec
        n = int(.25 * sr); k = np.arange(n) / sr; i = int(t * sr); k2 = len(times) % 2
        hit = (np.sin(2 * np.pi * 60 * k) if k2 else r.normal(0, .6, n)) * np.exp(-k * (25 if k2 else 40))
        x[i:i + n] += hit[:len(x) - i] * r.uniform(.7, 1)
        for h in (.5,):                                  # contratempo mais fraco (chimbal)
            j = int((t + 60 / bpm * h) * sr)
            if j + 2000 < len(x): x[j:j + 2000] += r.normal(0, .15, 2000) * np.exp(-np.arange(2000) / 300)
        t += 60 / bpm
    # um "acorde" sustentado por cima, para nao ser so bateria
    tt = np.arange(len(x)) / sr; x += .1 * np.sin(2 * np.pi * 220 * tt) * (1 + np.sin(2 * np.pi * .25 * tt))
    return x / np.abs(x).max() * .8, np.array(times)
def f1(det, ref, tol=.07):
    hit = sum(np.min(np.abs(det - r)) < tol for r in ref if len(det)); p = hit / max(len(det), 1); q = hit / len(ref)
    return 2 * p * q / max(p + q, 1e-9)
for name, a, b, intro in (("fixo 92", 92, 92, 1.3), ("fixo 140", 140, 140, 0.4), ("ao vivo 88->96", 88, 96, 2.0), ("ao vivo 120->112", 120, 112, .7), ("lento 68", 68, 68, 1.0)):
    x, ref = song(a, b, 60, intro, hash(name) % 1000)
    with tempfile.NamedTemporaryFile(suffix=".wav") as f:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", f.name], input=x.astype("<f4").tobytes(), check=True)
        r = B.analyze(f.name); rt = B.analyze(f.name, prior=round(a * 1.03))     # tap 3% impreciso
    d = np.array(rt["beats"]); print(f"{'':17s}    com tap de {round(a*1.03)}: {rt['bpm']:6.1f} BPM  F1={f1(d, ref):.2f}  1a batida {d[0]:.2f}s")
    d = np.array(r["beats"]); print(f"{name:17s} -> {r['bpm']:6.1f} BPM (varia {r['variation']}%, {r['min_bpm']}-{r['max_bpm']})  acerto das batidas F1={f1(d, ref):.2f}  1a batida {d[0]:.2f}s (real {ref[0]:.2f})")
