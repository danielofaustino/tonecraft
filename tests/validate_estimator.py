"""Valida o estimador de timbre com guitarra sintetica (Karplus-Strong) de ganho e delay conhecidos.
Uso: ../.venv/bin/python validate_estimator.py   (nao toca na pedaleira)"""
import importlib.machinery, importlib.util, sys
from pathlib import Path
import numpy as np

p = Path(__file__).resolve().parent.parent / "guitartone"
ld = importlib.machinery.SourceFileLoader("guitartone", str(p))
gt = importlib.util.module_from_spec(importlib.util.spec_from_loader("guitartone", ld)); ld.exec_module(gt)
SR = 44100
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 1)


def pluck(f, d):
    n, N = int(d * SR), int(SR / f)
    b, y = rng.uniform(-1, 1, N), np.empty(n)
    for i in range(n):
        y[i] = b[i % N]; b[i % N] = .498 * (b[i % N] + b[(i + 1) % N])
    return y


def performance():
    x, t = np.zeros(SR * 24), 0.0
    while t < 22:
        n = pluck(rng.choice([110, 130.8, 146.8, 164.8, 196, 220, 261.6, 293.7]), 1.2)
        i = int(t * SR); x[i:i + len(n)] += n[:len(x) - i] * rng.uniform(.4, 1); t += rng.choice([.25, .37, .5, .75])
    return x / np.abs(x).max()


def cab(y):
    f = np.fft.rfftfreq(len(y), 1 / SR)
    return np.fft.irfft(np.fft.rfft(y) / (1 + (f / 4500)**6) * (f**2 / (f**2 + 80**2)), len(y))


x = performance()
for name, g in (("clean", .5), ("crunch", 5), ("drive", 20), ("high", 150)):
    y = cab(np.tanh(g * x))
    for dl in (0, 250, 380, 520):
        z = y.copy()
        for r in range(1, 4) if dl else ():
            k = int(dl * SR / 1000) * r; z[k:] += y[:-k] * .35**r
        a = gt.analyze(np.stack([z, z]))
        print(f"real {name:7s}/{dl:3d}ms -> {a['gain']:7s} score={a['gain_score']:.2f} crest={a['crest_db']} harm={a['harmonics_db']} "
              f"spread={a['level_spread_db']} delay={a['delay_ms']} (forca {a['delay_strength']})")
