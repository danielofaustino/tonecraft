"""Perfis de guitarra: captadores, chave, split, medicao do DI e efeito no plano de timbre.

A medicao (sinal seco, USB 7) vale mais que o nome do modelo: e a guitarra real, com as cordas e a mao de quem toca.
"""
import json, re
from pathlib import Path

import numpy as np

FILE = Path(__file__).resolve().parent / "guitars.json"
PICKS = ("ponte", "meio", "braco")
TYPES = ("nenhum", "single", "humbucker", "p90")
COMBOS = ("ponte", "ponte+meio", "meio", "meio+braco", "braco", "ponte+braco", "ponte+meio+braco")
TARGETS = ("", "single ponte", "single meio", "single braco", "single 2/4", "humbucker ponte", "humbucker braco", "p90")
BANDS = (125, 250, 500, 1000, 2000, 4000, 8000)
# saida tipica por tipo, so quando nao ha medicao (regra geral, dB)
TYPICAL = {"single": -4.0, "p90": -2.0, "humbucker": 0.0}
DEFAULT = {"name": "Minha guitarra", "pickups": {p: {"type": t, "model": ""} for p, t in zip(PICKS, ("humbucker", "single", "single"))},
           "positions": ["ponte", "ponte+meio", "meio", "meio+braco", "braco"], "split": "ponte", "split_control": "push-pull no tone",
           "strings": "", "tuning": "E padrão", "measures": {}}


# quem comeca com o app em ingles recebe a guitarra de exemplo em ingles; depois de salvo, o nome e da pessoa e nunca muda
DEFAULT_EN = {**DEFAULT, "name": "My guitar", "split_control": "push-pull on the tone knob", "tuning": "E standard"}


def _default():
    try: en = json.loads(FILE.with_name("config.json").read_text()).get("lang") == "en"
    except (OSError, ValueError, AttributeError): en = False
    return DEFAULT_EN if en else DEFAULT


class Bad(ValueError):
    pass


def load():
    d = json.loads(FILE.read_text()) if FILE.exists() else {"active": 0, "guitars": [_default()]}
    d["active"] = min(max(int(d.get("active", 0)), 0), len(d["guitars"]) - 1)
    return d


def save(d):
    tmp = FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=1, ensure_ascii=False)); tmp.replace(FILE)


def active():
    d = load()
    return d["guitars"][d["active"]]


def clean(g, old=None):
    """Valida o que vem da interface. Medicoes so sobrevivem se os captadores e a chave nao mudaram."""
    txt = lambda v, n: str(v or "").strip()[:n]
    out = {"name": txt(g.get("name"), 60), "split_control": txt(g.get("split_control"), 60), "strings": txt(g.get("strings"), 40),
           "tuning": txt(g.get("tuning"), 40), "pickups": {}, "measures": {}}
    if not out["name"]: raise Bad("dê um nome à guitarra")
    for p in PICKS:
        k = (g.get("pickups") or {}).get(p) or {}
        if k.get("type") not in TYPES: raise Bad(f"tipo de captador inválido ({p})")
        out["pickups"][p] = {"type": k["type"], "model": txt(k.get("model"), 60)}
    pos = g.get("positions")
    if not isinstance(pos, list) or len(pos) not in (1, 2, 3, 5) or any(x not in COMBOS for x in pos): raise Bad("posições da chave inválidas")
    missing = {p for c in pos for p in c.split("+") if out["pickups"][p]["type"] == "nenhum"}
    if missing: raise Bad(f"a chave usa captador que não existe: {', '.join(sorted(missing))}")
    out["positions"] = pos
    out["split"] = g.get("split") if g.get("split") in ("", *PICKS) else ""
    if out["split"] and out["pickups"][out["split"]]["type"] != "humbucker": raise Bad("split só existe em humbucker")
    same = old and all(old.get(k) == out[k] for k in ("pickups", "positions", "split", "strings", "tuning"))
    out["measures"] = old.get("measures", {}) if same else {}
    return out


def voicings(g):
    """Todas as combinacoes tocaveis: (chave, rotulo, partes)."""
    out = []
    for i, combo in enumerate(g["positions"], 1):
        parts = combo.split("+")
        t = {p: g["pickups"][p]["type"] for p in parts}
        out.append((f"{i}", f"Posição {i}: {combo.replace('braco', 'braço')}", t))
        if g["split"] in parts:
            out.append((f"{i}s", f"Posição {i} com split: {combo.replace('braco', 'braço')}", {**t, g["split"]: "single"}))
    return out


