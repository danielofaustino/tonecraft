"""Valida a Sala de timbre sem pedaleira: volume dos NAM, eco em notas, bypass e troca rapida (so as diferencas).
Uso: .venv/bin/python tests/validate_room.py   (sai com erro se algo falhar)"""
import copy, importlib.machinery, importlib.util, json, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.dont_write_bytecode = True
import beats, pedal


def load(name):
    ld = importlib.machinery.SourceFileLoader(name.replace("-", "_"), str(ROOT / name))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(ld.name, ld)); ld.exec_module(m); return m


gt, ui = load("guitartone"), load("guitarreel-ui")
FAIL = []


def check(ok, msg):
    print(("ok   " if ok else "FALHA ") + msg)
    if not ok: FAIL.append(msg)


def raises(f):
    try: f()
    except ui.Fail: return True
    return False


# ---------- volume dos NAM ----------
prof = {1: {"name": "Alto", "levels": {-6.0: -42.0, 0.0: -38.0, 6.0: -34.0}}, 2: {"name": "Medio", "levels": {0.0: -46.0}},
        3: {"name": "Baixo", "levels": {0.0: -63.0}}}
old = pedal.local
pedal.local = lambda: {}
check(pedal.nam_output(1, "Alto", 0, prof) == (-8.0, "medido"), "NAM alto desce ate a mediana medida")
check(pedal.nam_output(1, "Alto", -6, prof) == (-4.0, "medido"), "usa o nivel medido no Input em uso")
check(pedal.nam_output(3, "Baixo", 0, prof) == (12.0, "medido"), "NAM baixo sobe, limitado a 12 dB")
check(pedal.nam_output(2, "Outro", 0, prof) == (None, None), "slot com outro NAM: a medida velha nao vale")
c = pedal.nam_card(1, "Alto", prof)
check(not c["calibrated"] and c["input"] == 0.0 and len(c["warn"]) == 1, "sem calibracao: avisa do Input e nao do volume")
check(len(pedal.nam_card(9, "Novo", prof)["warn"]) == 2, "sem nada conhecido: dois avisos")
b = {"based_on": "Alto", "knobs": [{"index": 2, "name": "Bass", "value": 60.0}]}
keep = pedal.nam_profiles; pedal.nam_profiles = lambda: prof
gt.level_nam(b, 1); pedal.nam_profiles = keep
check(b["knobs"] == [{"index": 2, "name": "Bass", "value": 60.0}, {"index": 1, "name": "Output", "value": -8.0}], "nam-slot nivela o Output e preserva os outros knobs")
pedal.local = old

# ---------- eco em notas ----------
check(beats.nearest_note(625, 72) == {"note": "1/8.", "ms": 625.0, "off_pct": 0.0}, "625 ms a 72 BPM = 1/8 pontuada")
check(beats.nearest_note(380, 80)["note"] == "1/8" and beats.nearest_note(380, 80)["off_pct"] == 1.3, "380 ms a 80 BPM = 1/8, 1,3% atrasado")
check(beats.nearest_note(870, 60) is None, "longe de qualquer figura: nao inventa")
check(beats.nearest_note(None, 80) is None, "sem eco: nada")

# ---------- troca rapida ----------
k = lambda i, v: {"index": i, "name": "", "value": v}
A = [{"slot": 0, "category": "DRV", "model": "Green Drive", "knobs": [k(0, 50.0), k(1, 40.0)]},
     {"slot": 1, "category": "AMP", "model": "Tweed Lux", "knobs": [k(0, 60.0)]}]
check(gt.changes(A, copy.deepcopy(A)) == [], "A igual a B: nao manda nada")
B = copy.deepcopy(A); B[0]["knobs"][0]["value"] = 70.0
check(gt.changes(A, B) == [("param", 0, 0, "70")], "um knob diferente: um comando")
B = copy.deepcopy(A); B[0]["off"] = True
check(gt.changes(A, B) == [("powers", 1, 0, 1, *[0] * 10)], "bypass: so o liga/desliga")
B = copy.deepcopy(A); del B[0]["knobs"][1]
d = next(p for p in gt.pick_model(gt.catalog(), "DRV", "Green Drive").params if p.index == 1)
check(gt.changes(A, B) == [("param", 0, 1, f"{float(d.default):g}")], "knob que saiu volta ao padrao de fabrica")
B = copy.deepcopy(A); B[1]["model"] = "Tweed Chap"
check(gt.changes(A, B) == [("model", 1, "AMP", "Tweed Chap"), ("param", 1, 0, "60"), ("powers", 1, 1, 1, *[0] * 10)], "outro amp: modelo, knobs e liga/desliga")
check(gt.changes(A, A[:1]) == [("model", 1, "none"), ("powers", 1, 1, *[0] * 11)], "bloco removido: limpa o slot")

