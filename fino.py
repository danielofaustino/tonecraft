"""Ajuste fino: mede quanto cada knob muda o som DENTRO da corrente montada, calcula o ajuste, mede de novo e fica com o melhor.

O mesmo sinal toca em loop, entao a diferenca entre duas leituras e so do knob. Um pedido e por palavras ("brilho -1") ou
pela gravacao (guitarra separada). Nada aqui fala com a pedaleira: `measure(valores)` devolve o som; ver tune() e on_pedal().

Metodo (medir a inclinacao na corrente, resolver, reler, guardar a melhor leitura) inspirado no toneharness de retr0h
(MIT, github.com/retr0h/toneharness); codigo proprio.
"""
import json, sys
from pathlib import Path

import numpy as np
from scipy.optimize import lsq_linear

import pedal
import reamp as R

AXES = {"grave": (80, 180), "corpo": (180, 450), "medio": (450, 1300), "presenca": (1300, 3500), "brilho": (3500, 8000)}
STEP_DB = 2.0               # um passo do pedido, por faixa
STEP_CREST = 1.5            # um passo de saturacao: dB de crista a menos (som mais achatado)
GOALS = (*AXES, "saturacao")
SHAPES = ("DYN", "DRV", *pedal.AMP_LIKE, "CAB", "IR", "EQ", "VOL")       # o resto (delay, reverb, modulacao, wah) fica desligado na medicao
TONE = {"Bass", "Middle", "Treble", "Presence", "Tone", "Tone Cut", "Low", "Low Mid", "High Mid", "Contour", "Lo Shelf", "Hi Shelf",
        "Gain 1", "Gain 2", "Gain 3", "Gain 4"}
GAIN = ("Gain", "Drive", "Fuzz", "Volume", "Volume 1", "Input")
TRUST = .22                 # quanto um knob anda por rodada, em fracao do curso: a inclinacao so vale perto de onde foi medida


class Knob:
    """Um controle continuo, em fracao do curso (0..1; frequencias em escala log), com os limites deste ajuste."""
    def __init__(self, slot, block, p, value, step, role):
        self.slot, self.block, self.index, self.name, self.role, self.step = slot, block, p.index, p.name, role, step
        self.min, self.max = float(p.min), float(p.max); self.start = float(value)
        self.log = self.min > 0 and self.max / self.min >= 50 or self.name in ("Hi Cut", "High Cut")
        lo, hi = self.min, self.max
        if self.name == "Low Cut": hi = min(hi, 200.)
        elif self.log: lo = max(lo, 3500.)
        elif role == "eq": lo, hi = lo / 2, hi / 2                    # +-6 dB no Graphic EQ
        reach = 1. if role in ("eq", "nivel", "corte") else .4        # knob de amp ou drive nao corre de ponta a ponta
        f = self.f(self.start); self.lo, self.hi = max(min(self.f(lo), f), f - reach), min(max(self.f(hi), f), f + reach)
        self.probe = .25 if role == "corte" else .1

    def f(self, v): return float(np.log(v / self.min) / np.log(self.max / self.min) if self.log else (v - self.min) / (self.max - self.min))

    def v(self, f):
        if abs(f - self.f(self.start)) < 1e-9: return self.start        # parado: o valor do plano, mesmo fora do passo (EQ -4,4)
        x = self.min * (self.max / self.min) ** f if self.log else self.min + f * (self.max - self.min)
        return round(float(np.clip(self.min + round((x - self.min) / self.step) * self.step, self.min, self.max)), 3)


def steps():
    """(categoria, modelo, indice) -> passo do knob, do catalogo do ampero2."""
    import ampero2
    c = json.loads((Path(ampero2.__file__).parent / "catalog.json").read_text())
    return {(x["name"], m["name"], i): float(p.get("Step") or 1) for x in c["categories"] for m in x["models"] for i, p in enumerate(m["params"])}


