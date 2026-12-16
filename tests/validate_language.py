"""Idioma da tela: todo texto tem ingles, os lugares dos valores batem, nada sobra em ui/en.js, e a escolha do idioma no servidor.
Rode: .venv/bin/python tests/validate_language.py     (a parte das funcoes da tela usa o node; sem ele, avisa e pula)"""
import ast, importlib.machinery, importlib.util, json, re, shutil, subprocess, sys, tempfile
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT)); UI = ROOT / "ui"
FAIL = []


def check(ok, what):
    print(("ok    " if ok else "FALHA ") + what)
    if not ok: FAIL.append(what)


# ---------- ler os textos ----------
def js_string(s, i):
    """Literal de JavaScript que comeca em s[i] -> (texto, posicao depois dele). Em `...`, cada ${} vira {0}, {1}..."""
    q, out, n, esc = s[i], [], 0, {"n": "\n", "t": "\t"}; i += 1
    while s[i] != q:
        if s[i] == "\\":
            if s[i + 1] == "u": out.append(chr(int(s[i + 2:i + 6], 16))); i += 6
            else: out.append(esc.get(s[i + 1], s[i + 1])); i += 2
        elif q == "`" and s.startswith("${", i): out.append(f"{{{n}}}"); n += 1; i = js_skip(s, i + 2) + 1
        else: out.append(s[i]); i += 1
    return "".join(out), i + 1


def js_skip(s, i):
    """Posicao do } que fecha a expressao iniciada em i (pula textos e chaves de dentro)."""
    deep = 0
    while True:
        if s[i] in "'\"`": i = js_string(s, i)[1]; continue
        if s[i] == "{": deep += 1
        if s[i] == "}":
            if not deep: return i
            deep -= 1
        i += 1


def marked(src):
    """Textos marcados com tl('...') e tl`...`, inclusive os de dentro de outro texto."""
    out = {}
    for m in re.finditer(r"\btl(?:\((?=['\"])|(?=`))", src): out.setdefault(js_string(src, m.end())[0], m.start())
    return out


def entries(src, part):
    """Entradas de ui/en.js: {portugues: ingles}."""
    a = src.index(f"{part}: {{\n"); z = src.index("\n}", a); body, out, twice = src[a + len(part) + 3:z], {}, []
    for m in re.finditer(r'("(?:[^"\\]|\\.)*"): ("(?:[^"\\]|\\.)*"),', body):
        k, v = json.loads(m[1]), json.loads(m[2]); twice += [k] if k in out else []; out[k] = v
    return out, twice


class Page(HTMLParser):
    def __init__(s): super().__init__(); s.off, s.out = 0, set()
    def handle_starttag(s, tag, attrs):
        if tag in ("script", "style"): s.off += 1
        s.out |= {v for k, v in attrs if k in ("title", "placeholder", "aria-label", "alt", "data-tl") and v}
    def handle_endtag(s, tag):
        if tag in ("script", "style"): s.off -= 1
    def handle_data(s, d):
        if not s.off and d.strip(): s.out.add(d.strip())


def python_texts(path):
    """Textos de um programa em Python que podem chegar a tela: {texto com {0}: linha}. Fora: docstring, ajuda da linha de comando e print."""
    tree, skip, out = ast.parse(path.read_text()), set(), {}
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr): skip.add(id(n.body[0].value))
        if isinstance(n, ast.JoinedStr): skip |= {id(v) for v in n.values}
        if isinstance(n, ast.Call) and getattr(n.func, "id", getattr(n.func, "attr", "")) in ("print", "add_argument", "add_parser", "ArgumentParser"): skip |= {id(x) for x in ast.walk(n) if x is not n}
    for n in ast.walk(tree):
        if id(n) in skip: continue
        if isinstance(n, ast.Constant) and isinstance(n.value, str): out.setdefault(n.value, n.lineno)
        elif isinstance(n, ast.JoinedStr):
            i, s = 0, ""
            for v in n.values:
                if isinstance(v, ast.Constant): s += v.value
                else: s += f"{{{i}}}"; i += 1
            out.setdefault(s, n.lineno)
    return out


