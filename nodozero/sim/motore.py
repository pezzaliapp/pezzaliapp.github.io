#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Motore della simulazione NodoZero, versione 3 (azienda fittizia). Solo libreria standard.

Uso:
  python3 sim/motore.py            avanza di un mese usando sim/decisioni.json
  python3 sim/motore.py --stato    mostra lo stato attuale senza avanzare
  python3 sim/motore.py --reset    riporta la simulazione al mese 0

Versione 3: ogni vendita nasce da un problema concreto del cliente (inventato). Una commessa
si puo' consegnare solo se in lavori/<id>.json c'e' la scheda del lavoro davvero prodotto,
quindi mai nello stesso mese della vendita. L'elenco dei lavori da fare e' in lavori/DA-FARE.md.

Rispetto alla versione 1: le ore in piu' si pagano ogni mese, ci sono costi di struttura,
ogni regione ha un numero finito di clienti e di segnalatori, i concorrenti reagiscono,
alcuni canoni non vengono pagati e con la cassa in rosso per due mesi l'azienda chiude.

Tutti i numeri sono parametri inventati di un modello semplificato: non sono dati di mercato
reali. Nomi di clienti e luoghi sono generati a caso e non indicano aziende esistenti.
"""
import csv
import json
import random
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
F_STATO = BASE / "stato.json"
F_DEC = BASE / "decisioni.json"
F_STORICO = BASE / "storico.csv"
F_MONDO = BASE / "mondo.json"
F_MONDO_JS = BASE / "dati-mondo.js"
D_REG = ROOT / "registro"
D_LAV = ROOT / "lavori"

VERSIONE = 3
SEED = 2027
ORE_BASE = 320
COSTO_ORA_EXTRA = 22
ALIQUOTA = 0.28

SERVIZI = {
    "marketing": {"una_tantum": 0, "canone": 250, "ore_avvio": 10, "ore_mese": 6, "pref": 0.45},
    "app": {"una_tantum": 1800, "canone": 30, "ore_avvio": 45, "ore_mese": 1, "pref": 0.25},
    "consulenza": {"una_tantum": 400, "canone": 0, "ore_avvio": 8, "ore_mese": 0, "pref": 0.30},
}
# nome: (peso, x, y) - peso inventato, x/y solo per disegnare la mappa
REGIONI = {
    "Valle d'Aosta": (1, 13, 15), "Piemonte": (7, 20, 26), "Lombardia": (16, 34, 18),
    "Trentino-Alto Adige": (2, 46, 8), "Veneto": (9, 53, 21), "Friuli-Venezia Giulia": (2, 62, 13),
    "Liguria": (3, 25, 38), "Emilia-Romagna": (8, 44, 36), "Toscana": (7, 37, 51),
    "Marche": (3, 57, 46), "Umbria": (2, 50, 54), "Lazio": (11, 48, 66),
    "Abruzzo": (2, 62, 59), "Molise": (1, 67, 68), "Campania": (9, 62, 78),
    "Puglia": (6, 81, 74), "Basilicata": (1, 73, 83), "Calabria": (3, 75, 95),
    "Sicilia": (7, 58, 108), "Sardegna": (3, 19, 80),
}
PESO = {k: v[0] for k, v in REGIONI.items()}
SETTORI = ["ristorazione", "officine_auto", "negozi", "artigiani",
           "studi_professionali", "turismo", "benessere"]
INSEGNE = {
    "ristorazione": ["Trattoria", "Osteria", "Pizzeria"],
    "officine_auto": ["Officina", "Autofficina", "Gommista"],
    "negozi": ["Bottega", "Emporio", "Merceria"],
    "artigiani": ["Falegnameria", "Laboratorio", "Idraulica"],
    "studi_professionali": ["Studio"],
    "turismo": ["Locanda", "Agriturismo", "Albergo"],
    "benessere": ["Centro Estetico", "Palestra", "Salone"],
}
SILL_A = ["Val", "Mon", "Cor", "Bel", "Tor", "Ser", "Fon", "Riv", "Cas", "Pra", "Gal", "Ner"]
SILL_B = ["da", "te", "lu", "ri", "na", "vo", "me", "so", "ci", "bra"]
SILL_C = ["nia", "rasco", "lume", "dora", "vetto", "zano", "lisca", "mora", "ghera", "piano"]
# (settore, servizio) -> elenco di (codice del tipo di lavoro, problema, richiesta, minimo, massimo per {n})
RICHIESTE = {
    ("officine_auto", "app"): [
        ("app-preventivi-officina", "Fa i preventivi a mano su carta: ne prepara circa {n} a settimana e spesso sbaglia i ricarichi sui ricambi.", "Un'app per fare il preventivo dal telefono, con listino, manodopera e IVA gia' calcolati.", 15, 40),
        ("app-agenda-officina", "Prende gli appuntamenti al telefono su un'agenda di carta: {n} auto a settimana, con doppie prenotazioni e ponti fermi.", "Un'agenda digitale dei ponti con promemoria per i clienti.", 25, 60)],
    ("officine_auto", "marketing"): [
        ("mkt-recensioni-locale", "Ha buoni clienti ma online quasi non esiste: {n} recensioni in tutto e nessuno lo trova cercando in zona.", "Farsi trovare da chi cerca un'officina nel raggio di 10 km e raccogliere recensioni.", 3, 12)],
    ("officine_auto", "consulenza"): [
        ("cons-tempi-officina", "Le auto restano in officina in media {n} giorni perche' i ricambi vengono ordinati tardi.", "Capire dove si perde tempo tra accettazione, ordine ricambi e riconsegna.", 4, 9)],
    ("ristorazione", "app"): [
        ("app-prenotazioni-tavoli", "Riceve {n} telefonate a sera per prenotare e ne perde una parte durante il servizio.", "Un sistema di prenotazione tavoli semplice, senza commissioni.", 20, 50),
        ("app-menu-allergeni", "Ristampa il menu ogni volta che cambia un piatto e non ha un elenco allergeni aggiornato per i suoi {n} piatti.", "Un menu digitale con allergeni, che puo' aggiornare da solo.", 25, 60)],
    ("ristorazione", "marketing"): [
        ("mkt-sala-infrasettimanale", "Pieno nel fine settimana, ma dal lunedi' al giovedi' lavora al {n}% dei coperti.", "Riempire le serate infrasettimanali con clienti della zona.", 20, 45)],
    ("ristorazione", "consulenza"): [
        ("cons-costo-piatti", "Non sa quanto guadagna su ogni piatto: il costo delle materie prime e' salito del {n}% e i prezzi sono fermi.", "Calcolare il margine piatto per piatto e decidere cosa cambiare.", 8, 20)],
    ("negozi", "app"): [
        ("app-magazzino-negozio", "Tiene il magazzino a memoria: su {n} articoli scopre i mancanti solo quando il cliente li chiede.", "Un inventario semplice con avviso di scorta minima.", 300, 1500),
        ("app-fidelity-negozio", "Ha {n} clienti abituali ma nessun modo di riconoscerli e premiarli.", "Una tessera fedelta' digitale, senza apparecchi da comprare.", 150, 600)],
    ("negozi", "marketing"): [
        ("mkt-negozio-quartiere", "Il passaggio davanti al negozio e' calato e le vendite sono scese del {n}% in un anno.", "Riportare in negozio i clienti del quartiere.", 10, 30)],
    ("negozi", "consulenza"): [
        ("cons-assortimento", "Ha circa {n} mila euro fermi in merce che non gira.", "Capire quali articoli tenere, quali svendere e come riordinare.", 8, 40)],
    ("artigiani", "app"): [
        ("app-interventi-artigiano", "Segna gli interventi su foglietti: su {n} lavori al mese ne dimentica qualcuno da fatturare.", "Un registro interventi dal telefono con ore, materiali e riepilogo da fatturare.", 20, 60),
        ("app-preventivi-artigiano", "Risponde alle richieste di preventivo dopo {n} giorni, e intanto il cliente ha gia' scelto un altro.", "Un preventivatore rapido con voci standard.", 3, 8)],
    ("artigiani", "marketing"): [
        ("mkt-artigiano-lavori", "Lavora solo col passaparola e ha {n} settimane vuote all'anno.", "Mostrare i lavori fatti e ricevere richieste dalla zona.", 4, 10)],
    ("artigiani", "consulenza"): [
        ("cons-prezzi-artigiano", "Lavora tanto ma a fine mese resta poco: fattura circa {n} mila euro l'anno e non sa quanto gli costa un'ora di lavoro.", "Calcolare il costo orario reale e rivedere i prezzi.", 40, 120)],
    ("studi_professionali", "app"): [
        ("app-scadenze-studio", "Segue le scadenze di {n} clienti con un foglio condiviso che ogni tanto qualcuno rovina.", "Uno scadenzario con avvisi e stato per cliente.", 60, 250),
        ("app-documenti-studio", "Chiede i documenti ai clienti via email e li rincorre: {n} solleciti al mese.", "Una lista documenti per cliente con stato e promemoria.", 30, 120)],
    ("studi_professionali", "marketing"): [
        ("mkt-studio-specializzazione", "Fa un po' di tutto e viene scelto solo sul prezzo: vuole {n} nuovi clienti l'anno in una specializzazione.", "Farsi conoscere per una specializzazione precisa.", 10, 30)],
    ("studi_professionali", "consulenza"): [
        ("cons-flusso-studio", "Ogni pratica passa per {n} persone e nessuno sa a che punto e'.", "Ridisegnare il flusso delle pratiche e chi fa cosa.", 3, 6)],
    ("turismo", "app"): [
        ("app-prenotazioni-dirette", "Paga circa il {n}% di commissione ai portali su quasi tutte le prenotazioni.", "Un modulo di richiesta diretta con calcolo del prezzo e disponibilita'.", 15, 22),
        ("app-guida-ospiti", "Risponde ogni giorno alle stesse {n} domande degli ospiti su orari, parcheggio e dintorni.", "Una guida digitale per gli ospiti, da aprire con un codice QR.", 10, 25)],
    ("turismo", "marketing"): [
        ("mkt-bassa-stagione", "In alta stagione e' pieno, ma nei mesi di mezzo l'occupazione e' al {n}%.", "Portare ospiti in bassa stagione.", 15, 35)],
    ("turismo", "consulenza"): [
        ("cons-prezzi-stagionali", "Usa gli stessi prezzi da {n} anni e non sa se sta rinunciando a degli incassi.", "Costruire un listino per stagione e durata del soggiorno.", 3, 8)],
    ("benessere", "app"): [
        ("app-appuntamenti-salone", "Gestisce gli appuntamenti per messaggio: circa {n} messaggi al giorno e buchi in agenda per le disdette.", "Un'agenda prenotabile con promemoria e lista d'attesa.", 30, 80),
        ("app-abbonamenti-palestra", "Tiene gli abbonamenti di {n} iscritti su un quaderno e non sa chi e' scaduto.", "Un registro abbonamenti con scadenze e ingressi.", 80, 400)],
    ("benessere", "marketing"): [
        ("mkt-clienti-dormienti", "Ha {n} clienti che non tornano da piu' di sei mesi.", "Riattivare i clienti che non si vedono piu'.", 60, 300)],
    ("benessere", "consulenza"): [
        ("cons-listino-benessere", "Offre {n} trattamenti diversi e non sa quali rendono davvero.", "Analizzare tempi e margini dei trattamenti e semplificare il listino.", 25, 60)],
}
CANALI = {"prospezione": 1.0, "contenuti": 1.3, "rete": 1.8, "passaparola": 2.2}
STAGIONE = [0.9, 1.0, 1.05, 1.0, 1.0, 0.95, 0.85, 0.5, 1.15, 1.15, 1.05, 0.75]
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
        "agosto", "settembre", "ottobre", "novembre", "dicembre"]
VOCI_ORE = ["prospezione", "consegna", "assistenza", "contenuti", "rete"]
EVENTI = ["bando", "concorrente", "trend_ai", "virale", "limiti_strumenti"]


def potenziale(r):
    """Clienti acquisibili in una regione in tutta la simulazione."""
    return PESO[r] * 12


def tetto_segnalatori(r):
    return PESO[r] * 2


def costo_struttura(n):
    """Costi fissi mensili, in base ai clienti attivi a inizio mese."""
    return 15 * max(0, n - 5) + (300 if n >= 10 else 0) + (600 if n >= 50 else 0) + (1200 if n >= 100 else 0)


def stato_iniziale():
    return {
        "versione": VERSIONE, "mese": 0, "cassa": 0.0, "reputazione": 30.0, "pubblico": 0.0,
        "ore_extra_prec": 0, "segnalatori": [], "clienti": [], "coda": [],
        "trend_servizi": {k: 1.0 for k in SERVIZI},
        "trend_settori": {k: 1.0 for k in SETTORI},
        "pressione": {r: 0.0 for r in REGIONI}, "acquisiti": {r: 0 for r in REGIONI},
        "concorrente": 0, "prossimo_id": 1, "consegne_totali": 0, "ricavi_totali": 0.0,
        "mesi_in_rosso": 0, "fallita": False,
    }


def leggi_lavoro(cid):
    """Scheda del lavoro prodotto per una commessa. Ritorna (scheda, None) oppure (None, motivo)."""
    f = D_LAV / f"{cid}.json"
    if not f.exists():
        return None, "manca la scheda"
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return None, "la scheda non e' un JSON valido"
    if not isinstance(d, dict):
        return None, "la scheda non e' un oggetto JSON"
    for campo, minimo in (("soluzione", 60), ("personalizzazione", 30)):
        if not isinstance(d.get(campo), str) or len(d[campo].strip()) < minimo:
            return None, f"'{campo}' mancante o troppo breve (minimo {minimo} caratteri)"
    ruoli = d.get("ruoli")
    if not isinstance(ruoli, dict) or not ruoli or not all(isinstance(v, str) and len(v.strip()) >= 15 for v in ruoli.values()):
        return None, "'ruoli' deve dire chi ha fatto cosa (almeno un ruolo, con una frase ciascuno)"
    percorso = d.get("file")
    if not isinstance(percorso, str) or percorso.startswith(("/", "\\")) or ".." in percorso or ":" in percorso:
        return None, "'file' deve essere un percorso relativo dentro la cartella"
    fp = ROOT / percorso
    if not fp.is_file() or fp.stat().st_size < 800:
        return None, f"il file del lavoro non esiste o e' quasi vuoto: {percorso}"
    return {"soluzione": d["soluzione"].strip(), "personalizzazione": d["personalizzazione"].strip(),
            "ruoli": {str(k): v.strip() for k, v in ruoli.items()}, "file": percorso}, None


def scrivi_da_fare(s):
    D_LAV.mkdir(exist_ok=True)
    r = ["# Lavori da produrre (SIMULAZIONE)", "",
         f"Aggiornato dal motore alla fine del mese {s['mese']}. Per ogni commessa serve `lavori/<id>.json`", 
         "con il lavoro davvero prodotto: senza, la commessa non viene consegnata e non si incassa.", ""]
    if not s["coda"]:
        r.append("Nessuna commessa aperta.")
    for com in s["coda"]:
        _, motivo = leggi_lavoro(com["id"])
        r += [f"## Commessa {com['id']} - {com['nome']}", "",
              f"- Dove e cosa: {com['regione']}, {com['settore'].replace('_', ' ')}, servizio {com['servizio']}",
              f"- Tipo di lavoro: `{com['codice']}`",
              f"- Problema: {com['problema']}",
              f"- Richiesta: {com['richiesta']}",
              f"- Venduta nel mese {com['mese_vendita']} tramite {com['canale']}, ore ancora da lavorare: {com['ore_restanti']:.0f}",
              f"- Scheda del lavoro: {'presente e valida' if motivo is None else 'DA FARE (' + motivo + ')'}", ""]
    (D_LAV / "DA-FARE.md").write_text("\n".join(r), encoding="utf-8")


def carica(path, default=None):
    if not path.exists() or path.stat().st_size == 0:
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def salva(path, dati):
    path.write_text(json.dumps(dati, ensure_ascii=False, indent=1), encoding="utf-8")


def scrivi_mondo(storia, commesse):
    mondo = {
        "versione": VERSIONE,
        "regioni": {r: {"peso": v[0], "x": v[1], "y": v[2], "potenziale": potenziale(r),
                        "tetto_segnalatori": tetto_segnalatori(r)} for r, v in REGIONI.items()},
        "storia": storia, "commesse": commesse,
    }
    salva(F_MONDO, {"storia": storia, "commesse": commesse})
    F_MONDO_JS.write_text("window.MONDO = " + json.dumps(mondo, ensure_ascii=False) + ";\n", encoding="utf-8")


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


def intero(x, rnd):
    n = int(x)
    return n + (1 if rnd.random() < x - n else 0)


def errore(msg):
    print("DECISIONI NON VALIDE: " + msg)
    print("Il mese NON e' stato avanzato. Correggi sim/decisioni.json e rilancia.")
    sys.exit(1)


def capacita(s, ore_extra):
    """Ore disponibili: le ore aggiunte questo mese rendono la meta' (inserimento)."""
    prec = s["ore_extra_prec"]
    return ORE_BASE + min(prec, ore_extra) + 0.5 * max(0, ore_extra - prec)


