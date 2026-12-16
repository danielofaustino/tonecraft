"""Valida editar, criar e gravar patches pela Sala, com uma pedaleira de mentira (tests/fake_pedal.py): nada pode se perder no patch.
Uso: .venv/bin/python tests/validate_patches.py   (sai com erro se algo falhar)"""
import argparse, contextlib, copy, importlib.machinery, importlib.util, io, json, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]; sys.dont_write_bytecode = True
import fake_pedal as F


def load(name):
    ld = importlib.machinery.SourceFileLoader(name.replace("-", "_"), str(ROOT / name))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(ld.name, ld)); ld.exec_module(m); return m


gt, ui = load("guitartone"), load("guitarreel-ui")
from ampero2 import patch, protocol
FAIL, CAT, ix = [], gt.catalog(), protocol.patch_index


def check(ok, msg):
    print(("ok   " if ok else "FALHA ") + msg)
    if not ok: FAIL.append(msg)


def run(f, **kw):
    """Roda um comando do guitartone; devolve (texto, erro)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try: f(argparse.Namespace(**kw))
        except SystemExit as e: return out.getvalue(), str(e)
    return out.getvalue(), None


on, rig = [1] * 5, None
REF = [(0, "DYN", "Fast Gate", {}, on), (2, "DRV", "Green Drive", {0: [70, 23, 70, 70, 70], 1: 15}, [1, 0, 1, 1, 1]), (3, "AMP", "Tweed Lux", {0: 60}, on),
       (4, "IR", "User IR 2", {}, on), (8, "DLY", "Ping-Pong", {1: 4.0}, on)]           # buracos em 1 e 5-7; eco em Sync (Time = 4)


def fresh(td, **kw):
    """Pedaleira nova + pastas temporarias para o guitartone e o servidor."""
    global rig
    for m in (gt, ui.gr): m.ROOT = Path(td)
    gt.TONES, gt.BACKUPS, gt.AUDITION = Path(td) / "tones", Path(td) / "backups", Path(td) / ".audition.json"
    imgs = {ix("A58-5"): F.image(ix("A58-5"), "VLUX REF", REF, 79, CAT), ix("A1-1"): F.image(0, "Outro", [(0, "AMP", "Tweed Lux", {}, on)], 120, CAT)}
    rig = F.Pedal(gt, imgs, **kw); return rig


plan_of = lambda t: json.loads((gt.TONES / t / "plan.json").read_text())
save = lambda t, blocks: ui.save_plan(t, blocks)
stored = lambda lab: patch.parse_image(rig.store[ix(lab)])
opened = lambda o: json.loads(next(l for l in o.splitlines() if l.startswith("PATCH "))[6:])
APPLY = dict(write=True, overwrite=False, update=False, force_firmware=False)

for sel in (True, False):       # nao sabemos se salvar em outro slot seleciona ele: tem que funcionar dos dois jeitos
    with tempfile.TemporaryDirectory() as td:
        print(f"--- salvar seleciona o destino: {sel}"); fresh(td, save_selects=sel); orig = rig.store[ix("A58-5")]
        o, e = run(gt.cmd_patch_open, patch="A58-5"); r = opened(o); t = r["tone"]; p = plan_of(t)
        check(not e and r["live"] and r["start"] == "A1-1" and not r["draft"] and not r["tweaked"], "abre o patch e ja fica tocando")
        check([b["slot"] for b in p["blocks"]] == [0, 2, 3, 4, 8], "os buracos da corrente ficam onde estavam")
        check(p["source"]["blocks"][1]["scenes"] == {"0": [70, 23, 70, 70, 70]}, "sabe quais knobs mudam por cena")
        check(p["bpm"] == 79, "andamento do patch")
        save(t, p["blocks"]); q = plan_of(t)
        check(gt.same_blocks(q["blocks"], p["source"]["blocks"]), "salvar sem mexer nao muda nada (nem o delay em Sync, nem o User IR fora da lista)")
        check(gt.changes(q["source"]["blocks"], q["blocks"]) == [], "sem mexer: nenhum comando")

        b = copy.deepcopy(q["blocks"]); b[2]["knobs"][0]["value"] = 42.0; save(t, b); rig.log.clear()
        o, e = run(gt.cmd_audition, plan=str(gt.TONES / t / "plan.json"), stop=False, live=True)
        check(not e and [x for x in rig.log if x[0] in ("param", "model", "powers")] == [("param", "3", "0", "42")], "ao vivo: um knob, um comando")
        check(rig.store[ix("A58-5")] == orig, "ouvir nao grava nada")
        o, e = run(gt.cmd_apply, plan=str(gt.TONES / t / "plan.json"), dest="A58-5", name="VLUX REF", **APPLY)
        check(e and "--update" in e and rig.store[ix("A58-5")] == orig, "atualizar o proprio patch exige confirmacao propria")
        o, e = run(gt.cmd_apply, plan=str(gt.TONES / t / "plan.json"), dest="A58-5", name="VLUX 2", **{**APPLY, "update": True})
        new, old = stored("A58-5"), patch.parse_image(orig)
        check(not e and "APLICADO" in o, "grava por cima do proprio patch" + (f" ({e})" if e else ""))
        check([i for i in range(F.SIZE) if rig.store[ix("A58-5")][i] != orig[i] and not 34 <= i < 51 and not any(i - (256 + 1200 * s + 300) in range(4) for s in range(5))] == [] and [new.param(i, 3, 0) for i in range(5)] == [42] * 5,
              "so o nome e aquele knob mudaram no patch inteiro, e o knob mudou nas 5 cenas")
        check(new.param(1, 2, 0) == 23 and new.powers == old.powers, "a cena 2 continua com o drive dela")
        check(len(list(gt.BACKUPS.glob("A58-5-*.bin"))) == 1 and next(gt.BACKUPS.glob("A58-5-*.bin")).read_bytes() == orig, "backup do patch de antes")
        check(json.loads(gt.AUDITION.read_text())["slot"] == "A58-5" and plan_of(t)["source"]["name"] == "VLUX 2" and not plan_of(t)["edited"], "continua tocando, ja com a base nova")

        # knob que muda por cena, bypass e troca de bloco
        b = copy.deepcopy(plan_of(t)["blocks"]); b[1]["off"] = True; b[0]["off"] = True; save(t, b); src = plan_of(t)["source"]
        check(src["blocks"][1]["own"] == {"0": [2]} and src["blocks"][1]["own_on"] == [2] and "own" not in src["blocks"][0], "sabe quais cenas tem ajuste proprio")
        rig.log.clear(); o, e = run(gt.cmd_apply, plan=str(gt.TONES / t / "plan.json"), dest="A33-1", name="BYPASS", **APPLY); c = stored("A33-1")
        check(not e and [r[0] for r in c.powers] == [0] * 5 and len([x for x in rig.log if x[0] == "powers"]) == 1, "desligar um bloco igual em todas as cenas vale para as 5, com um comando" + (f" ({e})" if e else ""))
        check([r[2] for r in c.powers] == [0] * 5, "desligar o drive: as cenas que acompanham a 1 vao junto e a 2 continua desligada")
        check(json.loads(next(l for l in o.splitlines() if l.startswith("APLICADO "))[9:])["scenes"] == ["Green Drive ligado (cena 2)"], "avisa que a cena 2 tem o proprio liga/desliga")
        f, pl = gt.tones_of("A33-1")[0]; pl["source"] = src; f.write_text(json.dumps(pl))      # volta a ser o A58-5 para os proximos testes
        b = copy.deepcopy(plan_of(t)["blocks"]); b[0].pop("off"); b[1].pop("off"); b[1]["knobs"][0]["value"] = 55.0; b = [x for x in b if x["category"] != "DLY"]
        b.append({"slot": 9, "category": "RVB", "model": "Small Plate", "knobs": []}); save(t, b)
        o, e = run(gt.cmd_apply, plan=str(gt.TONES / t / "plan.json"), dest="A33-2", name="COPIA", **APPLY); c = stored("A33-2")
        check(not e and c.header.name == "COPIA" and c.slot_codes[8] is None and c.slot_codes[9] is not None, "copia em slot vazio, com bloco a menos e bloco a mais" + (f" ({e})" if e else ""))
        check(stored("A58-5").header.name == "VLUX 2" and stored("A58-5").slot_codes[8] is not None, "o original fica como estava")
        check(json.loads(next(l for l in o.splitlines() if l.startswith("APLICADO "))[9:])["scenes"] == ["Green Drive Gain (cena 2)"] and [c.param(i, 2, 0) for i in range(5)] == [55, 23, 55, 55, 55], "o ganho muda nas cenas que acompanham a 1; a cena 2 fica com o dela, e o programa avisa")
        check(c.tempos == old.tempos and c.footswitches == old.footswitches, "a copia leva andamento e footswitches")
        check(plan_of(t)["source"]["patch"] == "A33-2", "a proxima gravacao vai para a copia")

        # seguranca
        o, e = run(gt.cmd_apply, plan=str(gt.TONES / t / "plan.json"), dest="A1-1", name="X", **APPLY)
        check(e and "A1-1 tem conteudo" in e and stored("A1-1").header.name == "Outro", "nao grava em slot ocupado sem confirmar")
        rig.store[ix("A33-2")] = F.image(ix("A33-2"), "MEXIDO", REF[:2], 79, CAT); rig.go(0)
        b = copy.deepcopy(plan_of(t)["blocks"]); b[2]["knobs"][0]["value"] = 11.0; save(t, b)
        o, e = run(gt.cmd_apply, plan=str(gt.TONES / t / "plan.json"), dest="A33-2", name="X", **{**APPLY, "update": True})
        check(e and "mudou na pedaleira" in e and stored("A33-2").header.name == "MEXIDO", "patch trocado por outro programa: recusa em vez de misturar")

        # ajustes feitos na pedaleira, rascunho e volta
        rig.go(ix("A58-5")); rig.amp("param", 3, 0, 99); gt.AUDITION.unlink(missing_ok=True)
        o, e = run(gt.cmd_patch_open, patch="atual"); r = opened(o); p = plan_of(r["tone"])
        check(r["slot"] == "A58-5" and r["tweaked"] and p["blocks"][2]["knobs"][0]["value"] == 99 and p["source"]["blocks"][2]["knobs"][0]["value"] == 42, "patch atual: traz o ajuste que ainda nao estava salvo")
        o, e = run(gt.cmd_patch_open, patch="A58-5"); r = opened(o)
        check(r["draft"] and plan_of(r["tone"])["blocks"][2]["knobs"][0]["value"] == 42, "reabrir mostra o que esta guardado e avisa do rascunho")
        run(gt.cmd_audition, plan=str(gt.TONES / r["tone"] / "plan.json"), stop=False, live=False); rig.amp("param", 3, 0, 5)
        o, e = run(gt.cmd_audition, plan=None, stop=True, live=False)
        check(not e and patch.parse_image(bytes(rig.buf)).param(0, 3, 0) == 42 and not gt.AUDITION.exists(), "parar de ouvir larga os ajustes e volta ao patch guardado")

        # do zero e sem pedaleira
        o, e = run(gt.cmd_new, name="Meu timbre limpo", start="limpo", dest="A33-5"); t = o.split("NOVO ")[1].strip()
        check(plan_of(t)["dest"] == "A33-5" and [b["category"] for b in plan_of(t)["blocks"]] == ["AMP", "CAB", "RVB"], "timbre do zero com ponto de partida")
        o, e = run(gt.cmd_apply, plan=str(gt.TONES / t / "plan.json"), dest="A33-5", name="LIMPO", **APPLY)
        check(not e and stored("A33-5").header.name == "LIMPO" and plan_of(t)["source"]["patch"] == "A33-5", "grava o novo e passa a ser aquele patch" + (f" ({e})" if e else ""))
        o, _ = run(gt.cmd_new, name="Meu timbre limpo", start="vazio", dest=None); check(o.strip() == "NOVO Meu_timbre_limpo_2", "nome repetido nao apaga o outro")
        gt.midi_card = lambda: None; d = gt.BACKUPS / "20260101-000000"; d.mkdir(); (d / "resumo.json").write_text('{"vazios": []}'); (d / "A1-1.bin").write_bytes(rig.store[0])
        o, e = run(gt.cmd_patch_open, patch="A1-1"); r = opened(o)
        check(not e and not r["live"] and r["read"] == "backup", "sem pedaleira: abre pelo backup")
        o, e = run(gt.cmd_patch_open, patch="atual"); check(e and "ligue a pedaleira" in e, "sem pedaleira: nao inventa o patch atual")

# pedal de expressao no Volume, com o calcanhar para baixo: a leitura traz 0 na cena 1, mas o guardado e 100
with tempfile.TemporaryDirectory() as td:
    print("--- pedal de expressao"); fresh(td, exp=0.0)
    rig.store[ix("A1-2")] = F.image(1, "EXP", [(0, "VOL", "Volume", {0: 100}, on), (1, "AMP", "Tweed Lux", {0: 60}, on)], 120, CAT); orig = rig.store[1]
    o, e = run(gt.cmd_patch_open, patch="A1-2"); r = opened(o); p = plan_of(r["tone"])
    check(p["blocks"][0]["knobs"][0]["value"] == 100 and p["source"]["blocks"][0]["exp"] == [0] and "exp" not in p["blocks"][0], "mostra o volume guardado, nao a posicao do pedal")
    gt.AUDITION.unlink(); o, e = run(gt.cmd_patch_open, patch="atual"); check(not opened(o)["tweaked"], "a posicao do pedal nao conta como ajuste")
    o, e = run(gt.cmd_apply, plan=str(gt.TONES / r["tone"] / "plan.json"), dest="A33-3", name="EXP", **APPLY)
    check(not e and rig.store[ix("A33-3")][4:] == orig[4:], "a copia sai identica: o volume nao e gravado em 0" + (f" ({e})" if e else ""))

check(ui.seats([{"slot": 0}, {"slot": 3}]) == [0, 3] and ui.seats([{"slot": 3}, {"slot": 3}]) == [0, 1] and ui.seats([{}, {"slot": 99}]) == [0, 1], "posicao invalida vira sequencia")
for bad in ("A61-1", "A0-1", "A5-6", "../x", None, 3):
    try: ui.patch_label(bad); check(False, f"patch {bad!r} recusado")
    except ui.Fail: pass
print(f"\n{'TUDO OK' if not FAIL else f'{len(FAIL)} FALHA(S)'}")
sys.exit(1 if FAIL else 0)
