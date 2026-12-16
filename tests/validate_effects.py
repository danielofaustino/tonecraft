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

# ---------- gate / compressor / reverb / perfil dos NAM (2026-12-03) ----------
import dynamics as DY
sys.path.insert(0, str(ROOT / "tests")); import fx_fixtures as FX
sr = 44100
# high gain com chiado: notas saturadas + ruido constante a -60 dBFS (relativo ao pico)
clean_notes = FX.notes(12, seed=9)
hg = np.tanh(6 * FX.norm(clean_notes)) * .5
noise = np.random.default_rng(1).normal(0, 10**(-60 / 20), len(hg))
x = hg + noise
fl, pl = DY.noise_and_play(x, sr)
thr = DY.gate_threshold_db(fl, pl)
y = DY.simulate_gate(x, sr, thr)
quiet = DY.frame_db(hg, sr) < -70          # trechos sem nota
red = float(np.mean(DY.frame_db(x, sr)[quiet]) - np.mean(DY.frame_db(y, sr)[quiet]))
check(red > 20, f"gate: ruido nos silencios cai {red:.1f} dB (limite 20); limiar {thr} dBFS, ruido {fl}, tocando {pl}")
# decaimento conhecido: uma nota longa (cai 40 dB em ~2.3 s) nao pode encurtar mais de 10%
k = np.arange(int(3 * sr)) / sr
note = np.sin(2 * np.pi * 196 * k) * np.exp(-4 * k) * .5 + np.random.default_rng(2).normal(0, 10**(-60 / 20), len(k))
d0, d1 = DY.decay_time(note, sr, 40), DY.decay_time(DY.simulate_gate(note, sr, thr), sr, 40)
check(d1 >= .9 * d0, f"gate: nota que cai 40 dB em {d0:.2f} s continua {d1:.2f} s (encurta {100*(1-d1/d0):.0f}%, limite 10%)")
cp = DY.comp_plan("clean", 6.5, 3.0)
check(cp and cp["role"] == "COMP" and DY.comp_plan("drive", 6.5, 3.0) is None and DY.comp_plan("clean", 11, 9) is None,
      f"compressor so em limpo comprimido (Sustain {cp and cp['knobs']['Sustain']})")
blocks = [{"category": "DYN", "role": "GATE"}, {"category": "DYN", "role": "COMP"}, {"category": "NAM"}, {"category": "EQ"},
          {"category": "MOD"}, {"category": "DLY"}, {"category": "RVB"}, {"category": "FREQ"}, {"category": "FREQ"}]
kept, dropped = DY.fit_budget(blocks)
check([DY.role(b) for b in dropped][:2] == ["MOD", "COMP"] and any(DY.role(b) == "GATE" for b in kept),
      f"DSP apertado: sai {[DY.role(b) for b in dropped]}, gate fica")
dry = FX.notes(20)
r0 = gt.find_reverb(FX.norm(dry))[0]
check(r0 is None or r0 < gt.REVERB_MIN_RT, f"reverb: seco -> {r0}")
for rt in (.8, 1.5, 2.5):
    est = gt.find_reverb(FX.norm(FX.reverb(dry, rt)))[0]
    check(est is not None and abs(est - rt) / rt < .25, f"reverb: RT60 {rt} s estimado {est} s (erro < 25%)")
# perfil dos NAM: o slot cujo perfil e a propria referencia tem de ganhar
ref_l = np.array(cabf(42)); ref_c = np.array([9.5, 2.4])
profiles = {s_: {0.0: {"ltas": list(ref_l + cabf(s_) * (s_ != 7)), "char": list(ref_c + (0 if s_ == 7 else 3))}} for s_ in range(1, 11)}
rk = R.rank_nams(ref_l, ref_c, profiles, lambda s_: True, [])
check(rk[0]["slot"] == 7, f"perfil: NAM certo em 1o (slot {rk[0]['slot']}, nota {rk[0]['total']})")
cabs = [{"category": "CAB", "model": "c1", "label": "c1", "db": [0.0] * len(R.GRID)}]
mix = {1: {0.0: {"ltas": list(ref_l), "char": list(ref_c)}}, 2: {0.0: {"ltas": list(ref_l + .1), "char": list(ref_c + .2)}}}
rk = R.rank_nams(ref_l, ref_c, mix, lambda s_: s_ == 1, cabs)
check(rk[0]["slot"] == 2 and rk[0].get("preferred_amp_only"), "empate: prefere NAM so de amp (IR corrige o resto)")

