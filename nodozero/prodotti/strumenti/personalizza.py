#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SIMULAZIONE - strumento interno di NodoZero (azienda fittizia).

Crea la copia di un'app per un singolo cliente partendo dalla versione base.

Uso:
  python3 prodotti/strumenti/personalizza.py <codice> <id_commessa>
  python3 prodotti/strumenti/personalizza.py --controlla <file.html>

Legge   prodotti/<codice>/index.html            (versione base, con CONFIG di esempio)
        prodotti/<codice>/clienti/<id>.json     (configurazione del cliente)
Scrive  prodotti/<codice>/commessa-<id>.html    (app consegnata al cliente)

Nella versione base il blocco tra /*CONFIG-INIZIO*/ e /*CONFIG-FINE*/ viene sostituito con
la configurazione del cliente. Poi controlla la sintassi di tutti gli script con node --check.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PRODOTTI = Path(__file__).resolve().parent.parent
INIZIO, FINE = "/*CONFIG-INIZIO*/", "/*CONFIG-FINE*/"


def controlla(html_path):
    testo = Path(html_path).read_text(encoding="utf-8")
    script = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", testo, flags=re.S | re.I)
    if not script:
        print(f"ERRORE {html_path}: nessuno script")
        return False
    if re.search(r"<(script|link)[^>]+(src|href)=[\"']https?:", testo, flags=re.I):
        print(f"ERRORE {html_path}: usa risorse esterne")
        return False
    if "SIMULAZIONE" not in testo:
        print(f"ERRORE {html_path}: manca la dicitura SIMULAZIONE")
        return False
    ok = True
    for i, s in enumerate(script):
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
            f.write(s)
            tmp = f.name
        r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
        if r.returncode != 0:
            ok = False
            print(f"ERRORE di sintassi in {html_path}, script {i + 1}:\n{r.stderr}")
    if ok:
        print(f"OK {html_path} ({len(testo)} byte, {len(script)} script)")
    return ok


def personalizza(codice, cid):
    base = PRODOTTI / codice / "index.html"
    conf = PRODOTTI / codice / "clienti" / f"{cid}.json"
    testo = base.read_text(encoding="utf-8")
    dati = json.loads(conf.read_text(encoding="utf-8"))
    a, b = testo.find(INIZIO), testo.find(FINE)
    if a < 0 or b < a:
        sys.exit(f"Marcatori CONFIG non trovati in {base}")
    nuovo = testo[:a] + INIZIO + "\nconst CONFIG = " + json.dumps(dati, ensure_ascii=False, indent=1) + ";\n" + testo[b:]
    out = PRODOTTI / codice / f"commessa-{cid}.html"
    out.write_text(nuovo, encoding="utf-8")
    return controlla(out)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--controlla":
        sys.exit(0 if controlla(sys.argv[2]) else 1)
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(0 if personalizza(sys.argv[1], sys.argv[2]) else 1)
