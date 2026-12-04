"""Integracao com o TONE3000 (API oficial v1, https://www.tone3000.com/api): OAuth 2.0 com PKCE pelo loopback do
servidor local, listas da conta (favoritos, baixados, criados) e da vitrine (em alta, recentes), e download de NAM e IR.

Uso gratuito (nao comercial): so os fluxos OAuth (Select) e as listas limitadas. Nada de busca pela API.
A chave publica (t3k_pub_...) e o client_id e pode ficar no config.json; os tokens ficam fora do projeto, com 0600.
"""
import base64, hashlib, json, os, re, secrets, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

BASE = "https://www.tone3000.com/api/v1"
STATE_DIR = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "tonecraft"
TOKENS = STATE_DIR / "t3k_tokens.json"
UA = "ToneCraft/1.0 (+local)"
PENDING = {}            # state -> {"verifier", "redirect", "kind", "t"}
GEARS = {"nam": ("amp_amp-cab", "nam"), "ir": ("cab", "ir")}


class T3KError(Exception):
    pass


def _req(method, url, data=None, token=None, form=False, raw=False, timeout=30):
    h = {"User-Agent": UA, "Accept": "application/json"}
    body = None
    if data is not None:
        if form: body = urllib.parse.urlencode(data).encode(); h["Content-Type"] = "application/x-www-form-urlencoded"
        else: body = json.dumps(data).encode(); h["Content-Type"] = "application/json"
    if token: h["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            b = resp.read()
            return b if raw else (json.loads(b) if b else {})
    except urllib.error.HTTPError as e:
        try: msg = json.loads(e.read()).get("error_description") or e.reason
        except Exception: msg = e.reason
        raise T3KError(f"TONE3000 {e.code}: {msg}") from None
    except urllib.error.URLError as e:
        raise T3KError(f"sem conexao com o TONE3000 ({e.reason})") from None


# ---------- tokens ----------
def _save(tok):
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    tok = {**tok, "expires_at": time.time() + float(tok.get("expires_in", 3600))}
    tmp = TOKENS.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f: json.dump(tok, f)
    tmp.replace(TOKENS)
    return tok


def _load():
    return json.loads(TOKENS.read_text()) if TOKENS.exists() else None


def disconnect():
    TOKENS.unlink(missing_ok=True)


def _token(client_id):
    t = _load()
    if not t: raise T3KError("conecte ao TONE3000 primeiro")
    if time.time() > t["expires_at"] - 60:
        try:
            t = _save(_req("POST", f"{BASE}/oauth/token", {"grant_type": "refresh_token", "refresh_token": t["refresh_token"], "client_id": client_id}, form=True))
        except T3KError:
            disconnect(); raise T3KError("a sessao do TONE3000 expirou: conecte de novo")
    return t["access_token"]


def api(client_id, path, **params):
    q = "?" + urllib.parse.urlencode({k: v for k, v in params.items() if v not in (None, "")}) if params else ""
    try: return _req("GET", f"{BASE}{path}{q}", token=_token(client_id))
    except T3KError as e:
        if "401" not in str(e): raise
        t = _load()
        if t: t["expires_at"] = 0; _save(t)      # forca refresh e tenta uma vez
        return _req("GET", f"{BASE}{path}{q}", token=_token(client_id))


# ---------- OAuth (PKCE, loopback) ----------
def authorize_url(client_id, redirect, kind=None, calibrated=False):
    """kind: None = so entrar; 'nam' ou 'ir' = fluxo Select ja filtrado para o que a Ampero carrega."""
    if not re.fullmatch(r"t3k_pub_[A-Za-z0-9_-]{8,}", client_id or ""): raise T3KError("chave publica do TONE3000 invalida (t3k_pub_...)")
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(24)
    for s, p in list(PENDING.items()):
        if time.time() - p["t"] > 900: PENDING.pop(s, None)
    PENDING[state] = {"verifier": verifier, "redirect": redirect, "kind": kind, "t": time.time()}
    q = {"client_id": client_id, "redirect_uri": redirect, "response_type": "code", "code_challenge": challenge,
         "code_challenge_method": "S256", "state": state, "menubar": "true"}
    if kind in GEARS:
        gears, fmt = GEARS[kind]
        q.update(prompt="select_tone", gears=gears, format=fmt, preview="true")
        if kind == "nam": q["architecture"] = "2"      # a Ampero (firmware 1.7.0) so carrega A2
        if kind == "nam" and calibrated: q["calibrated"] = "true"     # so capturas com nivel de gravacao (calibracao de entrada)
    return f"{BASE}/oauth/authorize?" + urllib.parse.urlencode(q)


def callback(client_id, params):
    """Confere o state, troca o code por tokens. Devolve {"kind", "tone_id", "canceled"}."""
    state = params.get("state", "")
    p = PENDING.pop(state, None)
    if not p: raise T3KError("resposta do TONE3000 nao reconhecida (state)")
    out = {"kind": p["kind"], "tone_id": params.get("tone_id"), "canceled": params.get("canceled") == "true"}
    if params.get("error"): raise T3KError(f"TONE3000: {params['error']}")
    if params.get("code"):
        _save(_req("POST", f"{BASE}/oauth/token", {"grant_type": "authorization_code", "code": params["code"], "code_verifier": p["verifier"],
                                                   "redirect_uri": p["redirect"], "client_id": client_id}, form=True))
    return out


# ---------- dados ----------
def card(t):
    """So o que a tela precisa (e o que as regras de design pedem: imagem, titulo, tipo, formato, criador)."""
    u = t.get("user") or {}
    return {"id": t["id"], "title": t.get("title"), "gear": t.get("gear"), "format": t.get("format"), "image": (t.get("images") or [None])[0],
            "user": u.get("username"), "avatar": u.get("avatar_url"), "url": t.get("url"), "a2": t.get("a2_models_count"),
            "models": t.get("models_count"), "makes": [m.get("name") for m in t.get("makes") or []], "license": t.get("license")}


def status(client_id):
    if not client_id: return {"configured": False, "connected": False}
    if not _load(): return {"configured": True, "connected": False}
    try:
        u = api(client_id, "/user")
        return {"configured": True, "connected": True, "user": u.get("username"), "avatar": u.get("avatar_url")}
    except T3KError as e:
        return {"configured": True, "connected": False, "error": str(e)}


def listing(client_id, which, gear=None):
    if which in ("trending", "latest"):
        r = api(client_id, f"/tones/{which}", gear=gear if which == "trending" else None)
    elif which in ("favorited", "downloaded", "created"):
        r = api(client_id, f"/tones/{which}", page_size=24, gear=gear)
    else: raise T3KError("lista invalida")
    return [card(t) for t in r.get("data", [])]


def slug(s):
    return re.sub(r"[^A-Za-z0-9._-]+", "-", s or "tone").strip("-")[:60] or "tone"


def download(client_id, tone_id, dest_root):
    """Baixa os modelos do tom (A2 para NAM; IRs) para dest_root/<titulo>-<id>/ e grava a atribuicao."""
    tone = api(client_id, f"/tones/{int(tone_id)}", architecture=2)
    fmt = tone.get("format")
    if fmt not in ("nam", "ir"): raise T3KError(f"formato {fmt}: a Ampero carrega NAM (A2) e IR")
    ms = api(client_id, "/models", tone_id=int(tone_id), page_size=100, architecture=2 if fmt == "nam" else None).get("data", [])
    if fmt == "nam": ms = [m for m in ms if str(m.get("architecture_version")) == "2"]
    if not ms: raise T3KError("este tom nao tem modelos que a Ampero carrega (NAM A2 ou IR)")
    d = Path(dest_root) / f"{slug(tone.get('title'))}-{tone['id']}"
    d.mkdir(parents=True, exist_ok=True)
    files = []
    for m in ms:
        data = _req("GET", m["model_url"], token=_token(client_id), raw=True, timeout=120)
        ext = ".nam" if fmt == "nam" else ".wav"
        if fmt == "nam":
            try: json.loads(data)
            except ValueError: raise T3KError(f"{m.get('name')}: o arquivo baixado nao e um .nam valido") from None
        elif data[:4] != b"RIFF": raise T3KError(f"{m.get('name')}: o arquivo baixado nao e um WAV")
        f = d / (slug(m.get("name") or f"model-{m['id']}") + ext)
        f.write_bytes(data); files.append(str(f))
    (d / "tone3000.json").write_text(json.dumps({"source": "TONE3000", **card(tone), "models": [{"id": m["id"], "name": m.get("name"), "size": m.get("size")} for m in ms]},
                                                indent=1, ensure_ascii=False))
    return {"tone": card(tone), "dir": str(d), "files": files}
