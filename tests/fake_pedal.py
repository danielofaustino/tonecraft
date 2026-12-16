"""Ampero de mentira para os testes: 300 patches em memoria (ou numa pasta), com o comportamento medido na pedaleira real.
- ler um patch seleciona ele; ler o patch ja selecionado devolve a edicao nao salva;
- girar um knob (so na cena 1) muda a cena 1; ao salvar, as cenas que acompanham a 1 (marcadores em P_ON/P_KNOB) recebem o valor dela,
  no knob e no liga/desliga, e as de valor proprio ficam; trocar o modelo poe os knobs no padrao e apaga os valores proprios do lugar;
- com `exp`, o pedal de expressao segura o Volume: ao carregar, a cena 1 mostra a posicao do pedal no lugar do valor guardado;
- salvar em outro slot copia o buffer inteiro."""
import json, struct
from pathlib import Path

SIZE, SLOTS, NONE = 7705, 12, 0xFFFFFFFF
P_NAME, P_FS, P_CODES, P_PARAMS, P_POW, P_TEMPO, P_ON, P_KNOB, P_SCN, P_SRC = 34, 153, 200, 256, 6256, 6326, 6343, 6355, 6655, 6703
own = lambda v: 0xFF & ~sum(1 << i for i in range(1, 5) if v[i] != v[0])         # marcador: bit da cena ligado = acompanha a cena 1


def image(index, name="Empty", blocks=(), tempo=120, cat=None):
    """blocks: [(slot, categoria, modelo, {indice: valor ou [5 valores]}, [5 liga/desliga])]"""
    b = bytearray(SIZE)
    struct.pack_into("<I", b, 0, index); b[P_NAME:P_NAME + 17] = name.encode()[:16].ljust(17, b"\0")
    b[P_FS:P_FS + 7] = bytes((0x1B, 0x1C, 0x1D, 0x1E, 0x1F, 0x10, 0x26))
    for s in range(SLOTS): struct.pack_into("<I", b, P_CODES + 4 * s, NONE)
    b[P_ON:P_KNOB + 25 * SLOTS] = b"\xff" * (P_KNOB + 25 * SLOTS - P_ON)
    for i in range(5):
        struct.pack_into("<H", b, P_TEMPO + 2 * i, tempo); b[P_SCN + 8 * i:P_SCN + 8 * i + 8] = f"Scene {i + 1}".encode()[:7].ljust(8, b"\0")
    for s, c, m, knobs, on in blocks:
        md = cat.find(c, m); struct.pack_into("<I", b, P_CODES + 4 * s, md.code)
        for p in md.params:
            v = knobs.get(p.index, float(p.default or 0)); v = v if isinstance(v, (list, tuple)) else [v] * 5
            for i in range(5): struct.pack_into("<f", b, P_PARAMS + 1200 * i + 100 * s + 4 * p.index, v[i])
            b[P_KNOB + 25 * s + p.index] = own(v)
        for i in range(5): b[P_POW + SLOTS * i + s] = on[i]
        b[P_ON + s] = own(on)
    return bytes(b)


