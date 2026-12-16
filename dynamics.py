"""Acabamento do timbre (gate, compressor, cortes, reverb, boost) e limiter: quando sugerir, onde ficam e com que ajuste.
Funcoes puras (testaveis sem pedaleira). Clonar nao poe nada disso sozinho: `suggest` lista e `finish` junta o que a pessoa escolheu.

Regras (pedido do Daniel, 2026-12-03):
- gate: limiar alguns dB acima do ruido do SEU sinal seco (USB 7), sem cortar sustain nem cauda. E o 1o da corrente: a calibracao
  e o ruido sao medidos no sinal seco, e um compressor antes levantaria o ruido;
- compressor leve em limpo e crunch; com o Sustain medido quando a gravacao e mais comprimida do que o amp explica; em drive, nao;
- limiter so no fim e so se pedido: nunca molda o timbre;
- no aperto de DSP, a ordem de prioridade e gate > EQ > compressor > modulacao.
"""
import json
from pathlib import Path

import numpy as np

import pedal

GATE_MARGIN_DB = 8.0        # limiar = ruido + isto
GATE_BELOW_PLAY_DB = 30.0   # e nunca mais alto que (nivel tocando - isto): protege o fim das notas
GATE_MIN_DB = 3.0           # folga minima acima do ruido: com menos que isso o gate ficaria abrindo e fechando
GATE_MODEL = {"clean": "Smooth Gate", "crunch": "Smooth Gate", "drive": "AI Gate"}     # fecha suave; em drive, rastreia rapido
GATES = ("Smooth Gate", "AI Gate", "Fast Gate", "Custom Gate")
COMPS = ("Comprosso", "Comparoma 4", "Blue Sustainer", "Squeezer")
BOOSTS = ("Micro Boost", "Pristine Boost", "Affinity Boost", "Beefy Boost", "Forest Boost", "Gated Boost", "FET Boost", "Enhancer")
SILENT_DB = -55.0           # tocando abaixo disto: ninguem tocou, a medida nao serve
DROP_ORDER = ("MOD", "COMP", "RVB", "EQ", "DLY", "GATE", "DRV")  # quem sai primeiro quando o DSP nao cabe


def frame_db(x, sr, ms=20):
    h = max(int(sr * ms / 1000), 1)
    f = x[:len(x) // h * h].reshape(-1, h)
    return 20 * np.log10(np.sqrt((f**2).mean(1)) + 1e-12)

def noise_and_play(dry, sr):
    """(ruido, nivel tocando) em dBFS do sinal seco: 5o e 95o percentis do nivel em janelas de 20 ms."""
    d = frame_db(np.asarray(dry, float), sr)
    d = d[d > -130]             # zeros digitais do comeco da captura nao sao o ruido da guitarra
    if not len(d): return -180.0, -180.0
    return round(float(np.percentile(d, 5)), 1), round(float(np.percentile(d, 95)), 1)


def gate_threshold_db(noise_db, play_db):
    """Alguns dB acima do ruido, mas bem abaixo do nivel tocando (sem picotar sustain)."""
    return round(min(noise_db + GATE_MARGIN_DB, play_db - GATE_BELOW_PLAY_DB), 1)


def gate_knob(model, noise_db, play_db, cal=None):
    """(knob Threshold, nivel em dBFS em que ele fecha) pela calibracao medida (pedal.json["gate_cal"][modelo] = [[knob, dB], ...]).
    None se nenhuma posicao fica acima do ruido e abaixo do nivel tocando com as folgas."""
    cal = pedal.local().get("gate_cal", {}).get(model) if cal is None else cal
    if not cal or len(cal) < 2: return None
    k, d = np.array(sorted(cal)).T
    d = np.maximum.accumulate(d)                # knob mais alto nunca fecha mais baixo: alisa o erro de medida
    ks = np.arange(np.ceil(k[0]), k[-1] + 1); lv = np.interp(ks, k, d)
    ok = (lv >= noise_db + GATE_MIN_DB) & (lv <= play_db - GATE_BELOW_PLAY_DB)
    if not ok.any(): return None
    i = np.flatnonzero(ok)[np.argmin(np.abs(lv[ok] - gate_threshold_db(noise_db, play_db)))]
    return float(ks[i]), round(float(lv[i]), 1)


def unplayable(x, sr=48000):
    """Por que esta gravacao da guitarra seca nao serve para medir, ou None."""
    x = np.abs(np.asarray(x, float)); h = sr // 4
    if len(x) < sr * 5: return "a pedaleira parou de mandar som no meio da gravação"
    e = np.array([x[i:i + h].mean() for i in range(0, len(x) - h + 1, h)])
    if x.max() < 10**(-45 / 20): return "quase não chegou som da guitarra: confira o cabo e o volume dela"
    if (e > e.max() * .08).sum() * .25 < 4: return "foram menos de 4 segundos de guitarra: toque até a barra acabar"
    if ((x[2:] > .985) & (x[1:-1] > .985) & (x[:-2] > .985)).sum() > 20: return "a guitarra estourou a gravação: baixe o REC LEVEL 7/8 em Global, USB Audio, na Ampero"
    return None


def newest_dry(files, rate=48000, channels=10, ch=6):
    """Sinal seco (USB 7) mais recente em que alguem tocou: (ruido, tocando, arquivo) ou None. files: caminhos de audio.f32."""
    for f in sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)[:8]:
        n = f.stat().st_size // (4 * channels)
        if n < rate * 2: continue
        x = np.memmap(f, "<f4", "r", shape=(n, channels))[:, ch]
        fl, pl = noise_and_play(x, rate)
        if pl > SILENT_DB: return {"floor_db": fl, "play_db": pl, "take": f.parent.name}
    return None