# ---------- plano salvo ----------
with tempfile.TemporaryDirectory() as td:
    root, ui.gr.ROOT = ui.gr.ROOT, Path(td)
    try:
        (Path(td) / "tones/t").mkdir(parents=True); f = Path(td) / "tones/t/plan.json"; f.write_text(json.dumps({"name": "t", "blocks": []}))
        dly = {"category": "DLY", "model": "Digital Delay S", "knobs": [{"index": 1, "value": 625}], "sync": {"1": "1/8."}, "off": True}
        ui.save_plan("t", [dly], 72); p = json.loads(f.read_text())
        check(p["blocks"][0]["off"] is True and p["blocks"][0]["sync"] == {"1": "1/8."} and p["bpm"] == 72 and p["dsp"]["total"] > 0, "bypass, nota, BPM e DSP ficam no plano")
        check(raises(lambda: ui.save_plan("t", [{**dly, "sync": {"1": "1/7"}}])), "nota invalida e recusada")
        check(raises(lambda: ui.save_plan("t", [dly], 9000)), "BPM absurdo e recusado")
    finally: ui.gr.ROOT = root
check(raises(lambda: ui.api("tone/live", {"tone": "x", "blocks": []})), "edicao ao vivo sem timbre tocando e recusada")

# ---------- caixas e IRs ja medidos ----------
with tempfile.TemporaryDirectory() as td:
    root, ui.gr.ROOT = ui.gr.ROOT, Path(td)
    try:
        check(ui.cabs_state() == {"cabs": False}, "nunca mediu: pede para medir")
        (Path(td) / "cabs.json").write_text(json.dumps({"irs": {"1": "V30"}, "cabs": []})); check(ui.cabs_state()["cabs_old"] is False, "ja mediu: nao pede de novo")
        dev = lambda irs: (Path(td) / "pedal.json").write_text(json.dumps({"device": {"irs": irs}}))
        dev({"1": "V30"}); check(ui.cabs_state()["cabs_old"] is False, "mesmos IRs: a medicao continua valendo")
        dev({"1": "V30", "2": "Novo"}); check(ui.cabs_state()["cabs_old"] is True, "IR novo na pedaleira: avisa que precisa medir")
    finally: ui.gr.ROOT = root

# ---------- favoritos ----------
with tempfile.TemporaryDirectory() as td:
    cfg, ui.gr.CONFIG = ui.gr.CONFIG, Path(td) / "config.json"
    try:
        ui.gr.CONFIG.write_text('{"camera": "x"}'); fav = lambda p, on: ui.api("patch/fav", {"patch": p, "on": on})["favs"]
        fav("A10-1", True); fav("A2-3", True)
        check(fav("A2-3", True) == ["A2-3", "A10-1"], "favoritos na ordem da pedaleira, sem repetir")
        check(fav("A10-1", False) == ["A2-3"] and json.loads(ui.gr.CONFIG.read_text()) == {"camera": "x", "fav_patches": ["A2-3"]}, "tirar a estrela guarda o resto da configuracao")
        check(raises(lambda: fav("A99-1", True)), "patch que nao existe e recusado")
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(8) as ex: list(ex.map(lambda i: fav(f"A{i}-1", True), range(1, 41)))
        check(len(ui.gr.cfg()["fav_patches"]) == 41, "varios cliques ao mesmo tempo: nenhum se perde")
    finally: ui.gr.CONFIG = cfg

