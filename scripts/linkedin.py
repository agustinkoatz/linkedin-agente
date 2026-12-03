#!/usr/bin/env python3
"""
linkedin.py - publica posts del perfil personal de Agustín por la API oficial de LinkedIn
(producto self-serve "Share on LinkedIn", permiso w_member_social).

El token NO vive acá ni en el repo: lo inyecta el proxy de la sesión de Claude Code
(network secret del environment "linkedin-agente" para api.linkedin.com). Por eso el
script manda un Authorization de relleno que el proxy reemplaza.

  python3 scripts/linkedin.py yo                         # verifica el token y guarda el URN de la persona
  python3 scripts/linkedin.py pendientes [AAAA-MM-DD]    # posts aprobados con fecha <= ese día (default hoy, hora AR)
  python3 scripts/linkedin.py publicar cola/archivo.md               # prueba en seco: muestra qué saldría
  python3 scripts/linkedin.py publicar cola/archivo.md --confirmar   # publica de verdad (solo si estado: aprobado)
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(RAIZ, "config.json")
COLA = os.path.join(RAIZ, "cola")
API = "https://api.linkedin.com"
AR = dt.timezone(dt.timedelta(hours=-3))
RELLENO = "Bearer token-inyectado-por-el-proxy"


def pedir(metodo, url, cuerpo=None, version=None):
    h = {"Authorization": RELLENO, "X-Restli-Protocol-Version": "2.0.0"}
    if version:
        h["LinkedIn-Version"] = version
    datos = None
    if cuerpo is not None:
        datos = json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=datos, headers=h, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, dict(r.headers), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode("utf-8", "replace")


def versiones():
    """LinkedIn-Version es AAAAMM y cada versión vive ~1 año: probamos del mes actual hacia atrás."""
    hoy = dt.date.today().replace(day=1)
    for i in range(1, 13):
        m = (hoy.month - i - 1) % 12 + 1
        a = hoy.year + ((hoy.month - i - 1) // 12)
        yield f"{a}{m:02d}"


def cargar_config():
    if os.path.exists(CONFIG):
        return json.load(open(CONFIG, encoding="utf-8"))
    return {}


def cmd_yo():
    st, _, txt = pedir("GET", API + "/v2/userinfo")
    if st != 200:
        print(f"ERROR {st}: {txt[:400]}")
        print("Si es 401: el token venció o no está cargado (dura 60 días). Hay que generar uno nuevo.")
        sys.exit(1)
    d = json.loads(txt)
    cfg = cargar_config()
    cfg["persona"] = "urn:li:person:" + d["sub"]
    cfg["nombre"] = d.get("name", "")
    cfg["verificado"] = dt.datetime.now(AR).isoformat(timespec="minutes")
    json.dump(cfg, open(CONFIG, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"OK: token válido para {cfg['nombre']} ({cfg['persona']}). Guardado en config.json.")


def leer_post(ruta):
    t = open(ruta, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", t, re.S)
    if not m:
        raise SystemExit(f"{ruta}: falta el encabezado --- ... ---")
    meta = {}
    for linea in m.group(1).splitlines():
        if ":" in linea:
            k, v = linea.split(":", 1)
            meta[k.strip()] = v.strip()
    cuerpo = m.group(2)
    # el texto a publicar va entre las marcas; lo demás (notas, puntaje) no sale
    b = re.search(r"<!-- TEXTO -->\n(.*?)\n<!-- FIN -->", cuerpo, re.S)
    if not b:
        raise SystemExit(f"{ruta}: falta el bloque <!-- TEXTO --> ... <!-- FIN -->")
    return meta, b.group(1).strip(), t


def escapar(texto):
    """Formato 'little text' de LinkedIn: hay que escapar los caracteres reservados.
    Los #hashtags se convierten a la plantilla {hashtag|\\#|palabra}."""
    tags = {}

    def guardar(m):
        k = f"\x00{len(tags)}\x00"
        tags[k] = "{hashtag|\\#|" + m.group(1) + "}"
        return k

    t = re.sub(r"(?<![\w&])#([A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9_]+)", guardar, texto)
    t = re.sub(r"([\\|{}@\[\]()<>#*_~])", r"\\\1", t)
    for k, v in tags.items():
        t = t.replace(k, v)
    return t


