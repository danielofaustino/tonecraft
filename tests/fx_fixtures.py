"""Sinais sinteticos para validar efeitos: notas com fim conhecido, reverb com RT60 conhecido, ruido de high gain."""
import numpy as np

SR = 44100


def notes(sec=20, seed=3, sr=SR):
    rng = np.random.default_rng(seed); x = np.zeros(int(sec * sr)); t = .2
    while t < sec - 1.5:
        n = int(rng.uniform(.3, .6) * sr); k = np.arange(n) / sr; f = rng.choice([110, 147, 196, 247, 330])
        note = sum(np.sin(2 * np.pi * f * h * k) / h for h in range(1, 12)) * np.exp(-4 * k)
        note[-int(.02 * sr):] *= np.linspace(1, 0, int(.02 * sr))          # nota abafada no fim
        i = int(t * sr); x[i:i + n] += note; t += n / sr + rng.uniform(.6, 1.2)
    return x


def reverb(x, rt, mix=.5, seed=5, sr=SR):
    """Reverb sintetico: ruido com decaimento exponencial de RT60 conhecido (convolucao por FFT)."""
    rng = np.random.default_rng(seed); L = int(rt * 1.5 * sr)
    ir = rng.normal(0, 1, L) * np.exp(-6.91 * np.arange(L) / sr / rt); ir /= np.sqrt((ir**2).sum())
    n = 1 << int(np.ceil(np.log2(len(x) + L)))
    wet = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)[:len(x)]
    return x + mix * wet


def norm(x): return x / np.abs(x).max()