# ---------- acabamento e voce tocando na hora ----------
import numpy as np, dynamics
rng = np.random.default_rng(1); play = lambda s, lvl: rng.normal(0, 10**(lvl / 20), int(48000 * s)); why = dynamics.unplayable
check(why(play(12, -28)) is None, "12 s tocando: serve")
check("quase não" in why(play(12, -80)) and "menos de 4" in why(np.r_[play(2, -28), np.zeros(48000 * 10)]) and "parou" in why(play(2, -28)), "muda, curta ou interrompida: recusa e diz por que")
check("estourou" in why(np.clip(play(12, 0) * 3, -1, 1)), "estourada: recusa e diz o que baixar")
with tempfile.TemporaryDirectory() as td:
    keep = ui.gr.ROOT, ui.gr.TAKES, pedal.LOCAL; ui.gr.ROOT, ui.gr.TAKES, pedal.LOCAL = Path(td), Path(td) / "takes", Path(td) / "pedal.json"
    try:
        blocks = [{"slot": 0, "category": "AMP", "model": "Marshell 45", "knobs": []}, {"slot": 1, "category": "CAB", "model": "UK Green 4x12", "knobs": []}]
        for n, extra in (("Clone", {"analysis": {"gain": "crunch"}}), ("Do_zero", {})):
            d = Path(td) / "tones" / n; d.mkdir(parents=True); (d / "plan.json").write_text(json.dumps({"name": n, "blocks": blocks, **extra}))
        was = (Path(td) / "tones/Clone/plan.json").read_text(); ask = lambda tone="Clone", **k: ui.api("tone/finish", {"tone": tone, "blocks": blocks, **k})
        gate = lambda r: next(i for i in r["items"] if i["key"] == "gate")
        check(gate(ask())["need"] == "cal", "sem calibrar: o gate pede a calibracao")
        pedal.LOCAL.write_text(json.dumps({"gate_cal": {"Smooth Gate": [[5, -95], [25, -80], [50, -62]]}, "gate_cal_at": "2026-12-16"}))
        check(gate(ask())["need"] == "take", "calibrado, mas ninguem tocou: pede para tocar")
        check(raises(lambda: ui.take_of({"tone": "Clone", "take": "toque"})) and raises(lambda: ui.take_of({"tone": "../x", "take": "toque"})), "medir sem ter tocado, ou com nome invalido: recusa")
        x = np.zeros((48000 * 15, 10), "<f4"); x[:, 6] = np.r_[play(3, -80), play(12, -28)]; d = Path(td) / "tones/Clone/toque"; d.mkdir(); x.tofile(d / "audio.f32")
        check(ui.take_of({"tone": "Clone", "take": "toque"}) == d.resolve() and gate(ask())["need"] is None, "depois de tocar: a medida usa essa gravacao e o gate e liberado")
        r = ask(add=["cuts", "gate"])
        check(r["done"] == ["cuts", "gate"] and r["blocks"][0]["model"] == "Smooth Gate" and not {"cuts", "gate"} & {i["key"] for i in r["items"]}, "adicionar devolve a corrente nova e o que ainda falta")
        check((Path(td) / "tones/Clone/plan.json").read_text() == was, "sugerir e adicionar nao gravam nada")
        check(raises(lambda: ask("Do_zero")) and raises(lambda: ask(add=["limiter"])) and raises(lambda: ui.api("tone/finish", {"tone": "Clone", "blocks": "x"})), "timbre que nao e clone, item ou corrente invalidos: recusa")
        on, ui.plugged = ui.plugged, lambda: False
        check(raises(lambda: ui.api("tone/play", {"tone": "Clone"})) and raises(lambda: ui.api("tone/gatecal", {})), "pedaleira desligada: nao grava nem calibra"); ui.plugged = on
    finally: ui.gr.ROOT, ui.gr.TAKES, pedal.LOCAL = keep

# ---------- nomes globais da tela ----------
# os arquivos de ui/ dividem o mesmo espaco de nomes: uma funcao repetida apaga a outra sem avisar (2026-12-16: a Sala apagou a camera e as ondas)
import re
seen, rep, R = {}, [], Path(__file__).resolve().parent.parent / "ui"
for f in [R / "index.html", *sorted(R.glob("*.js"))]:
    t = f.read_text()
    if f.suffix == ".html": t = "\n".join(re.findall(r"<script>(.*?)</script>", t, re.S))
    for n in re.findall(r"^(?:async )?(?:function\*?|const|let|var|class) +(\w+)", t, re.M):
        if n in seen: rep.append(f"{n}: {seen[n]} e {f.name}")
        seen[n] = f.name
check(len(seen) > 100 and not rep, f"nenhum nome global repetido entre os arquivos da tela {rep or ''}")

print(f"\n{'TUDO OK' if not FAIL else f'{len(FAIL)} FALHA(S)'}")
sys.exit(1 if FAIL else 0)