# ---------- acabamento: sugestoes depois de clonar ----------
from types import SimpleNamespace as NS
cat = gt.catalog(); CAL = {m: [[5, -95], [25, -80], [50, -62], [75, -45]] for m in ("Smooth Gate", "AI Gate")}; NZ = {"floor_db": -82.0, "play_db": -30.0, "take": "t"}
B = lambda c, m, **k: {"category": c, "model": m, "knobs": [{"index": i, "name": "", "value": v} for i, v in k.pop("knobs", {}).items()], **k}
base = [B("AMP", "Marshell 45"), B("CAB", "UK Green 4x12"), B("EQ", "Graphic EQ"), B("DLY", "Digital Delay S")]
sug = lambda g, bl=base, nz=NZ, cal=CAL, **a: DY.suggest({"gain": g, **a}, bl, cat, nz, cal)
grp = lambda s, g: [i["key"] for i in s if i["group"] == g]
s = {g: sug(g) for g in ("clean", "crunch", "drive")}
check(grp(s["clean"], "rec") == ["cuts", "comp"] and "gate" in grp(s["clean"], "opt"), "limpo: cortes e compressor recomendados, gate opcional")
check(grp(s["crunch"], "rec") == ["cuts", "gate"] and "comp" in grp(s["crunch"], "opt"), "crunch: cortes e gate recomendados, compressor opcional")
check(grp(s["drive"], "rec") == ["cuts", "gate"] and "comp" not in [i["key"] for i in s["drive"]], "drive: gate e cortes, sem compressor")
check(all(i["what"] and i["why"] and i["place"] and i["dsp"] is not None for x in s.values() for i in x), "todo item explica o que faz, por que, onde fica e quanto gasta")
full = [B("DYN", "Fast Gate"), B("DYN", "Squeezer"), *base[:1], B("CAB", "UK Green 4x12", knobs={3: 80.0, 4: 8000.0}), B("DYN", "Pristine Boost"), B("RVB", "Small Plate")]
check(sug("crunch", full) == [], "o que a corrente ja tem nao e sugerido")
check([i["set"]["knobs"] for i in sug("drive", [B("NAM", "NAM Slot 1"), B("IR", "User IR 4", knobs={5: 80.0})]) if i["key"] == "cuts"] == [{"6": ["High Cut", 8000.0]}], "IR com um corte ja feito: so mexe no que esta aberto")
check("cuts" not in [i["key"] for i in sug("drive", [B("NAM", "NAM Slot 1")])], "NAM sem caixa na corrente: nao sugere cortes")
need = lambda s: next(i["need"] for i in s if i["key"] == "gate")
check(need(sug("drive", cal={})) == "cal" and need(sug("drive", nz=None)) == "take" and need(sug("drive")) is None, "gate: pede calibrar, depois pede tocar, depois libera")
check(need(sug("drive", nz={"floor_db": -55.0, "play_db": -30.0, "take": "t"})) == "noisy", "ruido a 25 dB do toque: gate recusado")
k, lv = DY.gate_knob("AI Gate", -82.0, -30.0, CAL["AI Gate"])
check(-79 <= lv <= -60, f"limiar acima do ruido e 30 dB abaixo do toque (knob {k:g}, fecha em {lv} dBFS)")
new, done, left = DY.finish({"gain": "crunch"}, base, cat, ["gate", "comp", "cuts", "boost", "reverb"], NZ, CAL)
check([b["model"] for b in new] == ["Smooth Gate", "Comprosso", "Marshell 45", "UK Green 4x12", "Graphic EQ", "Micro Boost", "Digital Delay S", "Small Plate"] and not left, "todos juntos: cada um no seu lugar")
check(new[5].get("off") is True and len(base) == 4 and not base[1]["knobs"], "boost entra desligado e a corrente original nao muda")
check(sorted((k["name"], k["value"]) for k in new[3]["knobs"]) == [("Hi Cut", 8000.0), ("Low Cut", 80.0)], "cortes entram nos knobs da caixa, sem bloco novo")
nam = [B("NAM", "NAM Slot 1"), B("DRV", "Green Drive"), B("DLY", "Digital Delay S"), B("RVB", "Small Plate"), B("CAB", "UK Green 4x12"), B("EQ", "Graphic EQ")]
new, done, left = DY.finish({"gain": "crunch"}, nam, cat, ["comp", "boost", "gate", "cuts"], NZ, CAL)
check(done == ["cuts", "gate", "comp"] and [x[0] for x in left] == ["Boost para solo"] and "DSP" in left[0][1], f"DSP em 93%: entram por prioridade e diz o que ficou de fora ({left})")
new, done, left = DY.finish({"gain": "drive"}, base + [B("EQ", "Guitar EQ 1")] * 8, cat, ["cuts", "gate"], NZ, CAL)
check(done == ["cuts"] and "12 blocos" in left[0][1], "12 blocos em uso: so os cortes entram")
cp = next(i for i in sug("clean", crest_db=6.5, level_spread_db=3.0) if i["key"] == "comp")
check(cp["block"]["model"] == "Blue Sustainer" and cp["block"]["knobs"][0]["value"] == 60.0, "gravacao limpa comprimida: Sustain calculado dela")
pl = gt.build_plan("t", {"gain": "clean", "gain_score": 0, "gain_confidence": 1, "crest_db": 6.5, "level_spread_db": 3.0, "active_seconds": 40, "delay_ms": None, "noise": NZ})
check(not [b for b in pl["blocks"] if b["category"] == "DYN"] and not pl.get("avisos"), "clonar nao poe gate nem compressor sozinho")

