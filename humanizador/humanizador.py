#!/usr/bin/env python3
"""
humanizador.py - limpia y puntúa borradores de LinkedIn en español rioplatense.

Inspirado en el /li-human de github.com/Jakeschincariol/linkedin-agent-skill (MIT),
reescrito para el español y para las reglas de Agustín Koatz.

  python3 humanizador.py limpiar borrador.txt            # escribe la versión limpia en stdout
  python3 humanizador.py limpiar borrador.txt --informe  # además, qué cambió (stderr)
  python3 humanizador.py puntuar borrador.txt            # cinco chequeos, 0-100
  python3 humanizador.py puntuar borrador.txt --json

Qué se arregla solo (limpiar):
  - caracteres invisibles (Unicode Cf), espacios duros
  - raya larga y semirraya, comillas curvas, puntos suspensivos de un carácter, viñetas
  - signos de apertura ¿ y ¡ (regla de Agustín: preguntas solo con signo de cierre)
  - emojis

Qué se marca para reescribir a mano (puntuar): muletillas y clichés de IA, tuteo,
estructuras típicas ("no solo X sino Y", preguntas de una palabra, muro de hashtags).
El puntaje es una heurística local: no es GPTZero ni ningún detector comercial.
"""
import argparse
import json
import os
import re
import statistics
import sys
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
LEXICO = os.path.join(AQUI, "lexico.json")

LETRAS = "A-Za-zÁÉÍÓÚÜÑáéíóúüñ"
PALABRA = re.compile(rf"[{LETRAS}]+")
ORACION = re.compile(r"[^.!?\n]+[.!?]*")
NUMEROS = re.compile(r"\b\d[\d.,]*\s?(%|USD|US\$|km|pax|mil|millones)?|\$\s?\d|\bUSD\s?\d")
PROPIOS = re.compile(r"(?<![.!?]\s)(?<!^)\b[A-ZÁÉÍÓÚ][a-záéíóúñ]{2,}\b|\b[A-Z]{2,}\b", re.MULTILINE)
PRIMERA = re.compile(r"\b(yo|me|m[ií]|mis|m[ií]o|nosotros|nos|nuestro|nuestra|nuestros|nuestras|conmigo"
                     r"|creo|veo|pienso|tengo|hago|digo|estoy|soy|fui|aprend[ií]|uso|trabajo|arm[eé]|vend[ií]"
                     r"|[a-záéíóúñ]{2,}(amos|emos|imos))\b", re.I)
VOSEO = re.compile(r"\b(vos|ten[eé]s|pod[eé]s|sab[eé]s|quer[eé]s|ten[ée]s|mir[aá]|fijate|pens[aá]|dec[ií]s|hac[eé]s|ven[ií]s|cre[eé]s|necesit[aá]s|ac[aá]|che|laburo|capaz)\b", re.I)

EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F900-\U0001F9FF\U00002B00-\U00002BFF"
    "\U0000FE0F\U0000200D\U000020E3\U00002190-\U000021FF\U00002300-\U000023FF]"
)
TIPOGRAFIA = [
    (re.compile(r"\s*[—―]\s*"), ", "),      # raya larga -> coma
    (re.compile(r"–"), "-"),                # semirraya -> guion
    (re.compile(r"[“”«»]"), '"'),
    (re.compile(r"[‘’]"), "'"),
    (re.compile(r"…"), "..."),
    (re.compile(r"(?m)^(\s*)[•·▪●◦]\s*"), r"\1- "),
    (re.compile(r"[¿¡]"), ""),
]