PT = re.compile(r"[à-úÀ-Ú]|\b(a|as|o|os|da|de|do|das|dos|na|no|nas|em|um|uma|para|pela|pelo|por|com|sem|que|nao|e|ou|mais|ao|se|so|ate|antes|nesta|este|esta|invalid[oa]|vazi[oa]|curt[oa]|toque|nenhum|nada|pedido|pedaleira|guitarra|patches|tarefa|caixa|fim|inicio)\b")
bare = lambda s: re.sub(r"\{\d\*?\}", "{}", s)
places = lambda s: sorted(set(re.findall(r"\{(\d)\*?\}", s)))

EN = (UI / "en.js").read_text(); (screen, twice1), (server, twice2) = entries(EN, "screen"), entries(EN, "server")
index = (UI / "index.html").read_text()
code = {f.name: f.read_text() for f in sorted(UI.glob("*.js")) if f.name not in ("en.js", "lang.js", "learn.js", "learn-en.js")}
code["index.html"] = "\n".join(re.findall(r"<script>(.*?)</script>", index, re.S))
texts = {}
for f, src in code.items():
    for k in marked(src): texts.setdefault(k, f)
page = Page(); page.feed(index)

# ---------- tela ----------
check(len(screen) > 600 and len(server) > 200 and not twice1 + twice2, f"ui/en.js: {len(screen)} textos da tela e {len(server)} mensagens, sem entrada repetida {twice1 + twice2 or ''}")
missing = [f"{f}: {k}" for k, f in texts.items() if k not in screen]
check(len(texts) > 500 and not missing, f"{len(texts)} textos marcados no codigo da tela tem ingles {missing or ''}")
SAME = {"ToneCraft", "Menu", "Ampero II Stage", "NAM", "Amp", "Drive", "Tap tempo", "Take", "ms.", "Split", "User IR", "Sound Clone", "TONE3000", "NAM (.nam A2)", "Sound Clone (.clo)", "nams_irs/", "backups/",
        "AMPERO II", "STAGE", "firmware —", "Volume", "REC 1/2", "REC 7/8", "PC", "USB", "Webcam", "BPM", "Marshall JCM800", "Klon Centaur", "Marshall JCM800, Fender Deluxe", "Português", "English", "Idioma · Language"}      # iguais nos dois idiomas
missing = [k for k in page.out if re.search(r"[A-Za-zà-ú]{2}", k) and k not in screen and k not in SAME and not k.startswith("t3k_")]
check(not missing, f"{len(page.out)} textos fixos da pagina tem ingles {missing or ''}")
unused = [k for k in screen if k not in texts and k not in page.out]
check(not unused, f"nenhuma entrada da tela sobrando {unused or ''}")
bad = [k for part in (screen, server) for k, v in part.items() if places(k) != places(v) or not v.strip() or "*}" in v]
check(not bad, f"os lugares dos valores batem nos dois idiomas {bad or ''}")
bad = [k for k, v in screen.items() if (k[:1] == " ") != (v[:1] == " ") or (k[-1:] == " ") != (v[-1:] == " ")]
check(not bad, f"os espacos das pontas batem (frases montadas em pedacos) {bad or ''}")
left = []
for f, src in code.items():        # texto em portugues escrito na tela sem marcar
    for m in re.finditer(r"(?:textContent|title|placeholder): ?(['`\"])|\bsay\((['`\"])|setAttribute\('aria-label', ?(['`\"])", src):
        s = js_string(src, m.end() - 1)[0]
        if PT.search(re.sub(r"\{\d\}", "", s)): left.append(f"{f}: {s[:70]}")
check(not left, f"nenhum texto em portugues escrito direto na tela, sem tl() {left or ''}")