def valida(d, s):
    ex = d.get("ore_extra", 0)
    if not isinstance(ex, (int, float)) or ex < 0:
        errore("'ore_extra' deve essere un numero >= 0")
    costo = ex * COSTO_ORA_EXTRA
    if costo > max(s["cassa"], 0) + 1e-9:
        errore(f"le ore extra costano {costo:.0f} euro questo mese ma in cassa ce ne sono {max(s['cassa'], 0):.0f} "
               "(si pagano in anticipo, niente debiti)")
    cap = capacita(s, ex)
    ore = d.get("ore")
    if not isinstance(ore, dict) or sorted(ore) != sorted(VOCI_ORE):
        errore("'ore' deve contenere esattamente: " + ", ".join(VOCI_ORE))
    for k, v in ore.items():
        if not isinstance(v, (int, float)) or v < 0:
            errore(f"ore.{k} deve essere un numero >= 0")
    if sum(ore.values()) > cap + 1e-9:
        errore(f"ore totali {sum(ore.values()):.0f} > capacita' di questo mese {cap:.0f} "
               "(le ore extra appena aggiunte rendono la meta' il primo mese)")
    pr = d.get("prezzi")
    if not isinstance(pr, dict) or sorted(pr) != sorted(SERVIZI):
        errore("'prezzi' deve contenere: " + ", ".join(SERVIZI))
    for k, v in pr.items():
        if not isinstance(v, (int, float)) or not 0.5 <= v <= 2.0:
            errore(f"prezzi.{k} e' un moltiplicatore tra 0.5 e 2.0")
    reg = d.get("regioni_focus")
    if not isinstance(reg, list) or not 1 <= len(reg) <= 5 or len(set(reg)) != len(reg):
        errore("'regioni_focus': da 1 a 5 regioni, senza doppioni")
    for r in reg:
        if r not in REGIONI:
            errore(f"regione sconosciuta: {r}. Valide: " + ", ".join(REGIONI))
    sett = d.get("settori_focus")
    if not isinstance(sett, list) or not 1 <= len(sett) <= 3 or len(set(sett)) != len(sett):
        errore("'settori_focus': da 1 a 3 settori, senza doppioni")
    for x in sett:
        if x not in SETTORI:
            errore(f"settore sconosciuto: {x}. Validi: " + ", ".join(SETTORI))
    pv = d.get("provvigione_segnalatori")
    if not isinstance(pv, (int, float)) or not 0 <= pv <= 30:
        errore("'provvigione_segnalatori': percentuale tra 0 e 30")