def actualizar_meta(ruta, original, cambios):
    t = original
    for k, v in cambios.items():
        if re.search(rf"(?m)^{k}:.*$", t.split("\n---\n", 1)[0]):
            t = re.sub(rf"(?m)^{k}:.*$", f"{k}: {v}", t, count=1)
        else:
            t = t.replace("\n---\n", f"\n{k}: {v}\n---\n", 1)
    open(ruta, "w", encoding="utf-8").write(t)


def cmd_pendientes(fecha=None):
    hoy = fecha or dt.datetime.now(AR).date().isoformat()
    salida = []
    for f in sorted(os.listdir(COLA)):
        if not f.endswith(".md") or f == "README.md":
            continue
        meta, _, _ = leer_post(os.path.join(COLA, f))
        if meta.get("estado") == "aprobado" and meta.get("fecha", "9999") <= hoy:
            salida.append(f"cola/{f}")
    print("\n".join(salida) if salida else "NINGUNO")


def cmd_publicar(ruta, confirmar):
    meta, texto, original = leer_post(ruta)
    if meta.get("estado") != "aprobado":
        raise SystemExit(f"NO SE PUBLICA: estado = {meta.get('estado')!r}. Solo sale lo que Agustín aprobó (estado: aprobado).")
    if not meta.get("ok", "").strip():
        raise SystemExit("NO SE PUBLICA: falta la línea `ok: <fecha> · \"<cita del OK de Agustín>\"` en el encabezado.")
    if len(texto) > 3000:
        raise SystemExit(f"NO SE PUBLICA: {len(texto)} caracteres, LinkedIn admite 3000.")
    cfg = cargar_config()
    if "persona" not in cfg:
        raise SystemExit("Falta config.json con la persona: correr primero `linkedin.py yo`.")
    cuerpo = {
        "author": cfg["persona"],
        "commentary": escapar(texto),
        "visibility": "PUBLIC",
        "distribution": {"feedDistribution": "MAIN_FEED", "targetEntities": [], "thirdPartyDistributionChannels": []},
        "lifecycleState": "PUBLISHED",
        "isReshareDisabledByAuthor": False,
    }
    if not confirmar:
        print("PRUEBA EN SECO (no se publicó nada). Así saldría:\n")
        print(texto)
        print(f"\n[{len(texto)} caracteres] Para publicar: agregar --confirmar")
        return
    ultimo = None
    for v in [cfg.get("version")] + list(versiones()):
        if not v:
            continue
        st, h, txt = pedir("POST", API + "/rest/posts", cuerpo, version=v)
        if st == 426 or "NONEXISTENT_VERSION" in txt or "VERSION_MISSING" in txt:
            ultimo = (st, txt)
            continue
        if st in (200, 201):
            hl = {k.lower(): v for k, v in h.items()}
            urn = hl.get("x-restli-id") or hl.get("x-linkedin-id") or ""
            if not urn and txt.strip().startswith("{"):
                urn = json.loads(txt).get("id", "")
            url = f"https://www.linkedin.com/feed/update/{urn}/" if urn else ""
            ahora = dt.datetime.now(AR).isoformat(timespec="minutes")
            actualizar_meta(ruta, original, {"estado": "publicado", "publicado_en": ahora, "urn": urn, "url": url})
            cfg["version"] = v
            json.dump(cfg, open(CONFIG, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            print(f"PUBLICADO {ahora} {url}")
            return
        print(f"ERROR {st}: {txt[:600]}")
        if st == 401:
            print("El token venció o no está cargado. Hay que generar uno nuevo (dura 60 días).")
        sys.exit(1)
    print(f"ERROR de versión de API: {ultimo}")
    sys.exit(1)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__)
    elif a[0] == "yo":
        cmd_yo()
    elif a[0] == "pendientes":
        cmd_pendientes(a[1] if len(a) > 1 else None)
    elif a[0] == "publicar" and len(a) > 1:
        cmd_publicar(a[1], "--confirmar" in a)
    else:
        print(__doc__)
