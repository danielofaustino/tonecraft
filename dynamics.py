"""Gate, compressor e limiter automaticos: quando entram, onde ficam e com que ajuste. Funcoes puras (testaveis sem pedaleira).

Regras (pedido do Daniel, 2026-12-03):
- gate em crunch/drive: limiar alguns dB acima do ruido do SEU sinal seco (USB 7), sem cortar sustain nem cauda;
- compressor so quando a gravacao e mais comprimida do que o amp explica (limpo/funk com pouca crista); em drive, nao;
- limiter so no fim e so se pedido: nunca molda o timbre;
- no aperto de DSP, a ordem de prioridade e gate > EQ > compressor > modulacao.
"""
import json
from pathlib import Path

import numpy as np

import pedal

GATE_MARGIN_DB = 8.0        # limiar = ruido + isto
GATE_BELOW_PLAY_DB = 30.0   # e nunca mais alto que (nivel tocando - isto): protege o fim das notas
GATE_MODEL = {"crunch": "Smooth Gate", "drive": "AI Gate"}     # crunch: fecha suave; drive: rastreia rapido
DROP_ORDER = ("MOD", "COMP", "RVB", "EQ", "DLY", "GATE", "DRV")  # quem sai primeiro quando o DSP nao cabe


def frame_db(x, sr, ms=20):
    h = max(int(sr * ms / 1000), 1)
    f = x[:len(x) // h * h].reshape(-1, h)
    return 20 * np.log10(np.sqrt((f**2).mean(1)) + 1e-12)


def noise_and_play(dry, sr):
    """(ruido, nivel tocando) em dBFS do sinal seco: 5o e 95o percentis do nivel em janelas de 20 ms."""
    d = frame_db(np.asarray(dry, float), sr)
    return round(float(np.percentile(d, 5)), 1), round(float(np.percentile(d, 95)), 1)


def gate_threshold_db(noise_db, play_db):
    """Alguns dB acima do ruido, mas bem abaixo do nivel tocando (sem picotar sustain)."""
    return round(min(noise_db + GATE_MARGIN_DB, play_db - GATE_BELOW_PLAY_DB), 1)


def gate_knob(model, threshold_db):
    """dB -> knob Threshold (0-100) pela calibracao medida (pedal.json["gate_cal"][modelo] = [[knob, dB], ...]).
    Sem calibracao: None (fica o padrao de fabrica e a confianca baixa)."""
    cal = pedal.local().get("gate_cal", {}).get(model)
    if not cal or len(cal) < 2: return None
    k, d = np.array(sorted(cal, key=lambda c: c[1])).T
    return float(np.clip(round(np.interp(threshold_db, d, k)), 0, 100))


def latest_dry(takes_dir, rate=48000, channels=10, ch=6):
    """Sinal seco (USB 7) do take mais recente, para medir o ruido. None se nao houver take."""
    takes = sorted(Path(takes_dir).glob("*/audio.f32")) if Path(takes_dir).exists() else []
    if not takes: return None, None
    raw = np.fromfile(takes[-1], "<f4")
    if len(raw) < channels * rate: return None, None
    return raw[:len(raw) // channels * channels].reshape(-1, channels)[:, ch], takes[-1].parent.name


def gate_plan(gain_class, noise):
    """Bloco de gate ou None. noise: {"floor_db", "play_db", "take"} ou None."""
    if gain_class not in ("crunch", "drive"): return None
    model = GATE_MODEL[gain_class]
    if noise:
        thr = gate_threshold_db(noise["floor_db"], noise["play_db"])
        k = gate_knob(model, thr)
        why = f"gate: ganho {gain_class}, ruido do seu sinal seco {noise['floor_db']} dBFS (take {noise['take']}), limiar ~{thr} dBFS"
        if k is None: why += "; knob no padrao (sem calibracao: rode `guitartone gate-cal`)"
        return {"model": model, "knobs": {} if k is None else {"Threshold": k}, "why": why, "confidence": .6 if k is not None else .3, "role": "GATE"}
    return {"model": model, "knobs": {}, "why": f"gate: ganho {gain_class} (sem take para medir o ruido: knob no padrao)", "confidence": .2, "role": "GATE"}


def comp_plan(gain_class, crest_db, spread_db):
    """Compressor so em limpo quando a gravacao e mais 'achatada' que um amp limpo explica."""
    if gain_class != "clean" or crest_db >= 9.0 or spread_db >= 6.0: return None
    sustain = float(np.clip(round((10.5 - crest_db) * 15), 10, 70))
    conf = round(float(np.clip((9.0 - crest_db) / 3, 0, 1) * .5), 2)
    return {"model": "Blue Sustainer", "knobs": {"Sustain": sustain}, "role": "COMP", "confidence": conf,
            "why": f"compressor: limpo com crista {crest_db} dB e variacao {spread_db} dB (gravacao comprimida)"}


def limiter_plan():
    return {"model": "Limiter", "knobs": {"Threshold": -1.0}, "role": "LIMIT", "confidence": None,
            "why": "limiter no fim: so seguranca de nivel (pedido)"}


def role(b):
    if b.get("role"): return b["role"]
    return {"DYN": "GATE"}.get(b["category"], b["category"])


def fit_budget(blocks, budget=pedal.DSP_BUDGET):
    """Como pedal.fit_budget, mas pela prioridade de papel (gate > EQ > compressor > modulacao)."""
    blocks, dropped = list(blocks), []
    for r in DROP_ORDER:
        while not pedal.dsp_estimate(blocks, budget)["fits"]:
            i = next((i for i in range(len(blocks) - 1, -1, -1) if role(blocks[i]) == r), None)
            if i is None: break
            dropped.append(blocks.pop(i))
    return blocks, dropped


# ---------- simulacao (testes) ----------
def simulate_gate(x, sr, threshold_db, attack_ms=1.0, release_ms=80.0, hold_ms=50.0, floor_db=-80.0):
    """Gate ideal com detector de pico, hold e release (so para validar a regra do limiar)."""
    x = np.asarray(x, float)
    w = max(int(sr * .01), 1)          # detector RMS de 10 ms (o mesmo tipo de nivel usado para medir o ruido)
    det = np.sqrt(np.convolve(x**2, np.ones(w) / w, "same"))
    openg = 20 * np.log10(det + 1e-12) > threshold_db
    hold = int(hold_ms * sr / 1000); last = -hold - 1
    g = np.empty_like(x); cur = 10**(floor_db / 20)
    up, down = 1 - np.exp(-1 / (sr * attack_ms / 1000)), 1 - np.exp(-1 / (sr * release_ms / 1000))
    lo = 10**(floor_db / 20)
    for i in range(len(x)):
        if openg[i]: last = i
        tgt = 1.0 if i - last <= hold else lo
        cur += (tgt - cur) * (up if tgt > cur else down); g[i] = cur
    return x * g


def decay_time(x, sr, drop_db=40.0):
    """Tempo do pico ate cair drop_db (em janelas de 5 ms)."""
    d = frame_db(x, sr, 5); i = int(np.argmax(d))
    k = np.where(d[i:] < d[i] - drop_db)[0]
    return (k[0] if len(k) else len(d) - i) * .005
