"""Busca de amp+ganho com 'amps' simulados (saturacao + filtro de tom conhecidos). Sem hardware.
Mede: so espectro x espectro+caracter, quando a frase da referencia e diferente da do DI."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); sys.dont_write_bytecode = True
import reamp as R
sr = R.RATE
def play(sec, seed):
    r = np.random.default_rng(seed); x = np.zeros(sec * sr); t = 0.
    while t < sec - 1.3:
        n = int(1.2 * sr); k = np.arange(n) / sr; f = r.choice([82, 110, 147, 196, 247, 330])
        x[int(t * sr):int(t * sr) + n] += sum(np.sin(2 * np.pi * f * h * k + r.uniform(0, 6)) / h**1.3 for h in range(1, 25)) * np.exp(-3 * k) * r.uniform(.4, 1); t += r.choice([.25, .4, .6])
    return x / np.abs(x).max() * .3
def amp(x, kind, gain):
    pre = {"brilhante": (1.0, 2200), "medio": (.6, 1200), "escuro": (.3, 700)}[kind]
    f = np.fft.rfftfreq(len(x), 1 / sr); X = np.fft.rfft(x) * (pre[0] + (f / pre[1]) / (1 + f / pre[1]))
    y = np.tanh(np.fft.irfft(X, len(x)) * 10**(gain / 20)); return y / np.abs(y).max() * .5
kinds, gains = ["brilhante", "medio", "escuro"], [6, 18, 30]
ms = np.tile(R.multisine(), 12); base = R.periodic_db(ms)
def cabf(seed):
    r = np.random.default_rng(seed); pts = np.cumsum(r.normal(0, 3, 12)); f0 = np.geomspace(60, 9000, 12); lp = r.uniform(3500, 6500)
    return lambda f: 10**(np.interp(np.log(np.maximum(f, 1)), np.log(f0), pts - pts.mean()) / 20) / (1 + (f / lp)**4)
H = [cabf(s) for s in range(12)]
filt = lambda x, h: np.fft.irfft(np.fft.rfft(x) * h(np.fft.rfftfreq(len(x), 1 / sr)), len(x))
cabs = [{"category": "CAB", "model": f"c{i}", "label": f"c{i}", "db": list(R.periodic_db(filt(ms, h)[R.N:-R.N]) - base)} for i, h in enumerate(H)]
ok_s = ok_t = ok_g = 0; n = 0
for kt in kinds:
    for gt_ in gains:
        n += 1
        ref = filt(amp(play(20, n), kt, gt_), H[n % 12])                 # gravacao: outra frase
        di = play(6, 100 + n)                                             # seu DI
        res = []
        for k in kinds:
            for g in gains:
                out = amp(di, k, g); s = R.score(R.ltas(ref, sr), R.character(ref, sr), out, cabs); res.append((s["with_eq"], s["total"], k, g))
        bs = min(res)[2:]; bt = min(res, key=lambda r: r[1])[2:]
        ok_s += bs == (kt, gt_); ok_t += bt == (kt, gt_); ok_g += bt[1] == gt_
print(f"de {n} casos: so espectro acerta amp+ganho {ok_s}; espectro+caracter acerta {ok_t} (ganho certo em {ok_g})")