def cargar(ruta=LEXICO):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def limpiar(texto):
    cambios = {}
    n = sum(1 for c in texto if unicodedata.category(c) == "Cf")
    texto = "".join(c for c in texto if unicodedata.category(c) != "Cf")
    if n:
        cambios["invisibles"] = n
    duros = len(re.findall("[    ]", texto))
    texto = re.sub("[    ]", " ", texto)
    if duros:
        cambios["espacios duros"] = duros
    emojis = len(EMOJI.findall(texto))
    texto = EMOJI.sub("", texto)
    if emojis:
        cambios["emojis"] = emojis
    for patron, reemplazo in TIPOGRAFIA:
        k = len(patron.findall(texto))
        if k:
            texto = patron.sub(reemplazo, texto)
            cambios[patron.pattern] = cambios.get(patron.pattern, 0) + k
    # limpieza de puntuación doble que deja la raya
    texto = re.sub(r",\s*([,.;:])", r"\1", texto)
    texto = re.sub(r"(?m)^,\s*", "", texto)
    texto = re.sub(r"[ \t]+\n", "\n", texto)
    texto = re.sub(r"[ \t]{2,}", " ", texto)
    texto = re.sub(r"\n{3,}", "\n\n", texto)
    return texto.strip() + "\n", cambios


def acotar(n):
    return max(0.0, min(100.0, n))


def escala(valor, humano, maquina):
    if humano == maquina:
        return 50.0
    return acotar((valor - maquina) / (humano - maquina) * 100)


def oraciones(t):
    return [s.strip() for s in ORACION.findall(t) if len(s.split()) > 2]


PUNTUACION_IA = re.compile(r";|(?<!\d):(?!\d)(?!//)")


def buscar_lexico(texto, lex):
    hallazgos = []
    for m in PUNTUACION_IA.finditer(texto):
        ini = max(0, m.start() - 25)
        hallazgos.append((texto[ini:m.end()].replace("\n", " ").strip(), "dos puntos o punto y coma: suena a IA (criterio Agustín)"))
    for f in lex["frases"]:
        for m in re.finditer(r"(?i)\b" + f["buscar"], texto):
            hallazgos.append((m.group(0), f["motivo"]))
    for p in lex["palabras"]:
        for m in re.finditer(r"(?i)\b(" + p + r")(s|es)?\b", texto):
            hallazgos.append((m.group(0), "palabra de IA"))
    for m in re.finditer(r"(?i)" + lex["tuteo"], texto):
        hallazgos.append((m.group(0), "tuteo: usar voseo"))
    return hallazgos


