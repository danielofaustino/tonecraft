"""Ajuste fino numa pedaleira simulada: saturacao, tonestack que interage, caixa, EQ, ruido e captura fora de fase. Sem hardware."""
import importlib.machinery, importlib.util, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT)); sys.dont_write_bytecode = True
import fino as F, reamp as R
ld = importlib.machinery.SourceFileLoader("gt", str(ROOT / "guitartone")); gt = importlib.util.module_from_spec(importlib.util.spec_from_loader("gt", ld)); ld.exec_module(gt)
bad = 0
def check(ok, what):
    global bad; bad += not ok; print(("ok     " if ok else "FALHOU ") + what)
cat, di = gt.catalog(), R.synth_di(3.0); fq = np.fft.rfftfreq(len(di), 1 / R.RATE); lf = np.log2(np.maximum(fq, 1))
bell = lambda c, w=.7: np.exp(-.5 * ((lf - np.log2(c)) / w)**2)
hi, lo = 1 / (1 + (2500 / np.maximum(fq, 1))**2), 1 / (1 + (fq / 220)**2)
filt = lambda x, db: np.fft.irfft(np.fft.rfft(x) * 10**(db / 20), len(x))
EQ = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]


def chain(v, x=di):
    """v: {(modelo, knob): valor}. O agudo do amp tambem puxa o medio (interacao), e a saturacao vem depois do Input."""
    g = lambda m, n, d=0.: v.get((m, n), d)
    y = np.tanh(6 * x * 10**(g("NAM Slot 18", "Input") / 20)) * .3 * 10**(g("NAM Slot 18", "Output") / 20)
    t, b, m = ((g("NAM Slot 18", n, 50.) - 50) / 50 for n in ("Treble", "Bass", "Middle"))
    y = filt(y, 9 * t * hi - 3 * t * bell(700) + 8 * b * lo + 7 * m * bell(650) - 3 * b * m * bell(400))
    y = filt(y, 5 * bell(2600) - 24 * np.clip(lf - np.log2(5500), 0, None))
    lc, hc = g("Super 4x10 A", "Low Cut", 19.), g("Super 4x10 A", "Hi Cut", 20001.)
    y = filt(y, -10 * np.log10(1 + (lc / np.maximum(fq, 1))**4) - 10 * np.log10(1 + (fq / hc)**4) + (g("Super 4x10 A", "Volume", 50.) - 50) * .3)
    return filt(y, sum(g("Graphic EQ", n, 0.) * bell(c, .5) for n, c in zip(("31Hz", "63Hz", "125Hz", "250Hz", "500Hz", "1kHz", "2kHz", "4kHz", "8kHz", "16kHz"), EQ)))


def sim(ks, noise=1e-5, seed=1):
    r = np.random.default_rng(seed); n = [0]
    def measure(vals):
        n[0] += 1
        y = chain({(k.block, k.name): x for k, x in zip(ks, vals)})
        return np.roll(y, r.integers(len(y))) + r.normal(0, noise, len(y))       # a captura comeca em qualquer ponto do loop
    return measure, n
plan = [{"slot": 0, "category": "NAM", "model": "NAM Slot 18", "knobs": []}, {"slot": 1, "category": "CAB", "model": "Super 4x10 A", "knobs": []},
        {"slot": 2, "category": "EQ", "model": "Graphic EQ", "knobs": []}, {"slot": 3, "category": "DLY", "model": "Digital Delay S", "knobs": []}]
def run(goals, blocks=plan, **k):
    g = F.Words(goals); ks = F.knobs(blocks, cat, g.gain()); m, n = sim(ks, **k); return F.tune(m, ks, g), ks, n[0]
def row(r, name): return next(x for x in r["rows"] if x["name"] == name)

ks = F.knobs(plan, cat, True); names = {k.name for k in ks}
check({"Input", "Output", "Bass", "Middle", "Treble", "Low Cut", "Hi Cut", "1kHz"} <= names and "Time" not in names and "Mic Type" not in names, f"knobs que entram: {len(ks)}; delay e microfone ficam fora")
check(sum(k.role == "nivel" for k in ks) == 1, "um so knob de volume")
check("Input" not in {k.name for k in F.knobs(plan, cat, False)}, "ganho so entra quando a saturacao e pedida")
check(all(k.v(k.f(k.start)) == k.start for k in ks), "valor -> fracao -> valor nao muda o knob")
check(not [k for k in F.knobs([{**plan[0], "off": True}, *plan[1:]], cat) if k.slot == 0], "bloco desligado nao e mexido")
for goals in ({"brilho": -1}, {"brilho": 1}, {"corpo": -2}, {"medio": 1, "grave": -1}, {"presenca": -1}, {"grave": 2}):
    r, ks, n = run(goals); held = max(abs(x["got"]) for x in r["rows"] if not x["asked"])
    a = ", ".join(f"{k} {row(r, k)['want']:+g} -> {row(r, k)['got']:+g}" for k in goals)
    check(r["reached"] and held <= 1.6, f"{a} dB; resto mudou no maximo {held:.1f} dB; {len(r['moves'])} knobs, {n} leituras")
