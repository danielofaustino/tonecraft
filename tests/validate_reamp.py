"""Valida a matematica do reamp com uma pedaleira simulada: caixa conhecida -> o ranking tem de acha-la. Nao toca no hardware."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); sys.dont_write_bytecode = True
import reamp as R
sr, rng = R.RATE, np.random.default_rng(2)
def cabf(seed):
    r = np.random.default_rng(seed); pts = np.cumsum(r.normal(0, 3, 12)); pts -= pts.mean()
    f0 = np.geomspace(60, 9000, 12); lp = r.uniform(3500, 6500)
    return lambda f: 10**(np.interp(np.log(np.maximum(f, 1)), np.log(f0), pts) / 20) / (1 + (f / lp)**4)
def filt(x, h): return np.fft.irfft(np.fft.rfft(x) * h(np.fft.rfftfreq(len(x), 1 / sr)), len(x))
def play(sec, seed):
    r = np.random.default_rng(seed); x = np.zeros(sec * sr); t = 0.
    while t < sec - 1.3:
        n = int(1.2 * sr); k = np.arange(n) / sr; f = r.choice([110, 131, 147, 165, 196, 220, 262, 294, 330])
        x[int(t * sr):int(t * sr) + n] += sum(np.sin(2 * np.pi * f * h * k + r.uniform(0, 6)) / h for h in range(1, 30)) * np.exp(-2.5 * k); t += r.choice([.25, .4, .6])
    return np.tanh(4 * x / np.abs(x).max())
H = [cabf(s) for s in range(40)]
ms = np.tile(R.multisine(), 12); base = R.periodic_db(ms)
cabs = [{"category": "CAB" if i < 20 else "IR", "model": f"m{i}", "label": f"m{i}", "db": list(R.periodic_db(filt(ms, h)[R.N:-R.N]) - base)} for i, h in enumerate(H)]
true = np.array([20 * np.log10(np.abs(H[5](g))) for g in R.GRID]); err = np.array(cabs[5]["db"]) - true
print("erro da resposta medida (dB rms, faixa usada):", round(float(np.std(err[R.USE])), 2))
hit = top3 = 0
for k in range(40):
    r = R.rank(R.ltas(filt(play(20, 100 + k), H[k]), sr), R.ltas(play(20, 500 + k), sr), cabs)     # outra frase, mesma caixa
    o = [x["model"] for x in sorted(r, key=lambda x: x["raw"])].index(f"m{k}"); hit += o == 0; top3 += o < 3
print(f"frases DIFERENTES: caixa certa em 1o {hit}/40, entre as 3 {top3}/40")
ref = R.ltas(filt(play(20, 1), H[3]), sr); got = R.ltas(play(20, 1), sr) + np.array(cabs[9]["db"]); g = R.fit_eq(ref, got)
print("EQ: distancia", round(R.dist(ref, got), 2), "->", round(R.dist(ref, got + R.eq_basis() @ g), 2), "ganhos", list(g))
print("repetibilidade entre frases:", [round(R.dist(R.ltas(play(20, a), sr), R.ltas(play(20, a + 50), sr)), 2) for a in (1, 2, 3)])
