"""Fatos da Ampero II Stage (firmware V1.7.0) que o lado de TIMBRE usa: USB, DSP, NAM, IR.

Cada numero traz de onde veio e quanto confiar nele. O que nao foi medido aqui pode ser sobrescrito em
`pedal.json` (local, fora do git) depois de medir na sua unidade: ver docs/device.md.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOCAL = ROOT / "pedal.json"

# ---------- audio ----------
DEVICE_RATE = 44100         # nucleo de DSP: 24 bit / 44.1 kHz (fabricante). IRs saem nesta taxa por padrao
NAM_TRAIN_RATE = 48000      # NAM A2 e treinado a 48 kHz; a pedaleira reamostra (nao medido)
USB_RATE = 48000            # taxa em que o reamp roda no PipeWire (medido: reamp.RATE)

# canais da USB, base 0 como aparecem na captura de 8 canais (medido, ver README)
USB_IN = {"chain_a": (0, 1), "chain_b": (2, 3), "fx_return": (4, 5), "dry": (6, 7)}     # pedaleira -> PC
USB_OUT = {"main": (0, 1), "reamp": (2, 3)}     # PC -> pedaleira; 3/4..7/8 sao atribuiveis, o reamp usa 3/4
REAMP_INPUT_SOURCE = "usb34"    # fonte da entrada da chain durante o reamp (comando ampero2 input-source)
WET, DRY = USB_IN["chain_a"][0], USB_IN["dry"][0]
# Nao controlados por nos: o EQ global NAO afeta a USB; bypass geral da unidade tambem corta a USB.

# ---------- patch ----------
SLOTS = 12                  # 2 chains x 6
SCENES = 5
PATCHES = 300
NAM_SLOTS = 30
CLONE_SLOTS = 30
USER_IR_SLOTS = 50          # ampero2.ir: "User IR 1..50"
CHAIN_ORDER = ("DYN", "WAH", "DRV", "AMP", "PRE AMP", "NAM", "CLONE", "CAB", "IR", "EQ", "FREQ", "MOD", "DLY", "RVB", "VOL")
AMP_LIKE = ("AMP", "PRE AMP", "NAM", "CLONE")

# ---------- DSP ----------
# Fracao do DSP por bloco. NAM: review (~78% sozinho, ~91% com drive+delay+reverb). O resto e CHUTE coerente
# com isso (drive+delay+reverb ~ 13%) e com "12 blocos Hotone cabem". Meça na tela da unidade e grave em pedal.json.
DSP_BUDGET = 1.0
DSP_COST = {"NAM": .78, "CLONE": .30, "AMP": .15, "PRE AMP": .10, "CAB": .0, "IR": .05, "DRV": .04, "DYN": .03,
            "WAH": .03, "FREQ": .04, "EQ": .02, "MOD": .04, "DLY": .04, "RVB": .05, "VOL": .01,
            "FX SND": .01, "FX RTN": .01, "FX LOOP": .01}
DSP_SOURCE = {"NAM": ("medido 2026-12-03 na tela da unidade (FW 1.7.0, A2 Lite), igual ao review", .9),
              "CAB": ("medido 2026-12-03: NAM + CAB = 78%, igual ao NAM sozinho", .8),
              "DRV": ("medido em conjunto: drive + delay + reverb = 13% (2026-12-03)", .6),
              "DLY": ("medido em conjunto: drive + delay + reverb = 13% (2026-12-03)", .6),
              "RVB": ("medido em conjunto: drive + delay + reverb = 13% (2026-12-03)", .6)}
DSP_DEFAULT_CONF = .2       # chute

# ---------- IR ----------
# Limites oficiais nao publicados. O upload pela USB (ampero2.ir) manda SEMPRE 2048 amostras int32 de um wav 24 bit 44.1k;
# o que o editor aceita na importacao (comprimento, taxa, bits) e para medir: docs/device.md.
IR = {"rate": DEVICE_RATE, "samples": 2048, "bits": 24}
IR_TEST_MATRIX = {"samples": (512, 1024, 2048, 4096), "rate": (44100, 48000), "bits": (16, 24, 32)}


# IRs de fabrica (categoria IR, modelos que nao sao "User IR"): ja estao na pedaleira, custo de upload zero.
# Segundo o dono, alguns sao da York Audio; o catalogo nao diz quais. Marque em pedal.json:
#   {"factory_ir_vendor": {"V30 4x12": "York Audio", ...}}  (nomes como no catalogo / `ampero2 models IR`)
FACTORY_IR_VENDOR_DEFAULT = "fabrica (York Audio em parte, nao identificados)"


def ir_vendor(model):
    """Fornecedor de um IR de fabrica; None para User IR (seu, enviado) ou outro bloco."""
    if model.startswith("User IR"): return None
    return local().get("factory_ir_vendor", {}).get(model, FACTORY_IR_VENDOR_DEFAULT)


def save_json(path, obj):
    """Troca o arquivo de uma vez: quem estiver lendo nunca pega metade."""
    tmp = Path(path).with_suffix(".tmp"); tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False)); tmp.replace(path)


def local():
    return json.loads(LOCAL.read_text()) if LOCAL.exists() else {}


def ir_defaults():
    return {**IR, **local().get("ir", {})}


def dsp_table():
    """(custo, fonte, confianca) por categoria, com o que foi medido em pedal.json por cima."""
    measured = local().get("dsp_cost", {})
    out = {}
    for c, v in DSP_COST.items():
        if c in measured: out[c] = (float(measured[c]), "medido nesta unidade (pedal.json)", .9)
        else:
            src, conf = DSP_SOURCE.get(c, ("estimativa (nao medido)", DSP_DEFAULT_CONF))
            out[c] = (v, src, conf)
    return out


def dsp_estimate(blocks, budget=DSP_BUDGET):
    """Soma do DSP estimado de uma lista de blocos {"category": ...}. Confianca = a do bloco mais caro (domina a soma)."""
    t = dsp_table()
    per = [(b["category"], *t.get(b["category"], (.05, "categoria sem custo conhecido", .1))) for b in blocks]
    total = sum(p[1] for p in per)
    conf = max(per, key=lambda p: p[1])[3] if per else 1.0
    return {"total": round(total, 3), "budget": budget, "fits": total <= budget, "confidence": round(conf, 2),
            "per_block": [{"category": c, "cost": v, "source": s} for c, v, s, _ in per]}


def fit_budget(blocks, optional, budget=DSP_BUDGET):
    """Tira blocos opcionais (na ordem dada: o primeiro sai primeiro) ate caber. Devolve (blocos, removidos)."""
    blocks, dropped = list(blocks), []
    for cat in optional:
        if dsp_estimate(blocks, budget)["fits"]: break
        for i in range(len(blocks) - 1, -1, -1):
            if blocks[i]["category"] == cat:
                dropped.append(blocks.pop(i)); break
    return blocks, dropped


# ---------- NAM ----------
NAM_IMPORT = ("Ampero II (desktop) 1.5.1+ ou Ampero II Stage (mobile) 1.2.2+, tela NAM Manage. "
              "So modelos A2 (o firmware roda no tamanho A2-Lite); arquivos A1 nao carregam: use um A2 ou converta para .clo "
              "(Sound Clone) no caminho antigo. No Linux o .nam nao converte (o conversor e a biblioteca do editor).")

# familias de amp reais por classe de ganho -> termos de busca de capturas A2 (TONE3000). Ponto de partida, nao medido.
NAM_FAMILIES = {
    "clean": ("Fender Deluxe Reverb", "Fender Twin Reverb", "Dumble"),
    "crunch": ("Marshall Plexi", "Vox AC30", "Marshall JTM45"),
    "drive": ("Marshall JCM800", "Mesa Rectifier", "EVH 5150", "Bogner Ecstasy", "Diezel VH4", "Marshall JVM", "Friedman BE"),
}
NAM_FAMILIES["crunch"] += ("Bogner Ecstasy Blue", "Fender Tweed Deluxe")
NAM_FAMILIES["clean"] += ("Bogner Shiva", "Two-Rock")
FAMILY_WORDS = {   # palavras que identificam a familia no NOME de um NAM ja carregado na pedaleira
    "Fender Deluxe Reverb": ("deluxe", "dlx", "bfdri"), "Fender Twin Reverb": ("twin",), "Dumble": ("dumble", "ods", "overdrive special"),
    "Marshall Plexi": ("plexi", "px45", "1959", "slp", "super lead"), "Vox AC30": ("ac30", "ac-30", "vox"), "Marshall JTM45": ("jtm45", "jtm 45", "jtm"),
    "Marshall JCM800": ("jcm800", "jcm 800", "2203", "800"), "Mesa Rectifier": ("rectifier", "recto", "recti", "dual rec", "mesa"),
    "EVH 5150": ("5150", "evh", "6505", "peavey"),
    "Bogner Ecstasy": ("xtc red", "red xtc", "ecstasy", "bogner lead", "xtc"), "Bogner Ecstasy Blue": ("blue xtc", "xtc blue"),
    "Bogner Shiva": ("shiva",), "Diezel VH4": ("diezel", "dizzel", "vh4"), "Marshall JVM": ("jvm", "js410"),
    "Friedman BE": ("friedman", "be100", "be-100"),
    "Fender Tweed Deluxe": ("tweed", "5e3", "twdlx"), "Two-Rock": ("two rock", "tworock", "two-rock"),
}


GAIN_WORDS = {"clean": ("clean", "cln", "jazz", "crystal"), "crunch": ("crunch", "crnch", "edge", "normal", "mid", "orange", "od1"),
              "drive": ("lead", "higain", "hi gain", "hot", "sat", "max", "red", "ts9", "green")}


def nam_matches(names, gain_class, prefer=""):
    """names: {slot: nome} dos NAM carregados. Ordena por familia provavel. prefer: familia/nome pedido."""
    fams = list(NAM_FAMILIES[gain_class])
    out = []
    for slot, n in names.items():
        low = n.lower()
        # dentro da mesma familia, a captura cujo nome indica o ganho certo vem antes (ex. "JCM800 Clean" para limpo)
        g = 0 if any(w in low.split() or w in low for w in GAIN_WORDS[gain_class]) else 1
        if prefer and prefer.lower() in low: out.append((0, g, slot, n, prefer)); continue
        if any(w in low for w in FAMILY_WORDS["Fender Tweed Deluxe"]) and "Fender Tweed Deluxe" not in fams: continue
        for rank_, fam in enumerate(fams):
            if any(w in low for w in FAMILY_WORDS[fam]): out.append((1 + rank_, g, slot, n, fam)); break
    return [{"slot": s, "name": n, "family": f} for _, _, s, n, f in sorted(out)]


def nam_full_rig(name):
    """True se o NAM carregado com este nome ja inclui a caixa (amp_cab), False se e so o amp, None se nao sabemos.
    Vem de pedal.json["nam_library"] (nome no slot -> metadados do .nam), montado a partir dos arquivos baixados."""
    lib = local().get("nam_library", {})
    e = lib.get(name) or lib.get(name.strip()) or next((v for v in lib.values() if v.get("slot_name") == name.strip()), None)
    return None if not e else e.get("gear_type") == "amp_cab"


# ---------- nivel e calibracao dos NAM ----------
# Nivel de entrada (dBu) que chega a 0 dBFS no conversor da Ampero. O manual da Stage nao publica; o da Ampero II Stomp
# (mesma familia) diz max. +14,5 dBu. Valor provisorio ate medir: pedal.json "input_fullscale_dbu".
INPUT_FULLSCALE_DBU = 14.5
INPUT_FULLSCALE_SOURCE = ("spec da Ampero II Stomp (a Stage nao publica)", .4)
OUTPUT_TRIM_MAX = 12.0      # dB: nivelar nunca empurra mais que isto


def input_fullscale():
    v = local().get("input_fullscale_dbu")
    return (float(v), "medido nesta unidade (pedal.json)", .85) if v is not None else (INPUT_FULLSCALE_DBU, *INPUT_FULLSCALE_SOURCE)


def nam_meta(name):
    """Metadados do .nam de origem de um NAM carregado (loudness, input/output_level_dbu), pelo indice nam_library."""
    lib = local().get("nam_library", {})
    e = lib.get(name) or lib.get(name.strip())
    if not e:
        same = [v for v in lib.values() if v.get("slot_name") == name.strip()]
        if len(same) != 1: return {}          # nome cortado igual em varias capturas (ex. 5 JCM800): nao da para saber qual
        e = same[0]
    if not e.get("file"): return {}
    try:
        m = json.loads(Path(e["file"]).read_text()).get("metadata") or {}
    except (OSError, ValueError):
        return {}
    return {k: m.get(k) for k in ("loudness", "input_level_dbu", "output_level_dbu", "gear_type")}


def nam_input(name, fallback=0.0):
    """Input do bloco NAM. Captura calibrada: casa o seu nivel com o nivel em que o amp foi gravado
    (Input = escala cheia da Ampero - nivel da captura, em dB). Sem calibracao: fallback. Devolve (dB, motivo, confianca)."""
    dbu = nam_meta(name).get("input_level_dbu")
    if dbu is None: return fallback, None, None
    fs, src, conf = input_fullscale()
    v = round(max(-20.0, min(20.0, fs - float(dbu))), 1)
    return v, f"captura calibrada a {dbu:g} dBu; entrada da Ampero ~{fs:g} dBu ({src})", conf


def nam_output_trims(levels):
    """levels: {slot: nivel medido (dBFS)} -> {slot: Output em dB} para todos tocarem no mesmo volume (mediana)."""
    if not levels: return {}
    v = sorted(levels.values()); med = v[len(v) // 2]
    return {k: round(max(-OUTPUT_TRIM_MAX, min(OUTPUT_TRIM_MAX, med - x)), 1) for k, x in levels.items()}


def nam_output_from_meta(name, target=-18.0):
    """Sem medicao: usa o loudness gravado no .nam (o mesmo numero que plugins NAM usam para nivelar)."""
    l = nam_meta(name).get("loudness")
    return None if l is None else round(max(-OUTPUT_TRIM_MAX, min(OUTPUT_TRIM_MAX, target - float(l))), 1)


def nam_profiles():
    """{slot: {"name", "levels": {Input: dBFS}}} medido por `guitartone nams` (nams.json); {} sem medicao."""
    f = LOCAL.with_name("nams.json")
    try: d = json.loads(f.read_text())
    except (OSError, ValueError): return {}
    names = d.get("names", {})
    return {int(s): {"name": names.get(s, "").strip(), "levels": {float(g): v["level_db"] for g, v in by.items()}}
            for s, by in d.get("profiles", {}).items() if by}


def nam_output(slot, name, gain=0.0, profiles=None):
    """Output (dB) para este NAM tocar no volume dos outros. Devolve (dB, "medido" | "arquivo") ou (None, None).
    Medido vale mais que o loudness do .nam: cobre todos os slots e usa a mesma regua. So vale se o slot ainda tem o mesmo NAM."""
    prof = nam_profiles() if profiles is None else profiles
    p = prof.get(slot)
    if p and p["name"] == (name or "").strip():
        at = lambda by, g: by[min(by, key=lambda x: abs(x - g))]
        ref = sorted(at(q["levels"], 0.0) for q in prof.values())
        v = ref[len(ref) // 2] - at(p["levels"], gain)
        return round(max(-OUTPUT_TRIM_MAX, min(OUTPUT_TRIM_MAX, v)), 1), "medido"
    v = nam_output_from_meta(name)
    return (None, None) if v is None else (v, "arquivo")


def nam_card(slot, name, profiles=None):
    """O que a interface mostra (e aplica) quando voce escolhe este NAM."""
    inp, why, _ = nam_input(name)
    out, src = nam_output(slot, name, inp, profiles)
    meta, warn = nam_meta(name), []
    if why is None:
        warn.append("O arquivo não diz com que nível de entrada foi capturado. Se soar limpo ou sujo demais, ajuste o Input de ouvido.")
    if src is None:
        warn.append("Sem volume conhecido: rode a medição dos NAM ou ajuste o Output de ouvido.")
    return {"slot": slot, "name": name, "calibrated": why is not None, "input": inp, "input_dbu": meta.get("input_level_dbu"),
            "output": out, "output_src": src, "full_rig": nam_full_rig(name), "warn": warn}


def tone3000_queries(gain_class, based_on=""):
    q = [based_on] if based_on else []
    return [{"family": f, "url": "https://www.tone3000.com/search?query=" + f.replace(" ", "+")} for f in (*q, *NAM_FAMILIES[gain_class])]