# ---------- mensagens do servidor ----------
CLI = re.compile(r"""^(\[0:a\]|\{0\},\{1\}|concat=|anoisesrc|--|\\|/|\^|[\[{]?\\w|-bsf|-profile|scale=|split\[|,drawtext|<!doctype|Backup completo da Ampero II Stage feito|compressor\{|desligue|wet|dry|sem take)|\(\?|\\[sdw]|\.part$""")
QUIET = {       # so aparecem na linha de comando, em arquivo ou por dentro; a tela nunca mostra
    "guitarreel": {"guitarra wet (USB 1/2)", "guitarra dry (USB 7/8)", "  ESTOUROU em {0}% do tempo: baixe REC LEVEL 1/2 na Ampero", "  sem sinal?"},
    "guitartone": {"ganho/saturacao -> AMP Hotone ou NAM (+ DRV)", "curva (caixa + microfone + EQ + mix) -> CAB/IR + EQ; so da para casar por reamp (`match`)", "modulacao (chorus/phaser/flanger)", "microfone/IR exato",
                   "captador da gravacao (informe com --target) e afinacao", "captura NAM exata: escolhida por familia de amp, nao treinada (a gravacao nao tem DI)", "DSP estimado {0} (confianca {1})",
                   " - ACIMA do orcamento: a pedaleira pode recusar blocos; a leitura de volta confere", "; removidos para caber: ", "sintetico (reamp.synth_di)", "{0} + EQ + residuo (max {1} dB)", "{0}: entre -3 e 3 passos"},
    "fino.py": {"som de agora", "conferindo o ajuste", "conferindo de novo"},
    "reamp.py": set(), "dynamics.py": set(), "pedal.py": {"categoria sem custo conhecido"}, "guitars.py": {"Minha guitarra", "push-pull no tone", "E padrão", "push-pull on the tone knob"},
    "tone3000.py": set(), "beats.py": set(), "irgen.py": set(), "nam2namb.py": set(), "guitarreel-ui": set(),
}
shapes = [re.compile(re.escape(bare(k)).replace(r"\{\}", ".+")) for k in server if "{" in k]
keys, missing, every = [bare(k) for k in server], [], []
for f, quiet in QUIET.items():
    for s, line in python_texts(ROOT / f).items():
        b = bare(s).strip(" ;.:"); every.append(bare(s))
        if not re.search(r"[A-Za-zà-ú]{2,}:? [(A-Za-zà-ú{0-9]", b) or not PT.search(re.sub(r"\{\}", " ", b)) or CLI.search(s) or s in quiet or "\n" in s or s.startswith(("Repete em caso", "Ampero II (desktop)")): continue
        parts = [p for p in b.split("{}") if len(p) > 3]
        if not any(all(p in k for p in parts) for k in keys) and not any(x.fullmatch(s) for x in shapes): missing.append(f"{f}:{line} {s[:110]}")
check(not missing, f"as mensagens dos programas tem ingles {missing or ''}")
pile = "\n".join(every) + "\n" + "\n".join((ROOT / f).read_text() for f in QUIET)
unused = [k for k in server if any(len(p) > 3 and p not in pile and p.replace('"', '\\"') not in pile for p in (x.strip(" ;.:()'") for x in bare(k).split("{}"))) and not re.search(r"\+|^(single|humbucker) |backup completo em|enviado e conferido|patches em \{|^Input pela|^Output|^\{0\} ligado", k)]
check(not unused, f"nenhuma mensagem sobrando em ui/en.js {unused or ''}")