def measure(x, sr):
    """x: DI mono tocado. Nivel e brilho so nos trechos com som."""
    n = 4096
    f = np.stack([x[i:i + n] for i in range(0, len(x) - n, n // 2)])
    rms = np.sqrt((f**2).mean(1))
    pk = float(np.abs(x).max())
    if pk < 10**(-50 / 20): raise Bad("sem sinal da guitarra no USB 7 (cabo? volume da guitarra?)")
    act = rms > np.percentile(rms, 95) * 0.1
    if act.sum() * n / 2 / sr < 3: raise Bad("toque por mais tempo: pouco som na medição")
    S = (np.abs(np.fft.rfft(f[act] * np.hanning(n), axis=1))**2).mean(0)
    fr = np.fft.rfftfreq(n, 1 / sr)
    k = (fr > 70) & (fr < 8000)
    bands = [float(10 * np.log10(S[(fr >= c / 2**.5) & (fr < c * 2**.5)].sum() + 1e-18)) for c in BANDS]
    hi = 10 * np.log10(S[(fr > 1500) & (fr < 6000)].sum() / S[(fr > 80) & (fr < 600)].sum())
    return {"level_db": round(float(20 * np.log10(np.sqrt((f[act]**2).mean()))), 1), "peak_db": round(20 * float(np.log10(pk)), 1),
            "bright_db": round(float(hi), 1), "centroid_hz": round(float((fr[k] * S[k]).sum() / S[k].sum())),
            "bands_db": [round(b - bands[2], 1) for b in bands], "clipped": pk > 0.99, "seconds": round(float(act.sum() * n / 2 / sr), 1)}


def level(g, key, parts):
    """Saida relativa em dB e se foi medida."""
    m = g.get("measures", {})
    if key in m: return m[key]["level_db"], True
    return (max if len(parts) == 1 else min)(TYPICAL[t] for t in parts.values()), False


def recommend(g, target, gain):
    """Escolhe posicao e ajuste de ganho. target: captador da gravacao, se a pessoa souber."""
    if target not in TARGETS: raise Bad("captador da gravação inválido")
    vs, notes, guess = voicings(g), [], False
    want = target
    if not want:
        want, guess = ("humbucker ponte" if gain == "drive" else "single braco" if gain == "clean" else "single 2/4"), True
    kind, where = (want.split() + [""])[:2]

    def score(v):
        _, _, p = v
        if where == "2/4": return (len(p) == 2) * 4 + all(t == "single" for t in p.values()) * 2
        s = (len(p) == 1) * 2
        if kind == "p90": return s + ("single" in p.values()) + ("braco" in p) * .5
        return s + (where in p) * 3 + (kind in p.values()) * 2
    key, label, parts = max(vs, key=score)
    exact = (where == "2/4" and len(parts) == 2 and set(parts.values()) == {"single"}) or (len(parts) == 1 and where in parts and kind in parts.values())
    if guess: notes.append(f"captador da gravação não informado: palpite só pela classe de ganho ({gain})")
    elif not exact:
        notes.append(f"sua guitarra não tem {want.replace('braco', 'braço')}; esta é a posição mais próxima")
        if kind == "humbucker" and "humbucker" not in parts.values(): notes.append("single no lugar de humbucker: baixe um pouco o tone e suba Bass/Middle no amp")
        if kind == "single" and "humbucker" in parts.values(): notes.append("humbucker no lugar de single: abaixe o volume da guitarra para 7-8")
    # ganho: compensa a diferenca de saida entre o que a gravacao usava e o que voce vai usar
    lv, measured = level(g, key, parts)
    ref = None
    if target and not exact and kind in TYPICAL:
        ref = lv - TYPICAL[max(parts.values(), key=lambda t: TYPICAL[t])] + TYPICAL[kind]      # ancora na saida da sua guitarra
    delta = 0 if ref is None else float(np.clip(round((ref - lv) * 1.5), -10, 10))
    if delta: notes.append(f"ganho do amp {delta:+.0f} (regra geral: {ref - lv:+.0f} dB de saída)")
    if measured:
        m = g["measures"][key]
        if m["peak_db"] > -1: notes.append("DI perto de clipar nesta posição: baixe o REC LEVEL 7/8 da Ampero")
    return {"guitar": g["name"], "voicing": label, "key": key, "exact": exact, "guess": guess, "gain_delta": delta, "measured": measured, "notes": notes}
