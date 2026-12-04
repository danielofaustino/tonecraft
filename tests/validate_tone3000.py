"""Valida a parte local da integracao com o TONE3000 (sem rede): URL do OAuth, PKCE, state e arquivo de tokens."""
import base64, hashlib, os, stat, sys, tempfile, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); sys.dont_write_bytecode = True
import tone3000 as T

FAIL = []
def check(ok, msg):
    print(("ok   " if ok else "FALHA ") + msg)
    if not ok: FAIL.append(msg)

KEY = "t3k_pub_exemplo0123456789"
RED = "http://127.0.0.1:8765/t3k/callback"
try: T.authorize_url("t3k_cs_secreta123456", RED, "nam"); check(False, "recusa chave secreta")
except T.T3KError: check(True, "recusa chave secreta (t3k_cs_) e chave invalida")

u = urllib.parse.urlparse(T.authorize_url(KEY, RED, "nam")); q = dict(urllib.parse.parse_qsl(u.query))
check(u.netloc == "www.tone3000.com" and u.path == "/api/v1/oauth/authorize", "endpoint de autorizacao oficial")
check(q["prompt"] == "select_tone" and q["format"] == "nam" and q["architecture"] == "2" and q["gears"] == "amp_amp-cab",
      f"Select de NAM filtrado para A2 (amp e amp+caixa): {q['gears']} {q['format']} A{q['architecture']}")
p = T.PENDING[q["state"]]
chal = base64.urlsafe_b64encode(hashlib.sha256(p["verifier"].encode()).digest()).rstrip(b"=").decode()
check(q["code_challenge"] == chal and q["code_challenge_method"] == "S256", "PKCE S256 confere com o verifier guardado")
q2 = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(T.authorize_url(KEY, RED, "ir")).query))
check(q2["format"] == "ir" and q2["gears"] == "cab" and "architecture" not in q2, "Select de IR: caixas, formato IR")
q3 = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(T.authorize_url(KEY, RED)).query))
check("prompt" not in q3, "conectar sem Select: so login")

try: T.callback(KEY, {"state": "outro", "code": "x"}); check(False, "state errado e recusado")
except T.T3KError: check(True, "state errado e recusado (protecao CSRF)")
r = T.callback(KEY, {"state": q2["state"], "canceled": "true"})
check(r["canceled"] and r["kind"] == "ir" and q2["state"] not in T.PENDING, "cancelado sem code: nada trocado, state consumido")

with tempfile.TemporaryDirectory() as td:
    T.STATE_DIR = Path(td); T.TOKENS = Path(td) / "t3k_tokens.json"
    T._save({"access_token": "a", "refresh_token": "b", "expires_in": 3600})
    mode = stat.S_IMODE(os.stat(T.TOKENS).st_mode)
    check(mode == 0o600, f"tokens gravados so para o dono ({oct(mode)})")
    T.disconnect(); check(not T.TOKENS.exists(), "desconectar apaga os tokens")

c = T.card({"id": 7, "title": "Plexi", "gear": "amp", "format": "nam", "images": ["http://x/i.jpg"], "user": {"username": "fulano", "avatar_url": "a"},
            "url": "u", "a2_models_count": 3, "models_count": 3, "makes": [{"name": "Marshall"}], "license": "t3k"})
check(c["user"] == "fulano" and c["image"] == "http://x/i.jpg" and c["a2"] == 3 and c["makes"] == ["Marshall"], "cartao com imagem, tipo, formato e criador")
check(T.slug("JCM800 2203 / 4x12!") == "JCM800-2203-4x12", "nome de pasta seguro")

print(f"\n{'TUDO OK' if not FAIL else f'{len(FAIL)} FALHA(S)'}")
sys.exit(1 if FAIL else 0)