# ---------- licoes ----------
if node := shutil.which("node") or next((str(p) for p in sorted((Path.home() / ".local/share/fnm/node-versions").glob("*/installation/bin/node"))), None):
    def run(lang, js):
        src = "const window = globalThis, document = {documentElement: {lang: '%s'}};\n" % lang + "\n".join((UI / f).read_text() for f in ("en.js", "lang.js", "learn.js", "learn-en.js")) + "\nconsole.log(JSON.stringify((() => {" + js + "})()))"
        r = subprocess.run([node, "-"], input=src, text=True, capture_output=True, timeout=30)
        if r.returncode: raise SystemExit(r.stderr[-1500:])
        return json.loads(r.stdout)
    shape = "return LESSONS.map(l => [l.id, l.tags, l.body.map(([k, v]) => [k, Array.isArray(v) ? v.length : 1])])"
    check(run("pt-BR", shape) == run("en", shape) and len(run("en", shape)) > 8, "as licoes em ingles tem as mesmas licoes, na mesma ordem, com os mesmos blocos")
    left = [t for t in run("en", "return LESSONS.flatMap(l => [l.title, ...l.body.flatMap(x => x[1])])") if re.search(r"[ãõçáéíóúâêô]|\b(de|que|não|para|com|uma)\b", t)]
    check(not left, f"nenhum portugues sobrando nas licoes em ingles {left or ''}")

    # ---------- funcoes da tela ----------
    show = lambda js: run("en", "return " + js)
    check(show("tl('Salvar')") == "Save" and run("pt-BR", "return tl('Salvar')") == "Salvar", "texto simples: ingles no ingles, portugues no portugues")
    check(show("tl('Texto que ninguem traduziu')") == "Texto que ninguem traduziu" and show("tl`Sem ${3} entrada`") == "Sem 3 entrada", "sem entrada: aparece o portugues, nunca vazio nem codigo")
    check(show("tl('constructor')") == "constructor" and show("ts('toString')") == "toString", "nome igual ao de uma funcao interna nao atrapalha")
    check(show("tl`Salvo e conferido no ${'A58-2'}.`") == "Saved to A58-2 and checked.", "texto com valor")
    check(show("tl`${'Limpo'} já está na pedaleira.`") == "Limpo is now on the pedal." and show("tl`${'{1}'} mudou de lugar`") == "{1} moved", "patch chamado \"Limpo\" (ou \"{1}\") continua com o nome dele")
    check(show("ts('erro: A58-2 tem conteudo (mesmo que se chame \\'Empty\\'); escolha outro ou use --overwrite')").startswith("A58-2 has content"), "erro do programa, com o slot dentro")
    check(show("ts('aguarde: Abrindo o patch A1-1')") == "please wait: Opening patch A1-1", "mensagem dentro de mensagem")
    check(show("ts('firmware 1.6.0; o protocolo foi mapeado na 1.7.0. Atualize ou use --force-firmware por sua conta')") == "firmware 1.6.0; the protocol was mapped on 1.7.0. Update the pedal before saving", "duas mensagens servem: vale a mais especifica")
    why = "perfil medido mais parecido com a gravacao (nota 2.96; 2o: slot 21 3.21); Input pela calibracao: captura calibrada a 12.2 dBu; entrada da Ampero ~14.5 dBu (spec da Ampero II Stomp (a Stage nao publica)); Output -6.8 dB para tocar no volume dos outros NAM"
    got = show(f"ts({json.dumps(why)})")
    check(got == "measured profile closest to the recording (score 2.96; 2nd: slot 21 3.21); Input from calibration: capture calibrated at 12.2 dBu; Ampero input ~14.5 dBu (Ampero II Stomp spec; none is published for the Stage); Output -6.8 dB to play at the same volume as the other NAMs", f"motivo composto de um timbre antigo [{got}]")
    got = show(f"ts({json.dumps('leitura de volta nao bate: nomes das cenas mudou; andamento mudou; Micro Boost.Gain: 3 em vez de 4. O patch de antes esta em /x/A1-1.bin')})")
    check(got == "what was read back does not match: scene names changed; tempo changed; Micro Boost.Gain: 3 instead of 4. The previous patch is in /x/A1-1.bin", f"lista de diferencas [{got}]")
    check(show("ts('Traceback: something\\nerro: o reamp voltou mudo')") == "Traceback: something\nthe reamp came back silent" and show("ts(null)") is None and run("pt-BR", "return ts('erro: nada tocando')") == "erro: nada tocando", "varias linhas, texto de outro programa e vazio; em portugues nada muda")
    check(show("[langNum('2,5'), langNum('2.5'), langShow(2.5), langDay(16, 12), langDay(16, 12, 2026)]") == [2.5, 2.5, "2.5", "Dec 16", "Dec 16, 2026"]
          and run("pt-BR", "return [langNum('2,5'), langNum('2.5'), langShow(2.5), langDay(16, 12), langDay(6, 2, 2026)]") == [2.5, 2.5, "2,5", "16/12", "06/02/2026"], "virgula e ponto valem nos dois idiomas; numero e dia seguem o idioma")

    # cada mensagem cai na propria entrada, nao na de outra parecida
    each = {k: re.sub(r"\{(\d)\*?\}", lambda m: f"X{m[1]}", k) for k in server if "{" in k}
    got = run("en", f"return Object.entries({json.dumps(each)}).map(([k, m]) => [k, ts(m)])")
    wrong = [k for k, v in got if v != re.sub(r"\{(\d)\}", lambda m: f"X{m[1]}", server[k])]
    check(not wrong, f"{len(each)} mensagens com valor caem na entrada certa {wrong or ''}")

    # textos montados de verdade pelos programas, sem portugues sobrando
    import numpy as np, dynamics, guitars, pedal
    r = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.'); import importlib.machinery as m, importlib.util as u, json; l = m.SourceFileLoader('gt', 'guitartone'); s = u.spec_from_loader('gt', l); g = u.module_from_spec(s); l.exec_module(g); import dynamics as D; c = g.catalog(); out = []\n"
        "for gain in ('clean', 'crunch', 'drive'):\n for noise in (None, {'floor_db': -80, 'play_db': -28}, {'floor_db': -40, 'play_db': -28}):\n  for cal in ({}, {m: [[5, -95], [25, -80], [50, -62]] for m in D.GATE_MODEL.values()}):\n   for cr in ({}, {'crest_db': 5, 'level_spread_db': 2}):\n"
        "    for i in D.suggest({'gain': gain, **cr}, [{'category': 'AMP', 'model': 'Black Deluxe', 'knobs': []}, {'category': 'CAB', 'model': 'UK Green 4x12', 'knobs': []}], c, noise, cal): out += [i[k] for k in ('title', 'what', 'why', 'place', 'stop')] + ([i['block']['why']] if i['block'] else [])\n"
        "print(json.dumps(sorted(set(out))))"], cwd=ROOT, capture_output=True, text=True)
    sug = json.loads(r.stdout) if r.returncode == 0 else []
    g = guitars.load()["guitars"][0] if hasattr(guitars, "load") else None
    for t in guitars.TARGETS:
        for gain in ("clean", "crunch", "drive"):
            x = guitars.recommend(guitars.active(), t, gain); sug += [x["voicing"], *x["notes"]]
    sug += [c["source"] for c in pedal.dsp_estimate([{"category": c} for c in pedal.DSP_COST])["per_block"]]
    got = run("en", f"return {json.dumps(sorted(set(sug) - {''}))}.map(s => [s, ts(s)])")
    left = [f"{a} -> {b}" for a, b in got if a == b and a != "Noise gate" or re.search(r"[ãõçáéíóú]|\b(de|da|que|nao|para|com|uma|ponte|meio|braco)\b", b)]
    check(len(got) > 30 and not left, f"{len(got)} sugestoes, posicoes e motivos montados pelos programas saem inteiros em ingles {left or r.stderr[-300:]}")