def puntuar(texto, lex):
    pal = PALABRA.findall(texto)
    n = max(len(pal), 1)
    r = {}

    largos = [len(s.split()) for s in oraciones(texto)]
    if len(largos) < 4:
        r["RITMO"] = (50.0, "muy corto para juzgar")
    else:
        cv = statistics.pstdev(largos) / statistics.mean(largos)
        r["RITMO"] = (escala(cv, 0.70, 0.22), f"variación {cv:.2f} en {len(largos)} oraciones (ideal 0,55+)")

    if len(pal) < 25:
        r["CONCRECION"] = (50.0, "muy corto para juzgar")
    else:
        marcas = len(NUMEROS.findall(texto)) + len(set(PROPIOS.findall(texto)))
        d = marcas * 100 / n
        r["CONCRECION"] = (escala(d, 6.0, 0.5), f"{marcas} datos o nombres, {d:.1f} cada 100 palabras (ideal 4+)")

    hall = buscar_lexico(texto, lex)
    d = len(hall) * 100 / n
    det = f"{len(hall)} marcas, {d:.1f} cada 100 palabras"
    if hall:
        det += " (" + ", ".join(sorted({h[0].lower() for h in hall})[:5]) + ")"
    r["MULETILLAS"] = (escala(d, 0.0, 3.0), det)

    inv = sum(1 for c in texto if unicodedata.category(c) == "Cf")
    raya = texto.count("—") + texto.count("–")
    curvas = sum(texto.count(c) for c in "‘’“”«»")
    apertura = texto.count("¿") + texto.count("¡")
    emo = len(EMOJI.findall(texto))
    signos = len(PUNTUACION_IA.findall(texto))
    total = inv * 4 + raya * 2 + curvas + apertura * 2 + emo * 2 + texto.count("…") + signos * 3
    por_mil = total * 1000 / max(len(texto), 1)
    r["HUELLA"] = (escala(por_mil, 0.0, 12.0),
                   f"{inv} invisibles, {raya} rayas, {curvas} comillas curvas, {apertura} ¿/¡, {emo} emojis, {signos} dos puntos/punto y coma")

    if len(pal) < 25:
        r["VOZ"] = (50.0, "muy corto para juzgar")
    else:
        prim = len(PRIMERA.findall(texto)) * 100 / n
        vos = len(VOSEO.findall(texto)) * 100 / n
        tells, nombres = 0, []
        for e in lex["estructuras"]:
            k = len(re.findall(e["regex"], texto))
            if k:
                tells += k
                nombres.append(e["id"])
        parrafos = [x.strip() for x in re.split(r"\n\s*\n", texto.strip()) if x.strip()]
        if parrafos and parrafos[-1].rstrip().endswith("?"):
            tells += 2
            nombres.append("cierre-con-pregunta")
        for a, b in zip(parrafos, parrafos[1:]):
            pb = PALABRA.findall(b.lower())
            if 0 < len(pb) <= 6 and all(w in a.lower() for w in pb if len(w) > 3):
                tells += 1
                nombres.append("repeticion-enfatica")
        vinetas = [len(b.split()) for b in re.findall(r"(?m)^\s*[-*]\s+(.+)$", texto)]
        s = (escala(prim, 5.0, 0.5) * 0.45 + escala(vos, 1.0, 0.0) * 0.20 + acotar(100 - tells * 25) * 0.35)
        if len(vinetas) >= 3 and statistics.pstdev(vinetas) < 1.6:
            s -= 12
            nombres.append("viñetas-parejas")
        det = f"{prim:.1f} primera persona y {vos:.1f} voseo cada 100 palabras, {tells} estructura(s) de IA"
        if nombres:
            det += " [" + ", ".join(nombres) + "]"
        r["VOZ"] = (acotar(s), det)

    puntajes = [v[0] for v in r.values()]
    total = statistics.mean(puntajes) * 0.6 + min(puntajes) * 0.4
    veredicto = "PASA" if total >= 70 and min(puntajes) >= 55 else ("REVISAR" if total >= 50 else "MARCADO")
    return r, total, veredicto, hall


def barra(p, ancho=24):
    k = round(p / 100 * ancho)
    return "#" * k + "." * (ancho - k)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("accion", choices=["limpiar", "puntuar"])
    ap.add_argument("archivo", nargs="?", default="-")
    ap.add_argument("--informe", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    texto = sys.stdin.read() if a.archivo == "-" else open(a.archivo, encoding="utf-8").read()

    if a.accion == "limpiar":
        limpio, cambios = limpiar(texto)
        sys.stdout.write(limpio)
        if a.informe:
            sys.stderr.write("CAMBIOS: " + (json.dumps(cambios, ensure_ascii=False) if cambios else "ninguno") + "\n")
        return

    lex = cargar()
    r, total, veredicto, hall = puntuar(texto, lex)
    if a.json:
        print(json.dumps({"chequeos": {k: {"puntaje": round(v[0], 1), "detalle": v[1]} for k, v in r.items()},
                          "puntaje": round(total, 1), "veredicto": veredicto,
                          "reescribir": [{"texto": h[0], "motivo": h[1]} for h in hall],
                          "caracteres": len(texto.strip())}, ensure_ascii=False, indent=2))
    else:
        print("\nPANEL DEL HUMANIZADOR\n" + "=" * 62)
        for k, (p, d) in r.items():
            print(f"  {k:<11} {barra(p)} {p:5.1f}\n  {'':<11} {d}")
        print("-" * 62 + f"\n  {'TOTAL':<11} {barra(total)} {total:5.1f}   {veredicto}")
        print(f"  caracteres: {len(texto.strip())}")
        if hall:
            print("\n  Reescribir a mano:")
            for t, m in hall:
                print(f"   - \"{t}\": {m}")
        print()
    sys.exit(0 if veredicto == "PASA" else 1)


if __name__ == "__main__":
    main()