def hz(name): return float(name[:-3]) * 1000 if name.endswith("kHz") else float(name[:-2])


def knobs(blocks, cat, gain=True, step=None, low=60.):
    """Os controles que este ajuste pode girar: tom, EQ, cortes, ganho (so se pedido) e UM de volume, para a comparacao ser justa."""
    step = steps() if step is None else step
    out, level = [], None
    rank = {"NAM": ("Output",), "EQ": ("Level", "Volume"), "CAB": ("Volume",), "IR": ("Volume",), "CLONE": ("Volume",), "AMP": ("Output",), "PRE AMP": ("Output",)}
    best = len(rank)
    for b in blocks:
        if b.get("off") or b["category"] not in SHAPES: continue
        c, m = b["category"], cat.find(b["category"], b["model"])
        if not m: continue
        val = {k["index"]: float(k["value"]) for k in b["knobs"]}
        mk = lambda p, role: Knob(b["slot"], b["model"], p, val.get(p.index, float(p.default or 0)), step.get((c, b["model"], p.index), 1.), role)
        drive = next((p for n in GAIN for p in m.params if p.name == n and float(p.max) > 1), None) if c in ("DRV", *pedal.AMP_LIKE) else None
        if c == "DRV" and drive and drive.name == "Volume": drive = None
        for p in m.params:
            if c == "EQ" and p.name.endswith("Hz"):
                if low <= hz(p.name) <= 9000: out.append(mk(p, "eq"))
            elif p.name in ("Low Cut", "Hi Cut", "High Cut") and float(p.max) > 1: out.append(mk(p, "corte"))
            elif p.name in TONE and float(p.max) > 1: out.append(mk(p, "eq" if c == "EQ" else "tom"))
            elif gain and p is drive: out.append(mk(p, "ganho"))
            elif p.name in rank.get(c, ()) and list(rank).index(c) < best: level, best = mk(p, "nivel"), list(rank).index(c)
    return out + ([level] if level else [])


# ---------- o que se le do som ----------
def bands_db(y):
    """Energia (dB) por faixa. `y` tem exatamente um periodo do loop: o espectro nao depende de onde a captura comecou."""
    P = np.abs(np.fft.rfft(y))**2; f = np.fft.rfftfreq(len(y), 1 / R.RATE)
    return np.array([10 * np.log10(P[(f >= a) & (f < b)].sum() + 1e-20) for a, b in AXES.values()])


class Words:
    """Pedido por palavras: {"brilho": -1, "saturacao": 1}. O que nao foi pedido fica preso onde estava."""
    names, low = (*AXES, "saturacao"), 60.        # low: banda de EQ mais grave que pode girar

    def __init__(self, goals):
        self.want = np.array([STEP_DB * goals.get(a, 0) for a in AXES] + [-STEP_CREST * goals.get("saturacao", 0)], float)
        self.asked = self.want != 0
        self.tol = np.where(self.asked, .5, 1.5); self.tol[-1] = .5 if self.asked[-1] else 2.

    def read(self, y): return np.append(bands_db(y), R.character(y, R.RATE)[0])
    def target(self, first): return first + self.want
    def gain(self): return bool(self.asked[-1])


class Record:
    """Pedido pela gravacao: o formato do espectro (a mesma medida do `match`) e a saturacao; o volume fica preso."""
    low = 100.          # o stem separado nao diz nada abaixo disso

    def __init__(self, ref, sr):
        self.sel = np.flatnonzero(R.USE)[::2]; self.ref, self.crest = R.ltas(ref, sr), R.character(ref, sr)[0]
        self.names = (*[f"{R.GRID[i]:.0f} Hz" for i in self.sel], "saturacao", "volume")
        self.tol = np.array([1.] * len(self.sel) + [1.5, .5]); self.asked = np.array([True] * (len(self.sel) + 1) + [False])

    def shape(self, db): return db[self.sel] - db[R.USE].mean()
    def read(self, y): return np.r_[self.shape(R.ltas(y, R.RATE)), R.character(y, R.RATE)[0], 20 * np.log10(np.sqrt((y**2).mean()) + 1e-12)]
    def target(self, first): return np.r_[self.shape(self.ref), self.crest, first[-1]]
    def gain(self): return True