# ---------- calibracao do gate ----------
SWEEP_TOP, SWEEP_DROP, SWEEP_HOLD, SWEEP_FALL = -20.0, 75.0, .5, 5.0     # dBFS no pico, dB de queda, s no topo, s caindo


def sweep(sr=48000, f=220.0):
    """Nota parada no topo e depois caindo em linha reta (dB), para tocar em repeticao. Niveis RMS em dBFS do sinal seco."""
    t = np.arange(int((SWEEP_HOLD + SWEEP_FALL) * sr)) / sr
    db = SWEEP_TOP - SWEEP_DROP * np.clip((t - SWEEP_HOLD) / SWEEP_FALL, 0, 1)
    x = np.sin(2 * np.pi * f * t) * 10 ** ((db + 3.01) / 20)
    n = int(.005 * sr); x[:n] *= np.linspace(0, 1, n)
    return x.astype("f4")


def sweep_top(y, sr=48000):
    """Nivel (dBFS) do topo da nota numa captura de `sweep`."""
    return float(np.percentile(frame_db(np.asarray(y, float), sr, 10), 97))


def close_level(y, sr=48000, drop=6.0, top_ref=None):
    """Nivel do sinal seco (dBFS) em que o gate fechou, numa captura de UM periodo de `sweep` comecando em qualquer ponto.
    None se ele nao fechou, ou se nem abriu (topo 3 dB abaixo de `top_ref`, o topo sem o gate)."""
    d = frame_db(np.asarray(y, float), sr, 10); n = len(d); per = int((SWEEP_HOLD + SWEEP_FALL) * 100)
    if n < per - 2: raise ValueError("captura curta demais")
    if top_ref is not None and sweep_top(y, sr) < top_ref - 3: return None
    up = np.roll(d, -3) - np.roll(d, 3); d = np.roll(d, -int(np.argmax(up)))        # o maior salto para cima e o comeco da nota
    top = np.median(d[10:int(SWEEP_HOLD * 100) - 5]); t = np.arange(n) / 100
    want = top - SWEEP_DROP * np.clip((t - SWEEP_HOLD) / SWEEP_FALL, 0, 1)
    off = (d < want - drop) & (t > .1) & (t < SWEEP_HOLD + SWEEP_FALL - .1)
    run = np.convolve(off, np.ones(8), "valid") >= 8                                # 80 ms seguidos: nao e um tropeco
    if not run.any(): return None
    return round(float(SWEEP_TOP - top + want[int(np.argmax(run))]), 1)


