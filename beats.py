"""Andamento e batidas de uma musica (detector de ataques + programacao dinamica, como Ellis 2007).

Segue o tempo real da musica: em gravacao ao vivo a banda acelera e desacelera, e um metronomo fixo desencontra.
"""
import json, subprocess
from pathlib import Path

import numpy as np

SR, HOP, NFFT = 22050, 256, 2048
FPS = SR / HOP


def load(path, seconds=None):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    if seconds: cmd[3:3] = ["-t", str(seconds)]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, "<f4")


def onsets(x):
    """Forca de ataque por quadro: aumento do espectro (em log), so o que sobe. Quadro i = instante i*HOP/SR."""
    x = np.concatenate([np.zeros(NFFT // 2, "f4"), x.astype("f4")])      # centraliza a janela no instante do quadro
    n = 1 + (len(x) - NFFT) // HOP
    if n < 50: raise ValueError("audio curto demais")
    w, top = np.hanning(NFFT).astype("f4"), int(8000 / (SR / NFFT))
    S = np.empty((n, top), "f4")
    for i in range(0, n, 2048):                      # em blocos: musica longa nao estoura a memoria
        idx = np.arange(i, min(i + 2048, n))[:, None] * HOP + np.arange(NFFT)
        S[i:i + len(idx)] = np.log1p(1000 * np.abs(np.fft.rfft(x[idx] * w, axis=1))[:, :top])
    env = np.concatenate([[0], np.maximum(np.diff(S, axis=0), 0).sum(1)])
    k = int(FPS)                                      # tira a tendencia lenta (1 s)
    env = np.maximum(env - np.convolve(env, np.ones(k) / k, "same"), 0)
    return env / (env.std() + 1e-9)


def tempo(env, prior=None):
    """BPM pela autocorrelacao com preferencia por ~110 BPM (ou pelo tap, se houver)."""
    n = min(len(env), int(FPS * 90))
    best = None
    for s in range(0, max(len(env) - n, 0) + 1, max(n // 2, 1)):     # media de trechos longos
        e = env[s:s + n] - env[s:s + n].mean()
        ac = np.fft.irfft(np.abs(np.fft.rfft(e, 2 * n))**2)[:int(FPS * 2)]
        best = ac if best is None else best + ac
    lags = np.arange(len(best)) / FPS
    bpm = np.where(lags > 0, 60 / np.maximum(lags, 1e-9), 0)
    center, width = (prior, .15) if prior else (110.0, .9)
    weight = np.exp(-.5 * (np.log2(np.maximum(bpm, 1) / center) / width)**2) * ((bpm >= 50) & (bpm <= 220))
    harm = best.copy()                                # periodo de verdade tambem se repete em 2x e 3x
    for m, g in ((2, .5), (3, .25)):
        idx = np.arange(len(best)) * m; ok = idx < len(best); harm[ok] += g * best[idx[ok]]
    i = int(np.argmax(harm * weight))
    if 1 <= i < len(best) - 1:                        # interpola o pico
        a, b, c = best[i - 1:i + 2]; i = i + .5 * (a - c) / (a - 2 * b + c)
    return 60 * FPS / i


def track(env, bpm, tight=100.0):
    """Batidas por programacao dinamica: ataques fortes, com intervalo perto do periodo."""
    p = 60 * FPS / bpm
    n = len(env); score = env.astype(float).copy(); back = -np.ones(n, int)
    lo, hi = int(round(p / 2)), int(round(2 * p))
    off = np.arange(-hi, -lo + 1)
    pen = -tight * np.log(-off / p)**2
    for t in range(hi, n):
        c = score[t + off] + pen
        j = int(np.argmax(c)); score[t] += c[j]; back[t] = t + off[j]
    t = int(np.argmax(score[-int(p):])) + n - int(p)
    out = [t]
    while back[out[-1]] >= 0: out.append(back[out[-1]])
    b = np.array(out[::-1]) / FPS
    first = env[(b * FPS).astype(int)]               # descarta batidas no silencio do comeco
    keep = np.argmax(first > .5) if (first > .5).any() else 0
    return b[keep:]


def analyze(path, prior=None):
    x = load(path); env = onsets(x)
    bpm = tempo(env, prior)
    b = track(env, bpm)
    ibi = np.diff(b)
    if len(ibi) < 8: raise ValueError("batidas demais pouco claras nesta musica")
    loc = 60 / np.convolve(ibi, np.ones(8) / 8, "valid")       # andamento local em 8 batidas
    return {"bpm": round(float(60 / np.median(ibi)), 1), "beats": [round(float(v), 4) for v in b],
            "min_bpm": round(float(loc.min()), 1), "max_bpm": round(float(loc.max()), 1),
            "variation": round(float((loc.max() - loc.min()) / np.median(loc) * 100), 1), "prior": prior,
            "alternatives": [round(float(60 / np.median(ibi)) * f, 1) for f in (.5, 2)]}


# ---------- eco em notas ----------
NOTES = {"1/2": 2.0, "1/4.": 1.5, "1/4": 1.0, "1/4T": 2 / 3, "1/8.": .75, "1/8": .5, "1/8T": 1 / 3, "1/16.": .375, "1/16": .25}   # em batidas


def note_ms(note, bpm):
    return 60000 / bpm * NOTES[note]


def nearest_note(ms, bpm, tol=.06):
    """Figura mais perto de um eco em ms: {"note", "ms", "off_pct"}, ou None se nenhuma fica a menos de `tol`."""
    if not ms or not bpm: return None
    n = min(NOTES, key=lambda k: abs(np.log(ms / note_ms(k, bpm))))
    off = ms / note_ms(n, bpm) - 1
    return None if abs(off) > tol else {"note": n, "ms": round(note_ms(n, bpm), 1), "off_pct": round(100 * float(off), 1)}


def cached(path, prior=None):
    c = Path(path).with_suffix(".beats.json")
    try:
        d = json.loads(c.read_text())
        if d.get("prior") == prior and c.stat().st_mtime_ns >= Path(path).stat().st_mtime_ns: return d
    except (OSError, ValueError): pass
    d = analyze(path, prior); c.write_text(json.dumps(d)); return d