# ---------- o laco ----------
def err(goal, x, want): return float(np.sqrt((((x - want) / goal.tol)**2).mean()))


def solve(J, gap, tol, ks, at, trust):
    """Minimos quadrados com limites: o menor movimento que fecha a diferenca, sem gastar o que ja estava certo."""
    A = np.vstack([J / tol[:, None], np.eye(len(ks)) * 1.2])
    b = np.r_[gap / tol, np.zeros(len(ks))]
    lo = np.array([max(k.lo - a, -trust) for k, a in zip(ks, at)]); hi = np.array([min(k.hi - a, trust) for k, a in zip(ks, at)])
    return lsq_linear(A, b, (np.minimum(lo, -1e-9), np.maximum(hi, 1e-9))).x


def tune(measure, ks, goal, passes=6, say=lambda done, total, what: None):
    """measure([valor por knob]) -> audio de um periodo. Devolve leituras, movimentos e se chegou. A resposta e a MELHOR leitura, nao a ultima."""
    total = 4 + len(ks) + passes + 1; done = 0

    def read(f, what):
        nonlocal done
        x = goal.read(measure([k.v(v) for k, v in zip(ks, f)])); done += 1; say(done, total, what); return x

    at0 = np.array([k.f(k.start) for k in ks])
    base = np.stack([read(at0, "som de agora") for _ in range(4)])
    first = np.median(base, 0); floor = np.sort(np.abs(base - first), 0)[2]         # a leitura mais estranha nao define o ruido
    if (floor > np.maximum(goal.tol, .5)).any(): raise RuntimeError("a medicao nao repete (alguem tocando ou mexendo na pedaleira?); nada foi mudado")
    want = goal.target(first); tol = np.maximum(goal.tol, 2 * floor)
    goal.tol = tol
    J = np.zeros((len(first), len(ks)))
    for i, k in enumerate(ks):                  # inclinacao de cada knob, com a corrente inteira ligada
        h = k.probe if at0[i] + k.probe <= max(k.hi, at0[i]) else -k.probe
        f = at0.copy(); f[i] = np.clip(at0[i] + h, 0, 1); real = k.f(k.v(f[i])) - at0[i]
        if abs(real) > 1e-6: J[:, i] = (read(f, f"{k.block}: {k.name}") - first) / real
    alive = np.abs(J * TRUST).max(0) > np.maximum(3 * floor.max(), .15)
    J[:, ~alive] = 0
    best_f, best_x, best = at0, first, err(goal, first, want); start = best
    log, trust, missed = [best], TRUST, 0
    for _ in range(passes):
        if np.all(np.abs(best_x - want)[goal.asked] <= tol[goal.asked]) and best < 1: break
        d = solve(J, want - best_x, tol, ks, best_f, trust)
        d[np.abs(J * d).max(0) < .1] = 0        # nao mexe em knob por nada
        f = np.array([k.f(k.v(a)) for k, a in zip(ks, best_f + d)]); d = f - best_f
        if not np.any(np.abs(d) > 1e-6): break
        x = read(f, "conferindo o ajuste"); e = err(goal, x, want); log.append(e)
        J += np.outer(x - best_x - J @ d, d) / (d @ d)                              # corrige as inclinacoes com o que aconteceu (Broyden)
        if e < best - .02: best_f, best_x, best, missed = f, x, e, 0
        else:
            trust /= 2; missed += 1
            if missed == 2: break
    moved = [i for i in range(len(ks)) if ks[i].v(best_f[i]) != ks[i].v(at0[i])]
    if moved: best_x = read(best_f, "conferindo de novo"); best = err(goal, best_x, want)        # a melhor leitura precisa se repetir
    if best >= start: moved, best_f, best_x, best = [], at0, first, start
    edge = [ks[i].block + ": " + ks[i].name for i in moved if min(best_f[i] - ks[i].lo, ks[i].hi - best_f[i]) < .01]
    ok = np.abs(best_x - want) <= np.maximum(tol, .5)
    return {"moves": [{"slot": ks[i].slot, "block": ks[i].block, "index": ks[i].index, "name": ks[i].name, "from": ks[i].v(at0[i]), "to": ks[i].v(best_f[i])} for i in moved],
            "rows": [{"name": n, "asked": bool(a), "want": round(float(w - s), 1), "got": round(float(g - s), 1), "ok": bool(o)}
                     for n, a, w, g, s, o in zip(goal.names, goal.asked, want, best_x, first, ok)],
            "start": round(start, 2), "end": round(best, 2), "reached": bool(ok[goal.asked].all()), "edge": edge, "noise": round(float(floor.max()), 2),
            "slopes": {f"{k.block}: {k.name}": [round(float(v) * .1, 2) for v in J[:, i]] for i, k in enumerate(ks)}, "path": [round(v, 2) for v in log]}