# ---------- calibracao do gate, com um gate de mentira ----------
sr = 48000; ramp = DY.sweep(sr)
def fake(th, shift=0, hiss=1e-5):      # gate ideal de limiar conhecido (RMS), captura a partir de qualquer ponto
    e = np.repeat(DY.frame_db(ramp, sr, 5), sr // 200)[:len(ramp)]; y = np.where(e > th, ramp, 0) if th is not None else ramp
    return np.roll(y * 3, shift) + np.random.default_rng(3).normal(0, hiss, len(ramp))
err = [abs(DY.close_level(fake(th, sh), sr) - th) for th in (-35, -50, -65, -80) for sh in (0, 70000, 200000)]
check(max(err) < 1.5, f"calibracao acha o limiar com erro de ate {max(err):.1f} dB (limite 1.5), comece a captura onde comecar")
check(DY.close_level(fake(-10), sr, top_ref=DY.sweep_top(fake(None))) is None, "gate que nem abriu nao vira medida")
def raises(f):
    try: f()
    except (ValueError, SystemExit): return True
    return False
check(raises(lambda: DY.gate_curve([(5, -60), (25, -60), (50, -59)])) and raises(lambda: DY.gate_curve([(5, None), (25, -70), (50, -60)])), "limiar que nao acompanha o knob: nada e guardado")
import contextlib
class FakeRig:                          # troca so o que fala com a pedaleira
    def __init__(self, *_): self.th, self.on, self.i, self.drift = 30, False, 0, 0
    @contextlib.contextmanager
    def session(self): yield self
    @contextlib.contextmanager
    def playing(self, x): yield None, None
    def power(self, s): self.on = bool(s)
    def set_model(self, *a): self.idx = next(p.index for p in cat.find("DYN", a[2]).params if p.name == "Threshold")
    def cmd(self, *a): self.th = float(a[3]) if a[2] == self.idx else self.th
    def grab(self, *a): self.i += 1; return fake(-95 + self.th * .9 + self.drift * self.i if self.on else None, 1000 * self.i)
keep = R.Rig; R.Rig = FakeRig
with contextlib.redirect_stderr(None):
    cal = R.measure_gates(gt, None, ["AI Gate", "Smooth Gate"])
    class Drift(FakeRig):
        def __init__(self, *_): super().__init__(); self.drift = 1.5
    R.Rig = Drift; bad = raises(lambda: R.measure_gates(gt, None, ["AI Gate"]))
R.Rig = keep
worst = max(abs(v - (-95 + k * .9)) for c in cal.values() for k, v in c)
check(set(cal) == {"AI Gate", "Smooth Gate"} and worst < 1.5, f"curva guardada bate com o gate simulado (pior erro {worst:.1f} dB): {cal['AI Gate']}")
check(bad, "segunda medida diferente: nada e guardado")
with tempfile.TemporaryDirectory() as td:
    def rec(name, play, rest, at):
        n = np.random.default_rng(5).normal(0, 1, 48000 * 15); n[:48000 * 3] *= 10**(rest / 20); n[48000 * 3:] *= 10**(play / 20)
        x = np.zeros((len(n), 10), "<f4"); x[:, 6] = n; d = Path(td) / name; d.mkdir(); x.tofile(d / "audio.f32"); import os; os.utime(d / "audio.f32", (at, at)); return d / "audio.f32"
    a_, b_ = rec("take", -28, -80, 100), rec("toque", -90, -90, 200)
    got = DY.newest_dry([a_, b_])
    check(got["take"] == "take" and abs(got["floor_db"] + 80) < 1 and abs(got["play_db"] + 28) < 1, f"ruido e toque medidos, pulando a gravacao em que ninguem tocou ({got})")

# ---------- nivel e calibracao dos NAM (2026-12-04) ----------
import json as _j
with tempfile.TemporaryDirectory() as td:
    def nam(path, loud, dbu):
        Path(path).write_text(_j.dumps({"architecture": "SlimmableContainer", "metadata": {"loudness": loud, "input_level_dbu": dbu}}))
        return str(path)
    lib = {"Plexi Hot": {"file": nam(f"{td}/a.nam", -10.6, 12.2), "slot_name": "PX45 Hot High In"},
           "Two Rock":  {"file": nam(f"{td}/b.nam", -29.9, None), "slot_name": "Two Rock Studio"},
           "JCM a":     {"file": nam(f"{td}/c.nam", -15.4, None), "slot_name": "JCM800 2203_4x12"},
           "JCM b":     {"file": nam(f"{td}/d.nam", -21.4, None), "slot_name": "JCM800 2203_4x12"}}
    old = pedal.local
    pedal.local = lambda: {"nam_library": lib}
    v, why, c = pedal.nam_input("PX45 Hot High In")
    check(abs(v - (14.5 - 12.2)) < .05 and why and c < .5, f"calibrada: Input {v:+g} dB = escala da Ampero (14,5 dBu, provisoria) - 12,2 dBu da captura")
    check(pedal.nam_input("Two Rock Studio", -3)[0] == -3, "sem calibracao: Input fica o do perfil")
    pedal.local = lambda: {"nam_library": lib, "input_fullscale_dbu": 18.0}
    check(pedal.nam_input("PX45 Hot High In")[0] == 5.8 and pedal.input_fullscale()[2] > .8, "valor medido em pedal.json substitui o provisorio")
    o1, o2 = pedal.nam_output_from_meta("PX45 Hot High In"), pedal.nam_output_from_meta("Two Rock Studio")
    check(o1 == -7.4 and o2 == 11.9, f"Output pelo loudness: {o1:+g} dB (alto) e {o2:+g} dB (baixo) para -18")
    check(pedal.nam_meta("JCM800 2203_4x12") == {}, "nome cortado igual em 2 capturas: nao chuta qual e")
    pedal.local = old
tr = pedal.nam_output_trims({1: -40.0, 2: -36.0, 3: -58.0, 4: -42.0})
check(tr[1] == 0.0 and tr[2] == -4.0 and tr[3] == 12.0 and tr[4] == 2.0, f"nivelamento pela mediana medida, limitado a 12 dB: {tr}")
import urllib.parse as _u
import tone3000 as _T
qc = dict(_u.parse_qsl(_u.urlparse(_T.authorize_url("t3k_pub_exemplo0123456789", "http://127.0.0.1:1/c", "nam", True)).query))
check(qc.get("calibrated") == "true", "TONE3000: filtro so calibradas no catalogo de NAM")

print(f"\n{'TUDO OK' if not FAIL else f'{len(FAIL)} FALHA(S)'}")
sys.exit(1 if FAIL else 0)
