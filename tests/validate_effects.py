"""Valida o que mudou para o firmware 1.7.0 (NAM, orcamento de DSP, IR sob medida) com sinais sinteticos. Nao toca na pedaleira.
Uso: .venv/bin/python tests/validate_effects.py   (sai com erro se algo falhar)"""
import importlib.machinery, importlib.util, sys, tempfile
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.dont_write_bytecode = True
import pedal, irgen, reamp as R

ld = importlib.machinery.SourceFileLoader("guitartone", str(ROOT / "guitartone"))
gt = importlib.util.module_from_spec(importlib.util.spec_from_loader("guitartone", ld)); ld.exec_module(gt)

FAIL = []


def check(ok, msg):
    print(("ok   " if ok else "FALHA ") + msg)
    if not ok: FAIL.append(msg)


rng = np.random.default_rng(7)
use = R.USE


def shape(d): d = np.asarray(d)[use]; return d - d.mean()


def cabf(seed):
    r = np.random.default_rng(seed); pts = np.cumsum(r.normal(0, 3, 12)); f0 = np.geomspace(60, 9000, 12)
    return np.interp(np.log(R.GRID), np.log(f0), pts - pts.mean()) - 20 * np.log10(1 + (R.GRID / 5000)**4)


# ---------- IR ----------
cfg = pedal.ir_defaults()
check(cfg["rate"] == 44100 and cfg["samples"] == 2048 and cfg["bits"] == 24, f"IR padrao 44.1 kHz / 2048 / 24 bit ({cfg})")
worst = 0.0
for s in range(10):
    target = cabf(s)
    h = irgen.make(R.GRID, target)
    got = irgen.response_db(h, 44100, R.GRID)
    worst = max(worst, float(np.abs(shape(got) - shape(target)).max()))