def gate_curve(points):
    """[(knob, nivel ou None)] -> pontos que valem. Precisa de 3 e de um limiar que suba com o knob."""
    pts = [[float(k), float(v)] for k, v in sorted(points) if v is not None]
    if len(pts) < 3: raise ValueError("o gate quase nao fechou: a medida nao serve")
    if pts[-1][1] - pts[0][1] < 6 or any(b[1] < a[1] - 3 for a, b in zip(pts, pts[1:])): raise ValueError("o limiar nao acompanhou o knob: a medida nao serve")
    return pts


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


# ---------- acabamento: o que sugerir depois de clonar ----------
GAIN_PT = {"clean": "limpo", "crunch": "crunch", "drive": "distorcido"}
GROUP = {"clean": {"gate": "opt", "comp": "rec"}, "crunch": {"gate": "rec", "comp": "opt"}, "drive": {"gate": "rec"}}
PRIORITY = ("cuts", "gate", "comp", "reverb", "boost")
LOW_CUT, HIGH_CUT = 80.0, 8000.0


def _at(blocks, cats, default=0):
    """Posicao logo depois do ultimo bloco destas categorias."""
    return max((i + 1 for i, b in enumerate(blocks) if b["category"] in cats), default=default)


def _open_cuts(cat, b):
    """{indice: (nome, valor)} dos cortes da caixa ou IR que ainda estao abertos (no padrao)."""
    try: ps = cat.find(b["category"], b["model"]).params
    except Exception: return {}             # modelo fora do catalogo: nao mexe
    have, out = {k["index"]: k["value"] for k in b["knobs"]}, {}
    for p in ps:
        v = {"Low Cut": LOW_CUT, "Hi Cut": HIGH_CUT, "High Cut": HIGH_CUT}.get(p.name)
        if v and abs(have.get(p.index, float(p.default)) - float(p.default)) < .5: out[p.index] = (p.name, v)
    return out