def moved(blocks, moves):
    """Copia dos blocos com os movimentos aplicados."""
    out = json.loads(json.dumps(blocks))
    for m in moves:
        b = next(b for b in out if b["slot"] == m["slot"]); k = next((k for k in b["knobs"] if k["index"] == m["index"]), None)
        if k: k["value"] = m["to"]
        else: b["knobs"].append({"index": m["index"], "name": m["name"], "value": m["to"]})
    return out


def on_pedal(gt, gr, blocks, goal, di):
    """Roda o ajuste na Ampero: buffer de um slot vazio, nada salvo, e volta ao patch de antes."""
    ks = knobs(blocks, gt.catalog(), goal.gain(), low=goal.low)
    if not [k for k in ks if k.role != "nivel"]: gt.die("a corrente nao tem knob de tom para ajustar: ponha um amp, NAM ou EQ")
    n = len(di); sec = n / R.RATE; reads = 4 + len(ks) + 8
    loop = np.tile(di.astype("f4") * 10**(-R.USB_GAIN / 20), int((R.WARM + reads * (sec + 2.0) + 60) / sec) + 1)
    use = [b for b in blocks if b["category"] in SHAPES]
    with R.Rig(gt, gr).session() as rig:
        for b in use:
            rig.set_model(b["slot"], b["category"], b["model"])
            for k in b["knobs"]: rig.cmd("param", b["slot"], k["index"], f"{k['value']:g}")
        rig.power([b["slot"] for b in use if not b.get("off")])
        now = [k.v(k.f(k.start)) for k in ks]
        with rig.playing(loop) as (raw, play):
            first = True

            def measure(vals):
                nonlocal first
                if play.poll() is not None: raise RuntimeError("o sinal de medicao acabou antes do fim")
                for i, (k, v) in enumerate(zip(ks, vals)):
                    if v != now[i]: rig.cmd("param", k.slot, k.index, f"{v:g}"); now[i] = v
                y = rig.grab(raw, R.WARM if first else .6, sec + .15)[:n]; first = False
                if len(y) < n: raise RuntimeError("a captura falhou no meio")
                if np.abs(y).max() < 1e-4: gt.die("o reamp voltou mudo")
                if np.abs(y).max() > .99: raise RuntimeError("o som clipou na gravacao USB: baixe o volume do timbre ou o REC LEVEL")
                return y.astype(float)

            def say(done, total, what):
                left = int(max(total - done, 0) * (sec + 1.2))
                print(f"{min(100 * done // total, 99):3d}%|#| {done}/{total} [00:00<{left // 60:02d}:{left % 60:02d}, {what}]", file=sys.stderr, flush=True)
            return tune(measure, ks, goal, say=say)