check(worst < 1.0, f"IR reproduz a curva pedida (pior erro 100 Hz-6 kHz {worst:.2f} dB, limite 1)")
e = h**2
check(e[:len(h) // 10].sum() / e.sum() > .9, f"fase minima: {e[:len(h)//10].sum()/e.sum():.0%} da energia nos primeiros 10%")
check(abs(20 * np.log10(np.abs(h).max()) + 1) < .01, "pico normalizado em -1 dBFS")

for n in pedal.IR_TEST_MATRIX["samples"]:
    for rate in pedal.IR_TEST_MATRIX["rate"]:
        hh = irgen.make(R.GRID, cabf(1), rate, n)
        err = float(np.abs(shape(irgen.response_db(hh, rate, R.GRID)) - shape(cabf(1))).max())
        check(len(hh) == n and err < (3.0 if n <= 512 else 1.5), f"IR {n} amostras @ {rate} Hz: erro {err:.2f} dB")

import soundfile as sf
with tempfile.TemporaryDirectory() as td:
    for bits, sub in ((16, "PCM_16"), (24, "PCM_24"), (32, "FLOAT")):
        p = irgen.write(Path(td) / f"ir{bits}.wav", h, 44100, bits)
        info = sf.info(str(p))
        check(info.samplerate == 44100 and info.subtype == sub and info.channels == 1 and info.frames == 2048, f"wav {bits} bit: {info.subtype}, {info.samplerate} Hz")

s24 = irgen.samples24(h)
check(len(s24) == 2048 and max(map(abs, s24)) < 2**23, "amostras de 24 bit para o upload")
from ampero2.ir import ir_image
check(len(ir_image(30, "teste", s24)) == 4 + 32 + 2048 * 4 + 2, "imagem de upload do ampero2 tem o tamanho esperado")

# IR sob medida: a gravacao usou a caixa A (+ uma inclinacao de EQ), o match escolheu a caixa B com EQ.
# caixa B + EQ + residuo tem de recriar a curva da gravacao.
ok = 0
for k in range(20):
    a, b = cabf(100 + k), cabf(200 + k)
    tilt = 3 * np.log2(R.GRID / 1000) * rng.uniform(-1, 1)
    amp = rng.normal(0, 2, len(R.GRID)).cumsum() * .3
    ref = amp + a + tilt
    eq = R.fit_eq(ref, amp + b)
    got = amp + b + R.eq_basis() @ eq
    target = irgen.cab_plus_residual(b + R.eq_basis() @ eq, ref - got)
    hh = irgen.make(R.GRID, target)
    after = amp + irgen.response_db(hh, 44100, R.GRID)
    ok += R.dist(ref, after) < min(R.dist(ref, got), 1.5)
check(ok >= 17, f"IR sob medida aproxima mais que caixa+EQ em {ok}/20 casos sinteticos")

# ---------- DSP ----------
d = pedal.dsp_estimate([{"category": "NAM"}])
check(abs(d["total"] - .78) < 1e-9 and d["fits"], f"NAM sozinho {d['total']:.0%}")
d = pedal.dsp_estimate([{"category": c} for c in ("NAM", "DRV", "DLY", "RVB")])
check(abs(d["total"] - .91) < .011, f"NAM + drive + delay + reverb {d['total']:.0%} (review: ~91%)")
blocks = [{"category": c} for c in ("DYN", "DRV", "NAM", "CAB", "EQ", "MOD", "FREQ", "DLY", "RVB")]
fit, dropped = pedal.fit_budget(blocks, gt.OPTIONAL)
check(pedal.dsp_estimate(fit)["fits"] and dropped and dropped[0]["category"] == "EQ", f"acima do orcamento: tira {[b['category'] for b in dropped]}")
check(pedal.dsp_estimate([{"category": c} for c in ("DYN", "DRV", "AMP", "CAB", "EQ", "MOD", "DLY", "RVB", "FREQ", "WAH", "VOL", "DYN")])["fits"],
      "12 blocos Hotone cabem")

# ---------- NAM ----------
names = {2: "Fender Twin clean A2", 5: "JCM800 2203 A2", 9: "Mesa Dual Rec", 11: "minha captura"}
hits = pedal.nam_matches(names, "drive")
check([h["slot"] for h in hits] == [5, 9], f"NAM por familia (drive): {[(h['slot'], h['family']) for h in hits]}")
check(pedal.nam_matches(names, "drive", "captura")[0]["slot"] == 11, "--nam prefere o nome pedido")
fm9 = {1: "Dumble Ford", 2: "Shiva Clean", 3: "Red XTC", 4: "Diezel VH4", 5: "JVM JS410", 6: "Recto Klon"}
check({h["slot"] for h in pedal.nam_matches(fm9, "drive")} == {3, 4, 5, 6} and [h["slot"] for h in pedal.nam_matches(fm9, "clean")] == [1, 2],
      "familias Bogner/Diezel/JVM reconhecidas pelo nome")
x96 = np.zeros(48000); x96[:4000] = np.random.default_rng(1).normal(0, 1, 4000) * np.exp(-np.arange(4000) / 300)
hc, kept = irgen.convert(x96, 96000)
check(len(hc) == 2048 and kept > .999 and abs(np.abs(hc).max() - 10**(-1/20)) < 1e-9, f"ir-convert: 96 kHz/500 ms -> 2048 a 44.1k, energia {kept:.3%}")


def synth(gain_db, sec=12):
    x, t, sr = np.zeros(sec * gt.SR), 0., gt.SR
    while t < sec - 1.3:
        n = int(1.2 * sr); k = np.arange(n) / sr; f = rng.choice([110, 147, 196, 247])
        x[int(t * sr):int(t * sr) + n] += sum(np.sin(2 * np.pi * f * h * k) / h for h in range(1, 20)) * np.exp(-3 * k); t += .5
    y = np.tanh(x / np.abs(x).max() * 10**(gain_db / 20))
    return np.stack([y, y])


a = gt.analyze(synth(30))
c = a["confidence"]
check(set(c) == {"gain", "delay", "eq_curve"} and all(0 <= v <= 1 for v in c.values()), f"analise traz confianca 0..1: {c}")
check("nao_linear" in a["maps_to"] and "linear" in a["maps_to"], "analise separa nao linear (amp/NAM) de linear (caixa/IR/EQ)")
a["gain"] = "drive"

p = gt.build_plan("t", a, strategy="nam", nam_names=names)
cats = [b["category"] for b in p["blocks"]]
nam = next(b for b in p["blocks"] if b["category"] == "NAM")
check(nam["model"] == "NAM Slot 5" and not nam.get("placeholder"), f"plano NAM usa o slot carregado certo ({nam['model']}: {nam['based_on']})")
check(cats.index("NAM") < cats.index("CAB") and "AMP" not in cats, f"ordem: {cats}")
check(p["dsp"]["fits"] and p["dsp"]["total"] >= .78, f"plano NAM dentro do DSP estimado ({p['dsp']['total']:.0%})")
check(all("confidence" in b for b in p["blocks"]), "todo bloco do plano traz confianca (None = pedido por voce)")

p = gt.build_plan("t", a, strategy="nam", nam_names=None)
check(p["blocks"][[b["category"] for b in p["blocks"]].index("NAM")].get("placeholder") and "nam_todo" in p,
      "sem pedaleira: bloco NAM marcado como faltando + como importar")
try:
    gt.ready(p); check(False, "apply/audition recusam plano com NAM faltando")
except SystemExit:
    check(True, "apply/audition recusam plano com NAM faltando")

p = gt.build_plan("t", a, strategy="nam", nam_names=names, nam_slot=11, drive="Green Drive", reverb=True)
check(next(b for b in p["blocks"] if b["category"] == "NAM")["model"] == "NAM Slot 11", "--nam-slot manda")
check(p["dsp"]["fits"], f"NAM + drive + delay? + reverb cabe ({p['dsp']['total']:.0%}; removidos {p['dsp'].get('removidos', [])})")

pedal.local = lambda: {"nam_library": {"JCM800 Crunch": {"gear_type": "amp_cab"}, "Recto Red": {"gear_type": "amp"}}}
p = gt.build_plan("t", a, strategy="nam", nam_names={1: "JCM800 Crunch"})
check("CAB" not in [b["category"] for b in p["blocks"]], "NAM full rig (amp_cab): plano sem bloco CAB")
p = gt.build_plan("t", a, strategy="nam", nam_names={2: "Recto Red"})
check("CAB" in [b["category"] for b in p["blocks"]], "NAM so de amp: plano com CAB")
check([h["slot"] for h in pedal.nam_matches({1: "Two Rock", 2: "Tweed 5E3 Crnch"}, "clean")] == [1], "Two-Rock reconhecido como limpo")
p = gt.build_plan("t", a)
check(p["strategy"] == "blocks" and "AMP" in [b["category"] for b in p["blocks"]], "estrategia padrao continua amp Hotone")

print(f"\n{'TUDO OK' if not FAIL else f'{len(FAIL)} FALHA(S)'}")
sys.exit(1 if FAIL else 0)