class Pedal:
    """Troca o transporte do guitartone (`gt`). folder: guarda tudo em disco, para varios processos verem a mesma pedaleira."""
    def __init__(self, gt, images, current="A1-1", folder=None, save_selects=True, exp=None):
        from ampero2 import protocol
        self.gt, self.pr, self.cat, self.log, self.select, self.exp = gt, protocol, gt.catalog(), [], save_selects, exp
        self.store = {i: bytes(images.get(i) or image(i)) for i in range(300)}
        self.cur, self.scene, self.folder = protocol.patch_index(current), 1, Path(folder) if folder else None
        self.buf = self.loaded(self.cur)
        if self.folder and (self.folder / "estado.json").exists():
            st = json.loads((self.folder / "estado.json").read_text()); self.cur, self.scene = st["cur"], st["scene"]
            for f in self.folder.glob("*.bin"):
                if f.stem.isdigit(): self.store[int(f.stem)] = f.read_bytes()
            self.buf = bytearray((self.folder / "buffer.bin").read_bytes())
        gt.amp, gt.read_patch, gt.current_label, gt.firmware = self.amp, self.read, lambda: protocol.patch_label(self.cur), lambda: gt.KNOWN_FW
        gt.midi_card = lambda: "card9"; gt.time = type("T", (), {"sleep": staticmethod(lambda s: None), "monotonic": staticmethod(gt.time.monotonic)})

    def keep(self, saved=None):
        if not self.folder: return
        self.folder.mkdir(exist_ok=True); (self.folder / "estado.json").write_text(json.dumps({"cur": self.cur, "scene": self.scene}))
        (self.folder / "buffer.bin").write_bytes(self.buf)
        if saved is not None: (self.folder / f"{saved}.bin").write_bytes(self.store[saved])

    def loaded(self, i):
        b = bytearray(self.store[i])
        for s in range(SLOTS) if self.exp is not None else ():
            code = struct.unpack_from("<I", b, P_CODES + 4 * s)[0]; m = None if code == NONE else self.cat.by_code(code)
            if m and m.category == "VOL": struct.pack_into("<f", b, P_PARAMS + 100 * s, self.exp)
        return b

    def go(self, i):
        if i != self.cur: self.cur, self.buf, self.scene = i, self.loaded(i), 1

    def follow(self, b):
        """O que a pedaleira faz ao salvar: as cenas que acompanham a 1 recebem o valor dela."""
        for s in range(SLOTS):
            for i in range(1, 5):
                if b[P_ON + s] >> i & 1: b[P_POW + SLOTS * i + s] = b[P_POW + s]
                for k in range(25):
                    if b[P_KNOB + 25 * s + k] >> i & 1: a = P_PARAMS + 100 * s + 4 * k; b[a + 1200 * i:a + 1200 * i + 4] = b[a:a + 4]

    def read(self, label, tries=4):
        self.gt.forget_buffer(); self.go(self.pr.patch_index(label)); self.keep(); return bytes(self.buf)

    def amp(self, *a):
        a = list(map(str, a)); self.log.append(tuple(a)); c, b = a[0], self.buf
        if c in ("param", "model", "powers", "save") and self.scene != 1: self.gt.die("codigo 4")
        if c == "load": self.go(self.pr.patch_index(a[1]))
        elif c == "scene" and len(a) > 1: self.scene = int(a[1])
        elif c == "input-source":
            if len(a) == 1: return {0: "input", 1: "fx-return", 2: "usb34"}[b[P_SRC]] + "\n"
            b[P_SRC] = {"input": 0, "fx-return": 1, "usb34": 2}[a[1]]
        elif c == "param":
            struct.pack_into("<f", b, P_PARAMS + 100 * int(a[1]) + 4 * int(a[2]), float(a[3]))
        elif c == "model":
            s = int(a[1]); m = None if a[2] == "none" else self.cat.find(a[2], a[3]); struct.pack_into("<I", b, P_CODES + 4 * s, m.code if m else NONE)
            for p in m.params if m else ():
                for i in range(5): struct.pack_into("<f", b, P_PARAMS + 1200 * i + 100 * s + 4 * p.index, float(p.default or 0))
            for i in range(5): b[P_POW + SLOTS * i + s] = int(bool(m))
            b[P_ON + s] = 0xFF; b[P_KNOB + 25 * s:P_KNOB + 25 * s + 25] = b"\xff" * 25
        elif c == "powers":
            i = int(a[1]) - 1; b[P_POW + SLOTS * i:P_POW + SLOTS * i + SLOTS] = bytes(map(int, a[2:]))
        elif c == "save":
            i = self.pr.patch_index(a[1]); img = bytearray(b); self.follow(img); struct.pack_into("<I", img, 0, i); img[P_NAME:P_NAME + 17] = a[2].encode().ljust(17, b"\0")
            self.store[i] = bytes(img)
            if self.select or i == self.cur: self.cur, self.buf = i, self.loaded(i)
            self.keep(i)
        elif c == "patches": return "".join(f"{self.pr.patch_label(i):7s} {self.store[i][P_NAME:P_NAME + 17].split(bytes(1))[0].decode()}\n" for i in range(300))
        elif c == "global": return (struct.pack("<I", self.cur) if a[1] == "9" else bytes(16)).hex()
        elif c == "inventory": return "firmware V1.7.0\nclones {}\nnams {}\nirs {}\n"
        self.keep(); return ""