r, ks, n = run({"saturacao": 1}); check(r["reached"] and row(r, "saturacao")["got"] < -.9 and any(m["name"] == "Input" and m["to"] > 0 for m in r["moves"]), f"mais saturado: crista {row(r, 'saturacao')['got']} dB, Input sobe")
check(any(m["name"] == "Output" and m["to"] < 0 for m in r["moves"]) or max(abs(x["got"]) for x in r["rows"] if not x["asked"]) < 1.6, "e o volume nao sobe junto")
hot = [{**plan[0], "knobs": [{"index": 0, "name": "Input", "value": 14.}]}, *plan[1:]]
r, _, _ = run({"saturacao": -1}, hot); check(r["reached"] and any(m["name"] == "Input" and m["to"] < 14 for m in r["moves"]), f"mais limpo a partir de um som saturado: crista {row(r, 'saturacao')['got']:+} dB")
# sem alcance: so a caixa, pedindo muito medio
r, _, _ = run({"medio": 3}, [plan[1]]); check(not r["reached"], "pedido impossivel e dito, nao disfarcado")
check(r["end"] <= r["start"], "nunca termina pior do que comecou")
# gravacao: alvo feito com a mesma corrente em outros ajustes e OUTRA frase
tgt = {("NAM Slot 18", "Treble"): 72., ("NAM Slot 18", "Bass"): 34., ("Graphic EQ", "500Hz"): -4., ("Graphic EQ", "2kHz"): 3.}
ref = chain(tgt); g = F.Record(ref, R.RATE); ks = F.knobs(plan, cat, True, low=g.low); m, n = sim(ks); before = R.dist(R.ltas(ref, R.RATE), R.ltas(chain({}), R.RATE))
r = F.tune(m, ks, g); after = R.dist(R.ltas(ref, R.RATE), R.ltas(chain({(x["block"], x["name"]): x["to"] for x in r["moves"]}), R.RATE))
check(after < before * .45, f"gravacao: distancia {before:.2f} -> {after:.2f} dB em {n[0]} leituras")
check(abs(r["rows"][-1]["got"]) < 1, f"volume preso: {r['rows'][-1]['got']:+} dB")
r2 = F.moved(plan, [{"slot": 2, "index": 4, "name": "500Hz", "to": -3.}]); check(r2[2]["knobs"] == [{"index": 4, "name": "500Hz", "value": -3.}] and not plan[2]["knobs"], "o resultado sai em copia")
rr = np.random.default_rng(5); g = F.Words({"brilho": 1}); ks = F.knobs(plan, cat, False)
try: F.tune(lambda v: filt(chain({}), rr.uniform(-8, 8) * hi), ks, g); check(False, "medicao instavel e recusada")
except RuntimeError as e: check("nao repete" in str(e), "medicao instavel e recusada")
k = next(k for k in F.knobs([{**plan[2], "knobs": [{"index": 4, "name": "500Hz", "value": -4.4}]}], cat) if k.name == "500Hz"); check(k.v(k.f(k.start)) == -4.4, "valor fora do passo do catalogo e respeitado quando o knob fica parado")
check(not {"31Hz", "16kHz"} & {k.name for k in F.knobs(plan, cat)}, "bandas que a medicao nao enxerga ficam de fora")

# a sequencia de comandos na pedaleira, com um duble que guarda o estado dos knobs
from contextlib import contextmanager
class Rig:
    log, state, on, back = [], {}, None, False
    def __init__(self, gt, gr): pass
    @contextmanager
    def session(self):
        try: yield self
        finally: Rig.back = True
    def set_model(self, slot, c, n): Rig.log.append(("model", slot, n)); Rig.state[slot] = (n, {p.index: float(p.default or 0) for p in cat.find(c, n).params}, {p.index: p.name for p in cat.find(c, n).params})
    def cmd(self, *a): assert a[0] == "param", a; Rig.log.append(a); Rig.state[a[1]][1][a[2]] = float(a[3])
    def power(self, slots): Rig.on = list(slots)
    @contextmanager
    def playing(self, x): Rig.secs = len(x) / R.RATE; yield None, type("P", (), {"poll": lambda s: None})()
    def grab(self, raw, settle, dur): Rig.spent = getattr(Rig, "spent", 0) + settle + dur; return np.resize(chain({(n, names[i]): v for n, vs, names in Rig.state.values() for i, v in vs.items()}), int(dur * R.RATE))
real, R.Rig = R.Rig, Rig
live = [{**plan[0], "knobs": [{"index": 0, "name": "Input", "value": -4.}]}, plan[1], {**plan[2], "knobs": [{"index": 4, "name": "500Hz", "value": -4.4}]}, plan[3]]
r = F.on_pedal(gt, None, live, F.Words({"brilho": -1}), di); R.Rig = real
end = {(s, i): v for s, (n, vs, _) in Rig.state.items() for i, v in vs.items()}; want = {(b["slot"], k["index"]): k["value"] for b in F.moved(live, r["moves"]) for k in b["knobs"]}
check(r["reached"] and all(end[k] == v for k, v in want.items()), "na pedaleira: termina com os mesmos knobs que o resultado promete")
check({l[1] for l in Rig.log} == {0, 1, 2} and Rig.on == [0, 1, 2], "delay nem e montado na medicao"); check(Rig.back, "volta ao patch de antes")
check(Rig.secs > Rig.spent + 60, f"o sinal dura mais que a medicao ({Rig.secs:.0f} s para {Rig.spent:.0f} s)")
# ler um patch recarrega o buffer: o proximo envio ao vivo tem de ser completo
import json, tempfile
with tempfile.TemporaryDirectory() as td:
    gt.AUDITION = Path(td) / "a.json"; gt.AUDITION.write_text(json.dumps({"slot": "A60-1", "start": "A1-1", "blocks": plan})); gt.forget_buffer()
    check(json.loads(gt.AUDITION.read_text()) == {"slot": "A60-1", "start": "A1-1"}, "depois de um reamp, o timbre que tocava e reenviado inteiro")
print("\nTUDO OK" if not bad else f"\n{bad} FALHA(S)"); sys.exit(bool(bad))