def nome_azienda(settore, usati, rnd):
    for _ in range(50):
        luogo = rnd.choice(SILL_A) + rnd.choice(SILL_B) + rnd.choice(SILL_C)
        nome = f"{rnd.choice(INSEGNE[settore])} {luogo}"
        if nome not in usati:
            return nome
    return nome + " 2"


def passo():
    s = carica(F_STATO) or stato_iniziale()
    if s.get("versione") != VERSIONE:
        errore("sim/stato.json appartiene a un'altra versione del motore: lancia --reset")
    if s["fallita"]:
        print("L'azienda simulata ha chiuso (cassa in rosso per due mesi di fila).")
        print("Per ricominciare: python3 sim/motore.py --reset")
        sys.exit(1)
    d = carica(F_DEC)
    if d is None:
        errore("manca sim/decisioni.json")
    valida(d, s)

    mese = s["mese"] + 1
    rnd = random.Random(SEED * 1000 + mese)
    cal = (mese - 1) % 12
    periodo = f"{MESI[cal]} {2027 + (mese - 1) // 12}"
    stag = STAGIONE[cal]
    ore, prezzi = d["ore"], d["prezzi"]
    reg, sett, provv = d["regioni_focus"], d["settori_focus"], d["provvigione_segnalatori"]
    ore_extra = d.get("ore_extra", 0)
    cap = capacita(s, ore_extra)
    rep = s["reputazione"]
    note, cronaca = [], []
    mondo_prec = carica(F_MONDO, {}) or {}
    storia = [x for x in mondo_prec.get("storia", []) if x["mese"] < mese]
    commesse = mondo_prec.get("commesse", {})

    # Evento del mese
    evento = rnd.choice(EVENTI) if rnd.random() < 0.3 else None
    regione_bando = None
    fattore_consegna = 1.0
    if evento == "bando":
        regione_bando = rnd.choices(list(REGIONI), weights=list(PESO.values()))[0]
        note.append(f"Evento: bando per la digitalizzazione in {regione_bando} (+40% lead da prospezione in quella regione, se e' nel focus).")
    elif evento == "concorrente":
        s["concorrente"] = 2
        note.append("Evento: nuovo concorrente nazionale a basso prezzo (conversioni -15% per 2 mesi).")
    elif evento == "trend_ai":
        s["trend_servizi"]["consulenza"] = clamp(s["trend_servizi"]["consulenza"] + 0.15, 0.6, 1.5)
        s["trend_servizi"]["app"] = clamp(s["trend_servizi"]["app"] + 0.10, 0.6, 1.5)
        note.append("Evento: cresce la richiesta di automazioni (domanda di consulenza e app in aumento).")
    elif evento == "virale":
        s["pubblico"] += 60
        note.append("Evento: un contenuto gira molto piu' del solito (pubblico +60).")
    elif evento == "limiti_strumenti":
        fattore_consegna = 0.85
        note.append("Evento: uno strumento gratuito riduce i limiti d'uso (ore di consegna -15% questo mese).")
    if note:
        cronaca.append({"tipo": "evento", "testo": note[0].replace("Evento: ", "")})

    # Mercato residuo per regione
    residuo = {r: max(0.0, 1 - s["acquisiti"][r] / potenziale(r)) for r in REGIONI}
    pesi_reg = [PESO[r] for r in reg]

    # Lead da prospezione e contenuti
    eff = max(0.8, 1.3 - 0.1 * (len(reg) - 1) - 0.1 * (len(sett) - 1))
    dom = sum(s["trend_settori"][x] for x in sett) / len(sett)
    out = ore["prospezione"] / 2.5 * eff * dom * stag
    s["pubblico"] = s["pubblico"] * 0.92 + ore["contenuti"]
    inb = s["pubblico"] / 25 * (0.5 + rep / 100) * stag
    lead = []
    for _ in range(intero(out, rnd)):
        r = rnd.choices(reg, weights=pesi_reg)[0]
        f = residuo[r] * (1.4 if r == regione_bando else 1.0)
        if rnd.random() < f:
            lead.append(("prospezione", r, rnd.choice(sett)))
    for _ in range(intero(inb, rnd)):
        r = rnd.choices(reg, weights=pesi_reg)[0]
        if rnd.random() < residuo[r]:
            lead.append(("contenuti", r, rnd.choice(sett)))

    # Rete di segnalatori: prima si curano quelli che ci sono, poi si recluta
    serve_cura = 1.0 * len(s["segnalatori"])
    cop_rete = 1.0 if serve_cura == 0 else min(1.0, ore["rete"] / serve_cura)
    ore_reclutamento = max(0.0, ore["rete"] - serve_cura)
    p_abb = 0.04 + (0.08 if rep < 40 else 0) + (0.06 if provv < 8 else 0) + 0.15 * (1 - cop_rete)
    restano = [x for x in s["segnalatori"] if rnd.random() > p_abb]
    persi_segn = len(s["segnalatori"]) - len(restano)
    s["segnalatori"] = restano
    conta = {r: 0 for r in REGIONI}
    for sg in s["segnalatori"]:
        conta[sg["regione"]] += 1
    tentativi = intero(ore_reclutamento / 12 * (0.5 + provv / 20) * (0.6 + rep / 100), rnd)
    nuovi_segn = 0
    for _ in range(tentativi):
        r = rnd.choices(reg, weights=pesi_reg)[0]
        if rnd.random() < 1 - conta[r] / tetto_segnalatori(r):
            s["segnalatori"].append({"regione": r, "dal_mese": mese})
            conta[r] += 1
            nuovi_segn += 1
    if tentativi > nuovi_segn + 1:
        note.append(f"Reclutamento: {tentativi - nuovi_segn} tentativi a vuoto, i segnalatori disponibili nelle regioni scelte si stanno esaurendo.")
    for sg in s["segnalatori"]:
        resa = 0.6 * (0.5 + rep / 100) * stag * 0.93 ** (mese - sg["dal_mese"]) * residuo[sg["regione"]]
        for _ in range(intero(resa, rnd)):
            lead.append(("rete", sg["regione"], rnd.choice(sett)))
    for c in s["clienti"]:
        if c["soddisfazione"] > 75 and rnd.random() < 0.08 * stag * residuo[c["regione"]]:
            lead.append(("passaparola", c["regione"], c["settore"]))

    # Tetto mensile di lead per regione
    rnd.shuffle(lead)
    per_reg, tenuti, scartati = {}, [], 0
    for l in lead:
        n = per_reg.get(l[1], 0)
        if n < PESO[l[1]] * 4 * stag:
            per_reg[l[1]] = n + 1
            tenuti.append(l)
        else:
            scartati += 1
    lead = tenuti
    if scartati:
        note.append(f"{scartati} lead persi: superato il tetto mensile delle regioni in cui lavori. Serve allargarsi ad altre regioni.")

    # Vendite
    freno = 0.85 if s["concorrente"] > 0 else 1.0
    usati = {c["nome"] for c in s["clienti"]} | {c["nome"] for c in s["coda"]}
    vendite = {k: 0 for k in SERVIZI}
    lead_canale = {k: 0 for k in CANALI}
    vend_canale = {k: 0 for k in CANALI}
    for canale, regione, settore in lead:
        lead_canale[canale] += 1
        pesi = [SERVIZI[k]["pref"] * s["trend_servizi"][k] for k in SERVIZI]
        serv = rnd.choices(list(SERVIZI), weights=pesi)[0]
        m = prezzi[serv]
        pr_reg = s["pressione"][regione]
        p = 0.10 * CANALI[canale] * (1 / m) ** (1.5 + 2 * pr_reg) * (0.6 + rep / 125) * freno * (1 - pr_reg)
        if rnd.random() < min(0.6, p):
            sv = SERVIZI[serv]
            nome = nome_azienda(settore, usati, rnd)
            usati.add(nome)
            codice, problema, richiesta, lo, hi = rnd.choice(RICHIESTE[(settore, serv)])
            problema = problema.replace("{n}", str(rnd.randint(lo, hi)))
            s["coda"].append({
                "id": s["prossimo_id"], "nome": nome, "servizio": serv, "regione": regione,
                "settore": settore, "canale": canale, "ore_restanti": sv["ore_avvio"],
                "codice": codice, "problema": problema, "richiesta": richiesta,
                "mese_vendita": mese, "prezzo": round(sv["una_tantum"] * m, 2),
                "canone": round(sv["canone"] * m, 2), "molt": m,
            })
            s["prossimo_id"] += 1
            s["acquisiti"][regione] += 1
            vendite[serv] += 1
            vend_canale[canale] += 1
            cronaca.append({"tipo": "vendita", "id": s["prossimo_id"] - 1, "testo": f"{nome} ({regione}) compra {serv} tramite {canale}. {problema}"})
            commesse[str(s["prossimo_id"] - 1)] = {
                "nome": nome, "regione": regione, "settore": settore, "servizio": serv, "canale": canale,
                "codice": codice, "problema": problema, "richiesta": richiesta, "mese_vendita": mese,
                "prezzo": round(sv["una_tantum"] * m, 2), "canone": round(sv["canone"] * m, 2), "ore": sv["ore_avvio"],
            }

    # Canoni dei clienti gia' attivi, con insoluti
    attivi = s["clienti"]
    n_inizio = len(attivi)
    ricavi_canoni, insoluti = 0.0, 0.0
    for c in attivi:
        if rnd.random() < 0.02 + (0.06 if c["soddisfazione"] < 50 else 0):
            insoluti += c["canone"]
        else:
            ricavi_canoni += c["canone"]

    # Consegna
    ore_cons = ore["consegna"] * fattore_consegna
    serve_mant = sum(SERVIZI[c["servizio"]]["ore_mese"] for c in attivi)
    cop_mant = 1.0 if serve_mant == 0 else min(1.0, ore_cons / serve_mant)
    libere = max(0.0, ore_cons - serve_mant)
    ricavi_ut, provvigioni, consegnate, disdette = 0.0, 0.0, 0, 0
    nuovi_clienti, resta = [], []
    ferme = []
    for com in s["coda"]:
        scheda, motivo = (None, "venduta questo mese") if com["mese_vendita"] == mese else leggi_lavoro(com["id"])
        if scheda is not None:
            uso = min(libere, com["ore_restanti"])
            com["ore_restanti"] -= uso
            libere -= uso
        elif com["mese_vendita"] < mese:
            ferme.append(f"{com['id']} ({motivo})")
        if scheda is None or com["ore_restanti"] > 1e-9:
            if mese - com["mese_vendita"] >= 4:
                disdette += 1
                commesse[str(com["id"])]["mese_disdetta"] = mese
                cronaca.append({"tipo": "disdetta", "id": com["id"], "testo": f"{com['nome']} ({com['regione']}) disdice dopo 4 mesi di attesa."})
            else:
                resta.append(com)
            continue
        commesse[str(com["id"])].update(scheda)
        commesse[str(com["id"])]["mese_consegna"] = mese
        cronaca.append({"tipo": "consegna", "id": com["id"], "testo": f"Consegnato a {com['nome']} ({com['regione']}): {scheda['soluzione']}"})
        consegnate += 1
        ricavi_ut += com["prezzo"]
        if com["canale"] == "rete":
            provvigioni += provv / 100 * (com["prezzo"] + com["canone"])
        attesa = mese - com["mese_vendita"]
        if com["canone"] > 0:
            sodd = clamp(72 - 6 * (attesa - 1) - 10 * (com["molt"] - 1) + rnd.uniform(-5, 5), 0, 100)
            nuovi_clienti.append({
                "id": com["id"], "nome": com["nome"], "servizio": com["servizio"],
                "regione": com["regione"], "settore": com["settore"], "canone": com["canone"],
                "soddisfazione": round(sodd, 1), "dal_mese": mese,
            })
    s["coda"] = resta
    s["consegne_totali"] += consegnate
    ore_inutilizzate = libere

    # Assistenza, soddisfazione, abbandoni
    serve_ass = 1.5 * len(attivi)
    cop_ass = 1.0 if serve_ass == 0 else min(1.0, ore["assistenza"] / serve_ass)
    rimasti, persi = [], 0
    for c in attivi:
        delta = 3 * cop_ass - 8 * (1 - cop_ass) - 10 * (1 - cop_mant) + rnd.uniform(-3, 3)
        c["soddisfazione"] = round(clamp(c["soddisfazione"] + delta, 0, 100), 1)
        p_churn = 0.02 + max(0, 60 - c["soddisfazione"]) / 100 * 0.25 + 0.04 * s["pressione"][c["regione"]]
        if rnd.random() < p_churn:
            persi += 1
            commesse[str(c["id"])]["mese_perso"] = mese
            cronaca.append({"tipo": "perso", "id": c["id"], "testo": f"{c['nome']} ({c['regione']}) lascia NodoZero."})
        else:
            rimasti.append(c)
    s["clienti"] = rimasti + nuovi_clienti

    # Reputazione
    ritardi = sum(1 for com in s["coda"] if mese - com["mese_vendita"] >= 2)
    media = (sum(c["soddisfazione"] for c in s["clienti"]) / len(s["clienti"])) if s["clienti"] else 50.0
    obiettivo = media + min(10, s["consegne_totali"] * 0.3) - 2 * ritardi - 3 * disdette
    s["reputazione"] = round(clamp(rep + 0.2 * (obiettivo - rep) + min(2, ore["contenuti"] / 40), 0, 100), 1)

    # Concorrenza locale: reagisce alla quota che hai nella regione
    per_regione = {r: 0 for r in REGIONI}
    for c in s["clienti"]:
        per_regione[c["regione"]] += 1
    for r in REGIONI:
        bersaglio = min(0.5, 2.5 * per_regione[r] / potenziale(r))
        s["pressione"][r] = round(s["pressione"][r] + 0.25 * (bersaglio - s["pressione"][r]), 3)
        if bersaglio >= 0.3 and s["pressione"][r] >= 0.2 and r in reg:
            note.append(f"Concorrenza forte in {r} (pressione {s['pressione'][r]:.2f}): vendite piu' difficili e clienti piu' sensibili al prezzo.")

    # Conto economico (semplificato)
    costo_ore = ore_extra * COSTO_ORA_EXTRA
    struttura = costo_struttura(n_inizio)
    ricavi = ricavi_ut + ricavi_canoni
    costi = provvigioni + costo_ore + struttura
    imposte = max(0.0, ALIQUOTA * (ricavi - costi))
    netto = ricavi - costi - imposte
    s["cassa"] = round(s["cassa"] + netto, 2)
    s["ore_extra_prec"] = ore_extra
    s["ricavi_totali"] = round(s["ricavi_totali"] + ricavi, 2)
    if s["cassa"] < 0:
        s["mesi_in_rosso"] += 1
        note.append(f"CASSA IN ROSSO ({s['cassa']:.0f} euro). Un altro mese cosi' e l'azienda chiude.")
        if s["mesi_in_rosso"] >= 2:
            s["fallita"] = True
            note.append("L'AZIENDA CHIUDE: cassa in rosso per due mesi di fila.")
            cronaca.append({"tipo": "evento", "testo": "NodoZero chiude: cassa in rosso per due mesi di fila."})
    else:
        s["mesi_in_rosso"] = 0

    # Mercato del prossimo mese
    for t in (s["trend_servizi"], s["trend_settori"]):
        for k in t:
            t[k] = round(clamp(t[k] + rnd.uniform(-0.08, 0.08) + 0.05 * (1 - t[k]), 0.6, 1.5), 2)
    if s["concorrente"] > 0:
        s["concorrente"] -= 1
    s["mese"] = mese
    salva(F_STATO, s)

    # Storico
    canoni_attivi = round(sum(c["canone"] for c in s["clienti"]), 2)
    riga = {
        "mese": mese, "periodo": periodo, "lead": len(lead), "vendite": sum(vendite.values()),
        "consegne": consegnate, "clienti_attivi": len(s["clienti"]), "clienti_persi": persi,
        "segnalatori": len(s["segnalatori"]), "ricavi": round(ricavi, 2),
        "canoni_attivi": canoni_attivi, "insoluti": round(insoluti, 2),
        "provvigioni": round(provvigioni, 2), "costo_ore_extra": round(costo_ore, 2),
        "costi_struttura": struttura, "imposte": round(imposte, 2), "netto": round(netto, 2),
        "cassa": s["cassa"], "reputazione": s["reputazione"],
        "soddisfazione_media": round(media, 1), "ore_capacita": round(cap),
        "commesse_in_coda": len(s["coda"]), "commesse_disdette": disdette,
    }
    nuovo = not F_STORICO.exists() or F_STORICO.stat().st_size == 0
    with F_STORICO.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(riga))
        if nuovo:
            w.writeheader()
        w.writerow(riga)

    # Avvisi
    if cop_mant < 1:
        note.append(f"Lavoro ricorrente coperto solo al {cop_mant:.0%}: soddisfazione in calo, servono piu' ore di consegna.")
    if cop_ass < 1:
        note.append(f"Assistenza coperta solo al {cop_ass:.0%} (servivano {serve_ass:.0f} ore).")
    if cop_rete < 1:
        note.append(f"Cura dei segnalatori coperta solo al {cop_rete:.0%} (serviva 1 ora ciascuno, {serve_cura:.0f} in tutto): ne perdi di piu'.")
    if ferme:
        note.append("Commesse ferme perche' il lavoro non e' stato prodotto: " + "; ".join(ferme) + ". Vedi lavori/DA-FARE.md.")
    if ritardi:
        note.append(f"{ritardi} commesse in ritardo di 2+ mesi: la reputazione ne risente.")
    if disdette:
        note.append(f"{disdette} commesse disdette dai clienti dopo 4 mesi di attesa: ricavo perso e reputazione in calo.")
    if insoluti:
        note.append(f"Canoni non pagati questo mese: {insoluti:.0f} euro.")
    if ore_inutilizzate > 20:
        note.append(f"{ore_inutilizzate:.0f} ore di consegna inutilizzate.")
    if cap - sum(ore.values()) > 0.5:
        note.append(f"{cap - sum(ore.values()):.0f} ore di capacita' non assegnate.")

    # Fotografia del mondo per mondo.html
    storia.append({
        "mese": mese, "periodo": periodo, "kpi": riga,
        "clienti": [[c["id"], c["nome"], c["regione"], c["settore"], c["servizio"],
                     c["soddisfazione"], c["canone"], c["dal_mese"]] for c in s["clienti"]],
        "segnalatori": {r: n for r, n in conta.items() if n},
        "pressione": {r: v for r, v in s["pressione"].items() if v >= 0.01},
        "acquisiti": {r: n for r, n in s["acquisiti"].items() if n},
        "focus": {"regioni": reg, "settori": sett},
        "prezzi": prezzi, "ore": ore, "ore_extra": ore_extra, "provvigione": provv,
        "coda": [[c["id"], round(c["ore_restanti"])] for c in s["coda"]],
        "cronaca": cronaca, "avvisi": note, "fallita": s["fallita"],
    })
    scrivi_mondo(storia, commesse)
    scrivi_da_fare(s)

    # Report
    D_REG.mkdir(exist_ok=True)
    r = [f"# Mese {mese} - {periodo} (SIMULAZIONE)", ""]
    r += ["## Risultati", "", "| Voce | Valore |", "|---|---|"]
    for k, v in riga.items():
        if k not in ("mese", "periodo"):
            r.append(f"| {k} | {v} |")
    r += ["", "## Lead e vendite per canale", "", "| Canale | Lead | Vendite |", "|---|---|---|"]
    for k in CANALI:
        r.append(f"| {k} | {lead_canale[k]} | {vend_canale[k]} |")
    r += ["", "## Vendite per servizio", ""]
    r += [f"- {k}: {v}" for k, v in vendite.items()]
    r += ["", f"Segnalatori: +{nuovi_segn} / -{persi_segn}. Stagionalita' del mese: {stag}.", ""]
    r += ["## Regioni in cui hai clienti o segnalatori", "",
          "| Regione | Clienti attivi | Acquisiti / potenziale | Segnalatori / tetto | Pressione concorrenti |", "|---|---|---|---|---|"]
    for x in REGIONI:
        if per_regione[x] or conta[x] or s["acquisiti"][x]:
            r.append(f"| {x} | {per_regione[x]} | {s['acquisiti'][x]} / {potenziale(x)} | {conta[x]} / {tetto_segnalatori(x)} | {s['pressione'][x]:.2f} |")
    r += ["", "## Avvisi ed eventi", ""]
    r += [f"- {n}" for n in note] or ["- Nessuno."]
    r += ["", "## Mercato per il prossimo mese (1.00 = domanda normale)", ""]
    r.append("Servizi: " + ", ".join(f"{k} {v}" for k, v in s["trend_servizi"].items()))
    r.append("")
    r.append("Settori: " + ", ".join(f"{k} {v}" for k, v in s["trend_settori"].items()))
    if s["concorrente"] > 0:
        r += ["", f"Concorrente nazionale a basso prezzo ancora attivo per {s['concorrente']} mese/i."]
    r.append("")
    testo = "\n".join(r)
    (D_REG / f"mese-{mese:02d}.md").write_text(testo, encoding="utf-8")
    print(testo)