else: print("PULADO as funcoes da tela e as licoes: node nao encontrado")

# ---------- idioma no servidor ----------
import guitars
loader = importlib.machinery.SourceFileLoader("grui", str(ROOT / "guitarreel-ui")); ui = importlib.util.module_from_spec(importlib.util.spec_from_loader("grui", loader)); loader.exec_module(ui)
was = ui.gr.CONFIG
def raises(f):
    try: f()
    except ui.Fail as e: return str(e)
with tempfile.TemporaryDirectory() as td:
    try:
        ui.gr.CONFIG = cfg = Path(td) / "config.json"; first = {}
        for accept in ("pt-BR,pt;q=0.9,en;q=0.8", "pt", "en-US,en;q=0.9", "de-DE,de;q=0.9,pt;q=0.5", ""):
            cfg.unlink(missing_ok=True); first[accept] = (ui.page_lang(accept), json.loads(cfg.read_text())["lang"], ui.page_lang("pt-BR"))
        check(list(first.values()) == [("pt",) * 3] * 2 + [("en",) * 3] * 3, f"instalacao nova: portugues no computador em portugues, ingles nos outros, e a escolha fica guardada {first}")
        cfg.write_text('{"camera": "1:2"}'); check(ui.page_lang("en-US") == "pt" and cfg.read_text() == '{"camera": "1:2"}', "quem ja usava o app continua em portugues, mesmo com o computador em ingles")
        for bad in ('{"lang": "xx"}', '{"lang": 5}', '{"lang": ["en"]}', "[]", "quebrado"):
            cfg.write_text(bad)
            if ui.page_lang("en") != "pt": check(False, f"valor invalido {bad}")
        cfg.write_text('{"camera": "1:2", "fav_patches": ["A1-1"]}'); ui.api("settings/lang", {"lang": "en"})
        check(json.loads(cfg.read_text()) == {"camera": "1:2", "fav_patches": ["A1-1"], "lang": "en"} and ui.page_lang("pt-BR") == "en", "trocar o idioma guarda a escolha e nao mexe no resto")
        check(raises(lambda: ui.api("settings/lang", {"lang": "de"})) == "idioma invalido" and raises(lambda: ui.api("settings/lang", {})) and ui.page_lang() == "en", "idioma que nao existe: recusa")
        ui.STATE["rec"] = "recording"; check(raises(lambda: ui.api("settings/lang", {"lang": "pt"})) and ui.page_lang() == "en", "gravando: nao troca"); ui.STATE["rec"] = "idle"
        ui.STATE["job"] = "Medindo caixas e IRs"; ui.api("settings/lang", {"lang": "pt"}); check(ui.STATE["job"] == "Medindo caixas e IRs" and ui.page_lang() == "pt", "com uma medicao rodando: troca, e a medicao continua"); ui.STATE["job"] = None
        ui.gr.CONFIG = Path(td) / "nao/existe/config.json"; check("nao consegui guardar" in (raises(lambda: ui.keep_lang and ui.api("settings/lang", {"lang": "en"})) or ""), "disco recusou: avisa"); check(ui.page_lang("en") == "en", "disco recusou na primeira vez: abre assim mesmo")
    finally: ui.gr.CONFIG = was; ui.STATE.update(rec="idle", job=None)
keep = guitars.FILE
with tempfile.TemporaryDirectory() as td:
    guitars.FILE = Path(td) / "guitars.json"; names = [guitars.load()["guitars"][0]["name"]]
    for c in ('{"lang": "en"}', '{"lang": "pt"}', "quebrado"): (Path(td) / "config.json").write_text(c); names.append(guitars.load()["guitars"][0]["name"])
    guitars.save({"active": 0, "guitars": [guitars.DEFAULT]}); (Path(td) / "config.json").write_text('{"lang": "en"}'); names.append(guitars.load()["guitars"][0]["name"])
guitars.FILE = keep
check(names == ["Minha guitarra", "My guitar", "Minha guitarra", "Minha guitarra", "Minha guitarra"], f"guitarra de exemplo no idioma da instalacao; a que ja foi salva nao muda de nome {names}")
check(b'<html lang="en">' in ui.index_page("en") and b'<html lang="pt-BR">' in ui.index_page("pt"), "a pagina ja sai do servidor no idioma certo")

print(f"\n{'TUDO OK' if not FAIL else f'{len(FAIL)} FALHA(S)'}")
sys.exit(1 if FAIL else 0)
