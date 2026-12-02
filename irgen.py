"""IR de caixa sob medida: resposta em magnitude (dB numa grade de frequencias) -> FIR de fase minima -> wav.

Padrao 44.1 kHz / 2048 amostras / 24 bit (o que a pedaleira roda e o que o upload pela USB manda); tudo configuravel,
porque os limites que o editor aceita nao sao publicados (ver docs/device.md e pedal.json).
"""
from pathlib import Path

import numpy as np

import pedal

SUBTYPE = {16: "PCM_16", 24: "PCM_24", 32: "FLOAT"}


def magnitude(grid, db, rate, nfft, lo_cut=70.0, hi_cut=7000.0):
    """dB na grade (log) -> ganho linear em nfft//2+1 bins. Fora da grade medida: cai 12 dB/oitava abaixo de lo_cut
    e 24 dB/oitava acima de hi_cut (como uma caixa de guitarra; o que a grade nao mediu nao e inventado)."""
    f = np.fft.rfftfreq(nfft, 1 / rate)
    lf = np.log(np.maximum(f, 1.0))
    d = np.interp(lf, np.log(grid), np.asarray(db, float), left=db[0], right=db[-1])
    d = d - 12 * np.log2(np.maximum(lo_cut / np.maximum(f, 1.0), 1.0)) - 24 * np.log2(np.maximum(f / hi_cut, 1.0))
    return 10 ** (d / 20)


def min_phase(mag, n):
    """Fase minima pelo cepstro real (sem atraso de pre-eco: a caixa responde na hora, como a de verdade)."""
    nfft = 2 * (len(mag) - 1)
    c = np.fft.irfft(np.log(np.maximum(mag, 1e-6)), nfft)
    w = np.zeros(nfft); w[0] = 1; w[1:nfft // 2] = 2; w[nfft // 2] = 1
    h = np.fft.irfft(np.exp(np.fft.rfft(c * w)), nfft)[:n]
    fade = max(n // 8, 1)
    h[-fade:] *= .5 * (1 + np.cos(np.linspace(0, np.pi, fade)))       # fim sem degrau
    return h


def make(grid, db, rate=None, samples=None, peak_db=-1.0):
    """IR normalizado no pico. rate/samples padrao: pedal.ir_defaults()."""
    cfg = pedal.ir_defaults()
    rate, samples = rate or cfg["rate"], samples or cfg["samples"]
    nfft = 1 << int(np.ceil(np.log2(max(samples * 4, 8192))))
    h = min_phase(magnitude(grid, db, rate, nfft), samples)
    return (h / (np.abs(h).max() + 1e-12) * 10 ** (peak_db / 20)).astype("f8")


def response_db(h, rate, grid):
    """Magnitude do IR na grade (para conferir o que saiu)."""
    nfft = 1 << 16
    f = np.fft.rfftfreq(nfft, 1 / rate)
    m = 20 * np.log10(np.abs(np.fft.rfft(h, nfft)) + 1e-12)
    return np.interp(grid, f, m)


def write(path, h, rate=None, bits=None):
    import soundfile as sf
    cfg = pedal.ir_defaults()
    rate, bits = rate or cfg["rate"], bits or cfg["bits"]
    if bits not in SUBTYPE: raise ValueError(f"bits {bits}: use 16, 24 ou 32")
    sf.write(str(path), h, rate, subtype=SUBTYPE[bits])
    return Path(path)


def samples24(h, n=2048):
    """Para o upload pela USB (ampero2.ir.ir_image): n inteiros de 24 bit com sinal, mono."""
    x = np.zeros(n); x[:min(n, len(h))] = h[:n]
    return [int(v) for v in np.clip(np.round(x * (2**23 - 1)), -2**23, 2**23 - 1)]


def convert(x, sr, rate=None, samples=None):
    """IR comprado (qualquer taxa/comprimento) -> taxa e comprimento da pedaleira: reamostra, corta com fade e normaliza.
    Devolve (h, fracao da energia mantida). Cortar em 2048 a 44.1k (46 ms) costuma manter >99.9% de um IR de caixa."""
    from math import gcd
    from scipy.signal import resample_poly
    cfg = pedal.ir_defaults()
    rate, samples = rate or cfg["rate"], samples or cfg["samples"]
    x = np.asarray(x, float)
    if x.ndim > 1: x = x.mean(1)
    if sr != rate:
        g = gcd(int(sr), int(rate)); x = resample_poly(x, rate // g, int(sr) // g)
    kept = float((x[:samples]**2).sum() / max((x**2).sum(), 1e-20))
    h = np.zeros(samples); h[:min(samples, len(x))] = x[:samples]
    if len(x) > samples:
        fade = max(samples // 16, 1)
        h[-fade:] *= .5 * (1 + np.cos(np.linspace(0, np.pi, fade)))
    return h / (np.abs(h).max() + 1e-12) * 10 ** (-1 / 20), kept


def cab_plus_residual(cab_db, residual_db, max_fix=9.0):
    """Caixa medida (cabs.json) + o que ainda faltava depois do EQ, limitado: a correcao nao vira um filtro maluco."""
    r = np.asarray(residual_db, float)
    r = np.convolve(np.pad(r - r.mean(), 2, "edge"), np.ones(5) / 5, "valid")     # ~5/6 de oitava: nao corrige nota por nota
    return np.asarray(cab_db, float) + np.clip(r, -max_fix, max_fix)