def suggest(analysis, blocks, cat, noise=None, cal=None):
    """O que falta para este timbre ficar pronto. Cada item: key, group (rec/opt), title, what, why, place, dsp, need (None se da para
    adicionar; senao "cal", "take" ou "noisy", com o motivo em `stop`) e o que muda: `block` + `at`, ou `set` (knobs de um bloco)."""
    gain = analysis.get("gain") if analysis.get("gain") in GROUP else "crunch"
    has = lambda names: any(b["category"] == "DYN" and b["model"] in names for b in blocks)
    cost = lambda c: pedal.dsp_table().get(c, (.05,))[0]
    out = []

    def add(key, title, what, why, place, group="opt", block=None, at=0, need=None, stop="", **kw):
        if block:
            m = cat.find(block["category"], block["model"]); idx = {p.name: p.index for p in m.params}
            block = {"category": m.category, "model": m.name, "based_on": (m.based_on or "").strip(), "why": f"acabamento: {what}",
                     "knobs": [{"index": idx[n], "name": n, "value": float(v)} for n, v in block["knobs"].items()], **({"off": True} if block.get("off") else {})}
        out.append({"key": key, "title": title, "what": what, "why": why, "place": place, "group": group, "need": need, "stop": stop,
                    "dsp": cost(block["category"]) if block else 0.0, "block": block, "at": at, **kw})

    box = next((i for i in range(len(blocks) - 1, -1, -1) if blocks[i]["category"] in ("CAB", "IR")), None)
    if box is not None and (cuts := _open_cuts(cat, blocks[box])):
        add("cuts", "Cortar sobras de grave e agudo", "Tira o ronco embaixo e o chiado em cima. A guitarra briga menos com o baixo e os pratos.",
            "Os cortes desta caixa ainda estão abertos, e a gravação não mostra o que sobra fora da faixa da guitarra.", "Na caixa que já está na corrente",
            "rec", set={"block": box, "knobs": {str(i): [n, v] for i, (n, v) in cuts.items()}})
    if not has(GATES):
        model, hit, need, stop = GATE_MODEL[gain], None, None, ""
        curve = (pedal.local().get("gate_cal", {}) if cal is None else cal).get(model)
        if not curve: need, stop = "cal", "Falta calibrar o gate na sua Ampero. É uma vez só; sem isso ele pode cortar as notas."
        elif not noise: need, stop = "take", "Falta ouvir a sua guitarra parada e tocando, para saber onde termina o ruído."
        elif not (hit := gate_knob(model, noise["floor_db"], noise["play_db"], curve)):
            need, stop = "noisy", "O ruído da sua guitarra está perto demais do som dela: o gate cortaria o fim das notas. Tente outro cabo, outra posição da chave ou longe do computador."
        add("gate", "Noise gate", "Silencia o chiado quando você para de tocar.",
            ("Com este ganho o ruído aparece entre as frases." if gain != "clean" else "Som limpo chia pouco; ajuda se a sua guitarra tiver ruído.")
            + (f" Fecha {round(noise['play_db'] - hit[1])} dB abaixo do seu toque, para não cortar o fim das notas." if hit else ""),
            "Primeiro da corrente", GROUP[gain]["gate"], {"category": "DYN", "model": model, "knobs": {"Threshold": hit[0]} if hit else {}}, 0, need, stop)
    if "comp" in GROUP[gain] and not has(COMPS):
        cp = comp_plan(gain, analysis.get("crest_db", 99), analysis.get("level_spread_db", 99))
        first = next((i for i, b in enumerate(blocks) if b["category"] in ("DRV", *pedal.AMP_LIKE)), 0)
        at = max((i + 1 for i, b in enumerate(blocks[:first]) if b["category"] == "DYN" and b["model"] in GATES), default=0)
        add("comp", "Compressor leve", "Nivela as palhetadas: as notas fracas aparecem e as fortes não pulam.",
            "A guitarra da gravação soa comprimida; o ajuste veio da medida dela." if cp else f"Comum em som {GAIN_PT[gain]}. Entra suave, para não achatar a sua dinâmica.",
            "Antes dos drives e do amp", GROUP[gain]["comp"], {"category": "DYN", "model": cp["model"], "knobs": cp["knobs"]} if cp else {"category": "DYN", "model": "Comprosso", "knobs": {"Sustain": 25}}, at)
    if not any(b["category"] == "RVB" for b in blocks):
        add("reverb", "Reverb curto", "Dá um pouco de sala, para o som não ficar seco no fone.", "Não apareceu reverb na gravação, então ele entra discreto.",
            "No fim da corrente", block={"category": "RVB", "model": "Small Plate", "knobs": {"Mix": 15, "Decay": 30}}, at=len(blocks))
    if not has(BOOSTS):
        add("boost", "Boost para solo", "Um empurrão de volume para o solo.", "Entra desligado: o som não muda até você ligar o bloco.", "Depois da caixa e do EQ, antes do delay",
            block={"category": "DYN", "model": "Micro Boost", "knobs": {"Gain": 30}, "off": True}, at=_at(blocks, ("DRV", *pedal.AMP_LIKE, "CAB", "IR", "EQ"), len(blocks)))
    for i in out:
        if not i["need"] and (why := _full(blocks, i)): i["need"], i["stop"] = "full", why
    return sorted(out, key=lambda i: (i["group"] != "rec", PRIORITY.index(i["key"])))


def _full(blocks, item):
    """Por que o item nao cabe na pedaleira, ou None."""
    if not item["block"]: return None
    if len(blocks) >= pedal.SLOTS: return "A Ampero tem 12 blocos por patch, e os 12 estão em uso."
    over = pedal.dsp_estimate(blocks)["total"] + item["dsp"] - pedal.DSP_BUDGET
    return f"Faltam {max(round(over * 100), 1)}% de DSP na pedaleira." if over > 1e-6 else None


def finish(analysis, blocks, cat, keys, noise=None, cal=None):
    """Junta os itens pedidos, na ordem de prioridade. Devolve (blocos novos, [chaves que entraram], [(titulo, motivo) dos que ficaram de fora])."""
    blocks, done, left = json.loads(json.dumps(blocks)), [], []
    for key in PRIORITY:
        if key not in keys: continue
        i = next((i for i in suggest(analysis, blocks, cat, noise, cal) if i["key"] == key), None)      # de novo a cada item: o lugar e o espaco mudam
        if i is None: continue
        if i["need"]: left.append([i["title"], i["stop"]]); continue
        if i["block"]: blocks.insert(i["at"], i["block"])
        else:
            b = blocks[i["set"]["block"]]
            for n, (name, v) in i["set"]["knobs"].items():
                b["knobs"] = [k for k in b["knobs"] if k["index"] != int(n)] + [{"index": int(n), "name": name, "value": v}]
        done.append(key)
    return blocks, done, left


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