def mostra():
    s = carica(F_STATO) or stato_iniziale()
    print(f"Mese {s['mese']} | cassa {s['cassa']:.0f} EUR | ricavi totali {s['ricavi_totali']:.0f} EUR" + (" | AZIENDA CHIUSA" if s["fallita"] else ""))
    print(f"Clienti attivi {len(s['clienti'])} | segnalatori {len(s['segnalatori'])} | commesse in coda {len(s['coda'])}")
    print(f"Reputazione {s['reputazione']} | ore extra pagate il mese scorso {s['ore_extra_prec']} | pubblico {s['pubblico']:.0f}")
    print(f"Costi di struttura del prossimo mese: {costo_struttura(len(s['clienti']))} EUR")
    print("Trend servizi:", s["trend_servizi"])
    print("Trend settori:", s["trend_settori"])
    print("Pressione concorrenti:", {r: v for r, v in s["pressione"].items() if v >= 0.01})


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "--stato":
        mostra()
    elif arg == "--reset":
        salva(F_STATO, stato_iniziale())
        F_STORICO.write_text("", encoding="utf-8")
        scrivi_mondo([], {})
        scrivi_da_fare(stato_iniziale())
        print("Simulazione riportata al mese 0. I report in registro/ restano come archivio.")
    elif arg == "":
        passo()
    else:
        print(__doc__)
