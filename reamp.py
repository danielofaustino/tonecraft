"""Reamp pela USB: mede a resposta de cada CAB/IR da Ampero e escolhe o que mais aproxima o timbre da gravacao.

Trabalha so no buffer de edicao de um slot vazio (nunca salva) e volta ao patch de origem no fim.
CAB/IR e linear, entao basta medir cada um UMA vez; o efeito em qualquer musica sai por conta.
"""
import json, os, subprocess, sys, tempfile, time
from contextlib import contextmanager
from pathlib import Path

import numpy as np

import pedal

ROOT = Path(__file__).resolve().parent
CABS = ROOT / "cabs.json"
RATE, N = 48000, 8192                       # periodo do multisseno: sem variancia de ruido
GRID = 70 * 2 ** (np.arange(0, 42) / 6)     # 1/6 de oitava, 70 Hz .. 8 kHz
USE = (GRID >= 100) & (GRID <= 6000)        # faixa comparada: stem separado perde agudos acima disso
EQ_C = [31.25, 62.5, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
EQ_MAX = 6.0


def multisine(rms_db=-45.0, seed=3):
    rng = np.random.default_rng(seed)
    f = np.fft.rfftfreq(N, 1 / RATE)
    X = np.zeros(len(f), complex); k = (f > 50) & (f < 12000)
    X[k] = np.exp(2j * np.pi * rng.random(k.sum())) / np.sqrt(f[k])
    x = np.fft.irfft(X, N)
    return (x / np.sqrt((x**2).mean()) * 10**(rms_db / 20)).astype("f4")


def smooth(power, f):
    """Potencia por bin -> dB por banda (cosseno de 1/3 de oitava: bordas suaves toleram pequena variacao de velocidade)."""
    w = np.abs(np.log2(np.maximum(f, 1)[None] / GRID[:, None])) * 3
    w = np.where(w < 1, np.cos(np.pi / 2 * np.minimum(w, 1))**2, 0)
    return 10 * np.log10((w * power).sum(1) / np.maximum(w.sum(1), 1e-9) + 1e-20)


def periodic_db(x):
    """Espectro medio (potencia). Sem media sincrona: o PipeWire ajusta a velocidade da reproducao em +-0.01% ou mais."""
    if len(x) < 3 * N: raise RuntimeError("captura curta demais")
    fr = np.stack([x[i:i + N] for i in range(0, len(x) - N + 1, N // 2)])
    return smooth((np.abs(np.fft.rfft(fr * np.hanning(N), axis=1))**2).mean(0), np.fft.rfftfreq(N, 1 / RATE))


WARM = 15.0         # s ate a velocidade da reproducao estabilizar (medido)
USB_GAIN = 20.0     # dB entre USB OUT 3/4 e a chain (medido)


def ltas(x, sr):
    n = 8192
    fr = np.stack([x[i:i + n] for i in range(0, len(x) - n, n // 2)])
    r = np.sqrt((fr**2).mean(1)); a = r > np.percentile(r, 95) * .15
    P = (np.abs(np.fft.rfft(fr[a] * np.hanning(n), axis=1))**2).mean(0)
    d = smooth(P, np.fft.rfftfreq(n, 1 / sr))
    return np.convolve(np.pad(d, 1, "edge"), np.ones(3) / 3, "valid")      # ~1/2 oitava: notas diferentes pesam menos


def dist(a, b):
    d = (a - b)[USE]
    return float(np.sqrt(((d - d.mean())**2).mean()))


def eq_basis():
    return np.stack([np.exp(-.5 * (np.log2(GRID / c) / .6)**2) for c in EQ_C], 1)


def fit_eq(ref, got):
    """Ganhos (dB) do Graphic EQ que levam `got` a `ref`, sem mexer no nivel, limitados a +-6."""
    d = (ref - got); d = d - d[USE].mean()
    B = eq_basis()[USE]; B1 = np.hstack([B, np.ones((len(B), 1))])
    R = np.diag([.6] * len(EQ_C) + [0])
    g = np.linalg.solve(B1.T @ B1 + R, B1.T @ d[USE])[:-1]
    g[[0, 1, 9]] = 0                        # fora da faixa confiavel
    return np.clip(np.round(g, 1), -EQ_MAX, EQ_MAX)


def rank(ref, ampout, cabs):
    out = []
    for c in cabs:
        got = ampout + np.array(c["db"]); g = fit_eq(ref, got)
        out.append({**{k: c[k] for k in ("category", "model", "label")}, "raw": round(dist(ref, got), 2),
                    "with_eq": round(dist(ref, got + eq_basis() @ g), 2), "eq": [float(v) for v in g]})
    return sorted(out, key=lambda r: r["with_eq"])


def repeatability(x, sr):
    """Quanto o proprio trecho de referencia difere entre suas metades: diferencas menores que isto nao significam nada."""
    h = len(x) // 2
    return round(dist(ltas(x[:h], sr), ltas(x[h:], sr)), 2)


# ---------- pedaleira ----------
STOP = {"now": False}


def check():
    if STOP["now"]: sys.exit("cancelado")


class Rig:
    """Sessao de reamp. `gt` e o modulo guitartone, `gr` o guitarreel."""
    def __init__(self, gt, gr):
        self.gt, self.gr = gt, gr

    def cmd(self, *a):
        check()
        """Repete em caso de resposta atrasada/misturada. O CLI recusa editar fora da cena 1 (travaria o firmware): volta a cena 1 e tenta."""
        for i in range(4):
            try: return self.gt.amp(*a)
            except (TimeoutError, ValueError, IndexError, self.gt.LzoError): pass
            except SystemExit as e:
                if "codigo 4" not in str(e): raise
                self.gt.amp("scene", 1)
            time.sleep(.5)
        self.gt.die(f"a pedaleira nao aceitou {a[0]} (alguem mexendo nela?)")

    @contextmanager
    def unity_volume(self):
        """Volume da saida da Ampero no PC em 100% durante o reamp, e de volta ao que era no fim.
        Medido em 2026-12-03: com o volume em 30% a compensacao por softVolumes nao bastou e o reamp voltou 32 dB baixo."""
        node = vol = None
        for o in json.loads(self.gr.run("pw-dump")):
            i = o.get("info") or {}; p = i.get("props") or {}
            if "Ampero" in p.get("node.name", "") and p.get("media.class") == "Audio/Sink":
                node = o["id"]
                vol = next((q.get("volume", 1.0) * (q.get("channelVolumes") or [1.0])[0] for q in (i.get("params") or {}).get("Props", []) if "channelVolumes" in q), None)
        if node is None or vol is None or vol > .999:
            yield; return
        self.gr.run("wpctl", "set-volume", str(node), "1.0")
        try: yield
        finally: self.gr.run("wpctl", "set-volume", str(node), f"{vol ** (1/3):.4f}")       # wpctl usa escala cubica

    def sink_gain(self):
        for o in json.loads(self.gr.run("pw-dump")):
            i = o.get("info") or {}; p = i.get("props") or {}
            if "Ampero" in p.get("node.name", "") and p.get("media.class") == "Audio/Sink":
                for q in (i.get("params") or {}).get("Props", []):
                    if q.get("mute"): self.gt.die("a saida da Ampero esta muda no PC")
                    if q.get("softVolumes"): return float(q["softVolumes"][0])
        return 1.0

    def blank_slot(self):
        for f in sorted((ROOT / "backups").glob("*/resumo.json"), reverse=True):
            for lab in reversed(json.loads(f.read_text())["vazios"]):
                if self.gt.is_blank(self.gt.read_patch(lab)): return lab
        self.gt.die("nenhum slot vazio conhecido: rode `guitartone backup` antes")

    @contextmanager
    def session(self):
        start = self.gt.current_label()
        self.src, self.snk = self.gr.ampero_nodes()
        try:
            lab = self.blank_slot(); time.sleep(.5)
            print(f"usando o buffer do slot vazio {lab} (nada sera salvo); volto para {start}", flush=True)
            self.cmd("scene", 1); self.cmd("input-source", pedal.REAMP_INPUT_SOURCE)
            with self.unity_volume(): yield self
        finally:
            STOP["now"] = False             # a volta nao pode ser cancelada
            try: self.cmd("input-source", "input")
            except (Exception, SystemExit): pass
            self.gt.read_patch(start)
            print(f"pedaleira de volta em {self.gt.current_label()}", flush=True)

    def set_model(self, slot, cat, name, first=False):
        self.cmd("model", slot, cat, name)

    def power(self, slots):
        self.cmd("powers", 1, *[int(s in slots) for s in range(12)])

    @contextmanager
    def playing(self, mono):
        """Toca `mono` (float, 48k) so na USB OUT de reamp (3/4), compensando o volume do PC, e grava os 10 canais (8 da pedaleira + 2)."""
        a, b = pedal.USB_OUT["reamp"]
        ports = self.gr.port_names(self.src)[a:b + 1]
        g = 1 / max(self.sink_gain(), 1e-3)          # 1.0 dentro de unity_volume
        with tempfile.TemporaryDirectory() as td:
            td = Path(td); raw = td / "audio.f32"
            (td / "p.raw").write_bytes(np.repeat((mono * g).astype("<f4")[:, None], 2, 1).tobytes())
            node = f"guitarreel-reamp-{os.getpid()}"
            rec = play = None
            try:
                rec = self.gr.start_audio(raw, self.src, self.snk, node=f"{node}-rec")
                play = subprocess.Popen(["pw-play", "--raw", "-P", f"{{ node.name={node} node.autoconnect=false }}", "--rate", str(RATE),
                                         "--channels", "2", "--channel-map", "AUX0,AUX1", "--format", "f32", str(td / "p.raw")], stderr=subprocess.DEVNULL)
                for _ in range(60):
                    if f"{node}:output_AUX1" in self.gr.run("pw-link", "-o"): break
                    if play.poll() is not None: raise RuntimeError("pw-play nao subiu")
                    time.sleep(.05)
                for i, p in enumerate(ports): self.gr.run("pw-link", f"{node}:output_AUX{i}", f"{self.snk}:playback_{p}")
                yield raw, play
            finally:
                for p in (play, rec): self.gr.stop(p)

    @staticmethod
    def frames(raw): return raw.stat().st_size // (4 * 10)

    @staticmethod
    def read(raw, a, b):
        with raw.open("rb") as f:
            f.seek(a * 40); return np.frombuffer(f.read((b - a) * 40), "<f4").reshape(-1, 10)[:, pedal.WET].copy()

    def grab(self, raw, settle=.6, dur=1.0):
        end = time.monotonic() + settle
        while time.monotonic() < end: check(); time.sleep(min(.2, max(end - time.monotonic(), 0)))
        a = self.frames(raw); time.sleep(dur); b = self.frames(raw)
        return self.read(raw, a, b)


def candidates(gt):
    cat, out = gt.catalog(), []
    for m in cat.category("CAB").models:
        if not m.name.startswith("Ampage"): out.append(("CAB", m.name, m.name))
    names = json_inventory(gt)
    for m in cat.category("IR").models:
        if m.name.startswith("User IR"):
            n = int(m.name.split()[-1])
            if n in names: out.append(("IR", m.name, f"{m.name}: {names[n]}"))
        elif "cabinet" in (m.based_on or "").lower() and "bass" not in (m.based_on or "").lower(): out.append(("IR", m.name, m.name))
    return out


def json_inventory(gt):
    import ast
    line = next(l for l in gt.amp("inventory").splitlines() if l.startswith("irs "))
    return {k: v.strip() for k, v in ast.literal_eval(line[4:]).items() if v.strip()}


def off(rig, raw):
    rig.power(())
    return rig.grab(raw, 1.0, 2.0)


REC12_AT_CALIBRATION = 20      # REC LEVEL 1/2 (dB) quando USB_GAIN foi medido (2026-11-25); medido de novo em 2026-12-03


def rec_offset(gt):
    """Quanto o REC LEVEL 1/2 atual muda o nivel gravado do reamp. Le a pagina 2 (USB audio) das globais: byte 0, i8 em dB."""
    try:
        b = bytes.fromhex(gt.amp("global", 2).strip())
        return int.from_bytes(b[:1], "little", signed=True) - REC12_AT_CALIBRATION
    except (SystemExit, ValueError):
        return 0


def measure_cabs(gt, gr, limit=None):
    todo = candidates(gt)[:limit]
    if not todo: gt.die("nenhum CAB/IR para medir")
    x = np.tile(multisine(), int((len(todo) * 2.6 + 45) * RATE / N))
    res = []
    with Rig(gt, gr).session() as rig, rig.playing(x) as (raw, play):
        rig.power(())
        base = rig.grab(raw, WARM, 2.0)
        lv = 20 * np.log10(np.sqrt((base**2).mean()) + 1e-12)
        want = -45 + USB_GAIN + rec_offset(gt)
        if abs(lv - want) > 6: gt.die(f"o reamp voltou com nivel inesperado ({lv:.0f} dBFS, esperado {want:.0f}): confira USB, REC LEVEL e volume do PC")
        b = periodic_db(base)
        for i, (c, n, lab) in enumerate(todo):
            if play.poll() is not None: raise RuntimeError("o sinal de medicao acabou antes do fim")
            rig.set_model(0, c, n)
            if i == 0: rig.power((0,))
            db = periodic_db(rig.grab(raw, 1.5 if i == 0 else .7)) - b
            res.append({"category": c, "model": n, "label": lab, "db": [round(float(v), 2) for v in db]})
            print(f"{100*(i+1)//len(todo):3d}%|#| {i+1}/{len(todo)} [00:00<{int((len(todo)-i-1)*2.1)//60:02d}:{int((len(todo)-i-1)*2.1)%60:02d}, {lab}]", file=sys.stderr, flush=True)
        # prova de repetibilidade: remede 3 modelos; se nao bater, nada e salvo
        worst = 0.0
        for j in sorted({0, len(res) // 2, len(res) - 1}):
            rig.set_model(0, res[j]["category"], res[j]["model"])
            again = periodic_db(rig.grab(raw, 1.0)) - b
            worst = max(worst, float(np.abs((again - np.array(res[j]["db"]))[USE]).max()))
        drift = float(np.abs((periodic_db(off(rig, raw)) - b)[USE]).max())
    print(f"repetibilidade: pior diferenca {worst:.2f} dB; referencia variou {drift:.2f} dB")
    if max(worst, drift) > 1.5: gt.die("medicao nao repetivel; nada foi salvo")
    flat = [r["label"] for r in res if np.std(np.array(r["db"])[USE]) < .5]
    if len(flat) > len(res) / 2: gt.die("a maioria dos modelos nao alterou o som: o bloco nao ligou")
    CABS.write_text(json.dumps({"irs": json_inventory(gt), "cabs": [r for r in res if r["label"] not in flat]}))
    return res, flat


def send_di(rig, di, tail=.5):
    """Toca o DI no nivel em que a guitarra entraria (a USB OUT 3/4 chega USB_GAIN dB mais alta). Aquece antes: ver WARM."""
    warm = np.zeros(int(WARM * RATE), "f4")
    x = np.concatenate([warm, di * 10**(-USB_GAIN / 20), np.zeros(int(tail * RATE), "f4")]).astype("f4")
    with rig.playing(x) as (raw, play):
        end = time.monotonic() + len(x) / RATE + 15
        while play.poll() is None and time.monotonic() < end: check(); time.sleep(.2)
        time.sleep(.3)
        y = rig.read(raw, 0, rig.frames(raw))
    return y[int((WARM - 1) * RATE):]


def match(gt, gr, plan, ref, ref_sr, di):
    """ref: guitarra da gravacao; di: seu sinal seco. Devolve ranking, EQ e a distancia REAL conferida por reamp."""
    if not CABS.exists(): gt.die("meça as caixas e IRs primeiro")
    saved = json.loads(CABS.read_text())
    R = ltas(ref, ref_sr)
    pre = [b for b in plan["blocks"] if b["category"] in ("DYN", "DRV", "WAH", *pedal.AMP_LIKE)]
    amp_slot = len(pre)
    with Rig(gt, gr).session() as rig:
        if json_inventory(gt) != {int(k): v for k, v in saved["irs"].items()}: gt.die("os IRs da pedaleira mudaram: meça de novo")
        for s, b in enumerate(pre):
            rig.set_model(s, b["category"], b["model"])
            for k in b["knobs"]: rig.cmd("param", s, k["index"], f"{k['value']:g}")
        rig.power(range(amp_slot))
        out = send_di(rig, di)
        if np.abs(out).max() < 1e-4: gt.die("o reamp voltou mudo")
        ranked = rank(R, ltas(out, RATE), saved["cabs"])
        old = next((b for b in plan["blocks"] if b["category"] in ("CAB", "IR")), None)
        tests = [("cab", next(r for r in ranked if r["category"] == "CAB"))]
        if ir := next((r for r in ranked if r["category"] == "IR"), None): tests.append(("ir", ir))
        if old and (r := next((r for r in ranked if r["model"] == old["model"] and r["category"] == old["category"]), None)): tests.append(("antes", {**r, "eq": [0.0] * 10}))
        rig.set_model(amp_slot + 1, "EQ", "Graphic EQ")
        real = {}
        for tag, r in tests:                # confere de verdade, com caixa e EQ ligados
            rig.set_model(amp_slot, r["category"], r["model"])
            for i, v in enumerate(r["eq"]): rig.cmd("param", amp_slot + 1, i, f"{v:g}")
            rig.power(range(amp_slot + 2))
            got = ltas(send_di(rig, di), RATE)
            real[tag] = {**r, "measured": round(dist(R, got), 2), "residual_db": [round(float(v), 2) for v in R - got]}
    for v in real.values():         # resposta da caixa medida (cabs.json): base para um IR sob medida
        v["cab_db"] = next(c["db"] for c in saved["cabs"] if c["model"] == v["model"] and c["category"] == v["category"])
    return {"ranking": ranked[:12], "real": real, "repeatability": repeatability(ref, ref_sr)}


# ---------- calibracao do gate ----------
GATE_KNOBS = (5, 15, 25, 35, 50, 70)
GATE_FAST = {"Smooth Gate": {"Attack": 1, "Release": 10, "Hold": 0}}     # so durante a medida: sem isso o atraso do fechamento entraria no limiar
GATE_SAME = 2.0             # dB: a mesma posicao medida duas vezes tem de dar isto


def measure_gates(gt, gr, models):
    """{modelo: [[knob, dBFS do sinal seco em que fecha], ...]}. Uma nota que cai devagar, em repeticao, por cada posicao do Threshold."""
    import dynamics as D
    x = D.sweep(RATE); per = len(x) / RATE; total = len(models) * (len(GATE_KNOBS) + 1)
    loop = np.tile(x * 10**(-USB_GAIN / 20), int((WARM + (total + 2) * (per + 1.5) + 20) / per) + 1).astype("f4")
    cat, out, n = gt.catalog(), {}, 0
    with Rig(gt, gr).session() as rig, rig.playing(loop) as (raw, play):
        rig.power(())
        bare = rig.grab(raw, WARM, per); top = D.sweep_top(bare)
        if top < -60: gt.die("o reamp voltou mudo: confira o cabo USB e o volume da Ampero no PC")
        floor = D.close_level(bare) or D.SWEEP_TOP - D.SWEEP_DROP          # onde a nota some no ruido da propria medida
        for model in models:
            idx = {p.name: p.index for p in cat.find("DYN", model).params}
            rig.set_model(0, "DYN", model)
            for k, v in GATE_FAST.get(model, {}).items(): rig.cmd("param", 0, idx[k], f"{v:g}")
            rig.power((0,)); pts = []

            def at(knob):
                nonlocal n
                rig.cmd("param", 0, idx["Threshold"], f"{knob:g}")
                v = D.close_level(rig.grab(raw, .8, per), RATE, top_ref=top); n += 1
                left = int((total - n) * (per + 1))
                print(f"{100*n//total:3d}%|#| {n}/{total} [00:00<{left//60:02d}:{left%60:02d}, {model}]", file=sys.stderr, flush=True)
                return v if v is not None and v > floor + 3 else None
            for k in GATE_KNOBS: pts.append((k, at(k)))
            try: out[model] = D.gate_curve(pts)
            except ValueError as e: gt.die(f"{model}: {e}. Nada foi guardado. Confira se ninguem tocou ou pisou na pedaleira e tente de novo")
            k0, v0 = out[model][len(out[model]) // 2]; again = at(k0)
            if again is None or abs(again - v0) > GATE_SAME: gt.die(f"{model}: duas medidas iguais deram resultados diferentes. Nada foi guardado; tente de novo com a guitarra parada")
    return out


# ---------- busca de amp + ganho (sinal seco em loop continuo) ----------
def character(x, sr):
    """Caracter da distorcao: crista curta (saturacao achata) e variacao de nivel (compressao). Em dB."""
    n = 2048
    f = np.stack([x[i:i + n] for i in range(0, len(x) - n, n // 2)])
    r = np.sqrt((f**2).mean(1)); a = r > np.percentile(r, 95) * .15
    if a.sum() < 8: return np.array([0., 0.])
    crest = np.median(20 * np.log10(np.abs(f[a]).max(1) / r[a]))
    spread = np.percentile(20 * np.log10(r[a]), 90) - np.percentile(20 * np.log10(r[a]), 20)
    return np.array([crest, spread])


def through_cab(x, db):
    """Aplica a resposta (modulo) medida de uma caixa: so para comparar o caracter, nao para ouvir."""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / RATE)
    g = 10 ** (np.interp(np.log(np.maximum(f, 1)), np.log(GRID), np.array(db), left=db[0], right=db[-1]) / 20)
    return np.fft.irfft(X * g, len(x))


W_CHAR = np.array([.7, .4])      # peso de 1 dB de crista e de variacao de nivel, frente a 1 dB de espectro


def score(ref_ltas, ref_char, amp_out, cabs):
    """Melhor caixa + EQ para esta saida de amp, e a nota final (menor = mais parecido)."""
    r = rank(ref_ltas, ltas(amp_out, RATE), cabs)[0]
    cab = next(c for c in cabs if c["model"] == r["model"] and c["category"] == r["category"])
    ch = character(through_cab(amp_out, cab["db"]), RATE)
    d = np.abs(ch - ref_char)
    return {**r, "char": [round(float(v), 1) for v in ch], "total": round(float(r["with_eq"] + W_CHAR @ d), 2)}


def gain_knob(cat, category, model):
    """(indice, min, max) do knob de ganho. NAM: Input (-20..20 dB); Sound Clone: Gain."""
    m = cat.find(category, model)
    p = next((p for p in m.params if p.name in ("Gain", "Volume", "Volume 1", "Input")), None)
    return (p.index, float(p.min), float(p.max)) if p else None


def amp_candidates(gt, gain_class, extra=(), limit=8):
    """Amps da familia de ganho estimada, variando de fabricante; mais os pedidos."""
    import json as js, re
    import ampero2
    c = js.loads((Path(ampero2.__file__).parent / "catalog.json").read_text())
    amps = [m for m in next(x for x in c["categories"] if x["name"] == "AMP")["models"]]
    want = {"clean": ("Clean",), "crunch": ("Drive", "Clean"), "drive": ("Drive", "Hi Gain")}[gain_class]
    pool = [m for m in amps if (m["classify"] in want and not m["name"].endswith("HQ")) or m["name"] in extra]
    pool.sort(key=lambda m: want.index(m["classify"]) if m["classify"] in want else 0)       # familia mais provavel primeiro
    seen, out = set(), list(extra)
    lists = [[m for m in pool if m["classify"] == w] for w in want]
    for i in range(max(map(len, lists))):          # alterna entre as familias de ganho; um modelo por fabricante
        for lst in lists:
            if i < len(lst):
                m = lst[i]; fam = re.split(r"[ .]", m["name"])[0]
                if fam not in seen and m["name"] not in out: seen.add(fam); out.append(m["name"])
    return out[:limit]


def search_amp(gt, gr, plan, ref, ref_sr, di, candidates, levels=(.3, .55, .8)):
    """Testa amps x ganhos com o seu sinal seco em loop; escolhe amp, ganho, caixa e EQ e confere tudo por reamp.
    candidates: nomes de AMP ou pares (categoria, modelo), ex. ("NAM", "NAM Slot 3")."""
    candidates = [c if isinstance(c, tuple) else ("AMP", c) for c in candidates]
    if not CABS.exists(): gt.die("meça as caixas e IRs primeiro")
    saved = json.loads(CABS.read_text()); cat = gt.catalog()
    R, RC = ltas(ref, ref_sr), character(ref, ref_sr)
    pre = [b for b in plan["blocks"] if b["category"] in ("DYN", "DRV", "WAH")]
    a_slot = len(pre); tried = []
    loop = np.tile(di.astype("f4") * 10**(-USB_GAIN / 20), int((WARM + len(candidates) * len(levels) * (len(di) / RATE + 1.2) + 30) / (len(di) / RATE)) + 1)
    with Rig(gt, gr).session() as rig:
        if json_inventory(gt) != {int(k): v for k, v in saved["irs"].items()}: gt.die("os IRs da pedaleira mudaram: meça de novo")
        for s, b in enumerate(pre):
            rig.set_model(s, b["category"], b["model"])
            for k in b["knobs"]: rig.cmd("param", s, k["index"], f"{k['value']:g}")
        with rig.playing(loop) as (raw, play):
            first = True
            for n, (acat, model) in enumerate(candidates):
                gk = gain_knob(cat, acat, model)
                rig.set_model(a_slot, acat, model)
                if first: rig.power(range(a_slot + 1))
                for lv in levels if gk else (None,):
                    if gk: rig.cmd("param", a_slot, gk[0], f"{gk[1] + lv * (gk[2] - gk[1]):g}")
                    out = rig.grab(raw, WARM if first else .5, len(di) / RATE)
                    first = False
                    if np.abs(out).max() < 1e-4: continue
                    s = score(R, RC, out, saved["cabs"])
                    tried.append({"amp_category": acat, "amp": model, "gain": None if gk is None else round(gk[1] + lv * (gk[2] - gk[1]), 1), "gain_index": gk and gk[0], **s})
                    print(f"{100*len(tried)//(len(candidates)*len(levels)):3d}%|#| {len(tried)} [00:00<{int((len(candidates)*len(levels)-len(tried))*(len(di)/RATE+1.1))//60:02d}:{int((len(candidates)*len(levels)-len(tried))*(len(di)/RATE+1.1))%60:02d}, {model} {lv}]", file=sys.stderr, flush=True)
            if not tried: gt.die("o reamp voltou mudo")
            best = min(tried, key=lambda t: t["total"])
            # confere de verdade: amp + ganho + caixa + EQ montados, mesmo loop
            rig.set_model(a_slot, best["amp_category"], best["amp"])
            if best["gain_index"] is not None: rig.cmd("param", a_slot, best["gain_index"], f"{best['gain']:g}")
            rig.set_model(a_slot + 1, best["category"], best["model"]); rig.set_model(a_slot + 2, "EQ", "Graphic EQ")
            for i, v in enumerate(best["eq"]): rig.cmd("param", a_slot + 2, i, f"{v:g}")
            rig.power(range(a_slot + 3))
            full = rig.grab(raw, .8, len(di) / RATE)
            best["measured"] = round(dist(R, ltas(full, RATE)), 2)
            best["measured_char"] = [round(float(v), 1) for v in character(full, RATE)]
    return {"best": best, "tried": sorted(tried, key=lambda t: t["total"]), "ref_char": [round(float(v), 1) for v in RC],
            "repeatability": repeatability(ref, ref_sr)}


# ---------- comparar NAMs carregados (so leitura: buffer de um slot vazio, nada salvo) ----------
def synth_di(seconds=6.0, seed=11):
    """DI sintetico (cordas dedilhadas, notas e dinamica fixas): o mesmo sinal para todos os slots."""
    rng = np.random.default_rng(seed); x = np.zeros(int(seconds * RATE)); t = 0.0
    while t < seconds - 1.0:
        f = rng.choice([82.4, 110, 146.8, 196, 246.9, 329.6]); n = int(.9 * RATE); N = int(RATE / f)
        buf, y = rng.uniform(-1, 1, N), np.empty(n)
        for i in range(n):
            y[i] = buf[i % N]; buf[i % N] = .497 * (buf[i % N] + buf[(i + 1) % N])
        k = int(t * RATE); x[k:k + n] += y[:len(x) - k] * rng.uniform(.4, 1); t += rng.choice([.3, .45, .6])
    return (x / np.abs(x).max() * .25).astype("f4")


def compare_nams(gt, gr, slots, di=None):
    """Toca o mesmo DI por cada NAM Slot (so o bloco NAM, Input/Output em 0) e mede nivel, crista, variacao e espectro."""
    di = synth_di() if di is None else di
    loop = np.tile(di * 10**(-USB_GAIN / 20), int((WARM + len(slots) * (len(di) / RATE + 1.0) + 20) / (len(di) / RATE)) + 1)
    out = {}
    with Rig(gt, gr).session() as rig:
        with rig.playing(loop) as (raw, play):
            first = True
            for s in slots:
                rig.set_model(0, "NAM", f"NAM Slot {s}")
                rig.cmd("param", 0, 0, "0"); rig.cmd("param", 0, 1, "0")
                if first: rig.power((0,))
                y = rig.grab(raw, WARM if first else .6, len(di) / RATE)
                first = False
                lv = float(20 * np.log10(np.sqrt((y**2).mean()) + 1e-12))
                out[s] = {"level_db": round(lv, 2), "char": [round(float(v), 2) for v in character(y, RATE)], "ltas": ltas(y, RATE)}
                print(f"{100*len(out)//len(slots):3d}%|#| {len(out)}/{len(slots)} [00:00<00:00, NAM Slot {s}]", file=sys.stderr, flush=True)
    return out


# ---------- perfil dos NAM (medido uma vez, como as caixas) ----------
NAMS = ROOT / "nams.json"
NAM_GAINS = (-6.0, 0.0, 6.0)        # Input do bloco NAM em dB


def profile_nams(gt, gr, slots, gains=NAM_GAINS, di=None):
    """Cada NAM Slot x cada Input: nivel, caracter (crista, variacao) e espectro. So o bloco NAM, buffer de um patch vazio."""
    di = synth_di(4.0) if di is None else di
    n = len(slots) * len(gains)
    loop = np.tile(di * 10**(-USB_GAIN / 20), int((WARM + n * (len(di) / RATE + 1.0) + 20) / (len(di) / RATE)) + 1)
    out = {}
    with Rig(gt, gr).session() as rig:
        with rig.playing(loop) as (raw, play):
            first = True
            for s in slots:
                rig.set_model(0, "NAM", f"NAM Slot {s}"); rig.cmd("param", 0, 1, "0")
                if first: rig.power((0,))
                for g in gains:
                    rig.cmd("param", 0, 0, f"{g:g}")
                    y = rig.grab(raw, WARM if first else .5, len(di) / RATE); first = False
                    out.setdefault(s, {})[g] = {"level_db": round(float(20 * np.log10(np.sqrt((y**2).mean()) + 1e-12)), 2),
                                                "char": [round(float(v), 2) for v in character(y, RATE)],
                                                "ltas": [round(float(v), 2) for v in ltas(y, RATE)]}
                    k = sum(len(v) for v in out.values())
                    print(f"{100*k//n:3d}%|#| {k}/{n} [00:00<00:00, NAM Slot {s} Input {g:+g}]", file=sys.stderr, flush=True)
    return out


AMP_ONLY_MARGIN = .3     # dB de nota: dentro disso, prefere NAM so de amp (caixa/IR sob medida corrige o resto)


def rank_nams(ref_ltas, ref_char, profiles, full_rig, cabs):
    """profiles: {slot: {gain: {ltas, char}}}; full_rig(slot) -> True/False/None. Devolve candidatos ordenados.
    NAM com caixa: compara direto (+ EQ). So amp: com a melhor caixa medida (+ EQ). Nota = espectro + caracter."""
    flat = [{"category": "-", "model": "-", "label": "caixa da propria captura", "db": [0.0] * len(GRID)}]
    out = []
    for slot, by_gain in profiles.items():
        fr = full_rig(slot)
        for g, p in by_gain.items():
            r = rank(ref_ltas, np.array(p["ltas"]), flat if fr else cabs)[0]
            d = np.abs(np.array(p["char"]) - ref_char)
            out.append({"slot": int(slot), "gain": float(g), "full_rig": fr, "cab": None if fr else {k: r[k] for k in ("category", "model", "label")},
                        "eq": r["eq"], "with_eq": r["with_eq"], "char": p["char"], "total": round(float(r["with_eq"] + W_CHAR @ d), 2)})
    out.sort(key=lambda c: c["total"])
    if out and out[0]["full_rig"]:
        alt = next((c for c in out if not c["full_rig"]), None)
        if alt and alt["total"] - out[0]["total"] <= AMP_ONLY_MARGIN:
            out.remove(alt); out.insert(0, {**alt, "preferred_amp_only": True})
    return out
