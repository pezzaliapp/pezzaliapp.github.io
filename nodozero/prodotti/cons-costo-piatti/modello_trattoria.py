# SIMULAZIONE - modello di calcolo NodoZero per trattorie, osterie e pizzerie (prodotto cons-costo-piatti, versione 7).
# Versione 7 (mese 12): locale 76 (pizzeria di quartiere per famiglie: menu bambini, fritti, bibite da tavolo, +20%); voci di
# listino in coda (surgelati da friggitrice, wurstel, stracchino, carciofini, olive, gelato, succo, bibita da 1,5 l, crema di
# nocciole) e, solo nel locale 76, un controllo che confronta le strade di ritocco del listino ('controlli', gia' previsto).
# Nessuna funzione cambiata: i locali 21, 22, 27, 28, 32, 33, 48, 49 e 71 danno la stessa stampa di prima.
# Versione 6 (mese 11): locale 71 (pizzeria con cucina toscana e griglia); voci di listino in coda per la cucina toscana
# (lombata da bistecca, rifilature, cinghiale, fegatini, salumi e pecorino, cavolo nero, cannellini, pane toscano, birra chiara).
# Nessuna funzione cambiata: i locali 21, 22, 27, 28, 32, 33, 48 e 49 danno la stessa stampa di prima.
# Versione 5 (mese 9): lavoro a mano per porzione facoltativo ('min' nel menu, 'costo_ora' nel locale), stampato a parte e
# mai dentro il food cost; voci di listino per cucina emiliana e per pizzeria (una pizza e' una ricetta: panetto + farcitura).
# I locali 21, 22, 27, 28, 32 e 33 danno la stessa stampa di prima.
# Versione 4 (mese 6): gruppi di piatti facoltativi ('cat' nel menu) con aumento e margine per gruppo, controllo dei
# prezzi incoerenti nello stesso gruppo, nuove voci di listino in coda. I locali 21, 22, 27 e 28 danno gli stessi numeri.
# Nomi dei locali, ricette, prezzi e volumi sono inventati: numeri d'esempio, non dati reali.
# Solo libreria standard. Uso:
#   python3 modello_trattoria.py            -> stampa le analisi di tutti i locali d'esempio
#   python3 modello_trattoria.py 21         -> solo la commessa 21
#   python3 modello_trattoria.py 21 --md    -> tabella e ricette in markdown, da incollare nella relazione
#
# Metodo:
#   prezzo netto   = prezzo in menu / 1,10 (IVA 10% sulla somministrazione, bevande comprese)
#   costo porzione = somma su ogni ingrediente di quantita' x prezzo / resa
#                    (quantita' in grammi per i prodotti a kg, in ml per quelli a litro, in pezzi per quelli a pezzo;
#                     resa = parte utilizzabile dopo pulizia, cottura, ammollo o spreco: 0,60 vuol dire che di 1 kg
#                     comprato arrivano nel piatto 600 g, quindi il costo vero al kg e' prezzo / 0,60)
#   food cost      = costo porzione / prezzo netto
#   margine        = prezzo netto - costo porzione (resta per personale, affitto, energia e utile)
#   aumento        = costo porzione x a / (1 + a), con a = aumento medio delle materie prime
#   raccomandazioni: ogni azione e' una modifica del modello; il valore e' la differenza di margine mensile.
#   Il totale si calcola applicando le azioni una dopo l'altra, cosi' non si conta due volte lo stesso euro.

import copy
import sys

# ---------------------------------------------------------------------------------------------
# Listino d'esempio PRIMA dell'aumento, all'ingrosso, IVA esclusa.
# chiave: (descrizione, prezzo, unita' 'kg' | 'l' | 'pz', resa standard)
# ---------------------------------------------------------------------------------------------
LISTINO = {
    # carni e salumi
    'ossobuco':       ('ossobuco di vitello (stinco a fette)', 15.00, 'kg', 1.00),
    'carre_vitello':  ('carre\' di vitello con osso', 24.00, 'kg', 0.86),
    'fesa_vitello':   ('fesa di vitello', 19.00, 'kg', 0.95),
    'lonza_maiale':   ('lonza di maiale', 8.50, 'kg', 0.95),
    'manzo_brasato':  ('manzo da brasare (cappello del prete / guancia), resa in cottura', 14.00, 'kg', 0.62),
    'manzo_bollito':  ('manzo da bollito (biancostato, lingua, testina in media)', 11.00, 'kg', 0.65),
    'controfiletto':  ('controfiletto di manzo per carpaccio', 28.00, 'kg', 0.85),
    'macinato':       ('macinato di manzo e maiale', 9.50, 'kg', 1.00),
    'trippa':         ('trippa precotta', 6.50, 'kg', 1.00),
    'nervetti':       ('nervetti bolliti pronti', 8.00, 'kg', 1.00),
    'costine':        ('costine e puntine di maiale', 7.00, 'kg', 1.00),
    'cotenne':        ('cotenne e piedino di maiale', 4.00, 'kg', 1.00),
    'verzini':        ('verzini (salamini da cuocere)', 9.50, 'kg', 1.00),
    'luganega':       ('salsiccia luganega', 9.00, 'kg', 1.00),
    'fegato':         ('fegato di vitello', 14.00, 'kg', 0.92),
    'pollo':          ('cosce di pollo', 5.50, 'kg', 0.75),
    'rifilature':     ('rifilature di carre\' di vitello (gia\' pagate nel costo della costoletta)', 0.00, 'kg', 1.00),
    'salame':         ('salame nostrano', 16.00, 'kg', 0.95),
    'coppa':          ('coppa stagionata', 18.00, 'kg', 0.95),
    'bresaola':       ('bresaola', 32.00, 'kg', 0.97),
    'lardo':          ('lardo', 14.00, 'kg', 0.95),
    'pancetta':       ('pancetta', 11.00, 'kg', 1.00),
    # pesce
    'persico':        ('filetti di pesce persico', 34.00, 'kg', 1.00),
    'missoltini':     ('missoltini (agoni essiccati)', 40.00, 'kg', 0.85),
    'stoccafisso':    ('stoccafisso secco (resa dopo ammollo e pulizia)', 30.00, 'kg', 2.10),
    'sarde':          ('sarde fresche (resa pulite e aperte)', 6.00, 'kg', 0.55),
    'seppie':         ('seppie fresche (resa pulite)', 12.00, 'kg', 0.60),
    'calamari':       ('calamari (resa puliti)', 14.00, 'kg', 0.75),
    'gamberi':        ('mazzancolle (resa sgusciate)', 18.00, 'kg', 0.60),
    'latterini':      ('latterini / acquadelle', 9.00, 'kg', 0.95),
    'vongole':        ('vongole veraci (peso col guscio)', 13.00, 'kg', 1.00),
    'acciughe':       ('acciughe sotto sale (resa pulite)', 18.00, 'kg', 0.70),
    'nero_seppia':    ('nero di seppia in bustine', 40.00, 'kg', 1.00),
    # formaggi, latticini, uova
    'taleggio':       ('formaggio a crosta lavata', 11.50, 'kg', 0.95),
    'gorgonzola':     ('gorgonzola', 10.50, 'kg', 0.95),
    'grana':          ('grana padano', 13.50, 'kg', 0.95),
    'alpe':           ('formaggio d\'alpe stagionato', 18.00, 'kg', 0.93),
    'latteria':       ('formaggio latteria da fondere', 10.00, 'kg', 0.97),
    'burro':          ('burro', 9.50, 'kg', 1.00),
    'mascarpone':     ('mascarpone', 8.00, 'kg', 1.00),
    'latte':          ('latte intero', 1.10, 'l', 1.00),
    'uova':           ('uova', 0.25, 'pz', 1.00),
    # secco, verdure, varie
    'carnaroli':      ('riso carnaroli', 3.20, 'kg', 1.00),
    'vialone':        ('riso vialone nano', 3.40, 'kg', 1.00),
    'zafferano':      ('zafferano in pistilli', 9000.00, 'kg', 1.00),
    'saraceno':       ('farina di grano saraceno', 2.80, 'kg', 1.00),
    'farina':         ('farina 00', 0.90, 'kg', 1.00),
    'mais':           ('farina di mais per polenta', 1.40, 'kg', 1.00),
    'spaghetti':      ('spaghetti di grano duro', 2.20, 'kg', 1.00),
    'bigoli':         ('bigoli', 4.50, 'kg', 1.00),
    'pasta_secca':    ('pasta secca corta', 1.60, 'kg', 1.00),
    'pangrattato':    ('pangrattato', 2.00, 'kg', 1.00),
    'pane_raffermo':  ('pane raffermo', 0.50, 'kg', 1.00),
    'patate':         ('patate', 1.10, 'kg', 0.85),
    'verza':          ('verza', 1.20, 'kg', 0.80),
    'cipolle':        ('cipolle', 1.00, 'kg', 0.90),
    'piselli':        ('piselli fini surgelati', 3.50, 'kg', 1.00),
    'borlotti':       ('fagioli borlotti secchi (resa dopo ammollo)', 4.00, 'kg', 2.20),
    'zucca':          ('zucca (resa pulita)', 1.50, 'kg', 0.70),
    'verdure':        ('verdure miste (sedano, carota, zucchine)', 1.80, 'kg', 0.85),
    'insalata':       ('insalata e rucola', 4.50, 'kg', 0.85),
    'pomodoro':       ('passata di pomodoro', 1.40, 'kg', 1.00),
    'amaretti':       ('amaretti', 9.00, 'kg', 1.00),
    'mostarda':       ('mostarda', 12.00, 'kg', 1.00),
    'savoiardi':      ('savoiardi', 7.00, 'kg', 1.00),
    'zucchero':       ('zucchero', 1.10, 'kg', 1.00),
    'mandorle':       ('mandorle', 12.00, 'kg', 1.00),
    'caffe':          ('caffe\' in grani', 18.00, 'kg', 1.00),
    'olio':           ('olio extravergine', 7.00, 'l', 1.00),
    'olio_frittura':  ('olio di semi per frittura (quota assorbita e cambi)', 2.20, 'l', 1.00),
    'aceto':          ('aceto di vino', 1.20, 'l', 1.00),
    'varie':          ('varie: aromi, sale, brodo, guarnizioni (forfait a porzione)', 1.00, 'pz', 1.00),
    'giardiniera':    ('giardiniera, sottaceti, miele (forfait a tagliere)', 1.00, 'pz', 1.00),
    'pane_coperto':   ('pane, grissini e burro del coperto (a persona)', 1.00, 'pz', 1.00),
    # bevande
    'vino_sfuso':     ('vino della casa sfuso', 2.40, 'l', 1.00),
    'vino_calice':    ('vino in bottiglia per la mescita al calice (bottiglia media 6,50 euro)', 8.67, 'l', 0.85),
    'vino_bottiglia': ('vino in bottiglia della carta (costo medio a bottiglia)', 8.00, 'pz', 1.00),
    'prosecco':       ('vino frizzante per spritz', 4.00, 'l', 1.00),
    'bitter':         ('bitter da aperitivo', 12.00, 'l', 1.00),
    'acqua75':        ('acqua minerale 0,75 l', 0.32, 'pz', 1.00),
    'acqua50':        ('acqua minerale 0,5 l', 0.22, 'pz', 1.00),
    # --- aggiunti in versione 4 (commesse 32 e 33); le voci sopra non cambiano ---
    'sopressa':       ('sopressa veneta', 14.00, 'kg', 0.95),
    'formaggio_piastra': ('formaggio fresco da piastra', 9.00, 'kg', 0.95),
    'porcini':        ('funghi porcini freschi (resa dopo pulizia e scarto)', 30.00, 'kg', 0.70),
    'porcini_surg':   ('funghi porcini surgelati (resa dopo scongelamento)', 17.00, 'kg', 0.85),
    'funghi_misti':   ('funghi coltivati misti (champignon e pioppini)', 6.00, 'kg', 0.85),
    'pasta_uovo':     ('tagliatelle fresche all\'uovo', 6.50, 'kg', 1.00),
    'scottona':       ('controfiletto di scottona per tagliata (resa dopo rifilatura e griglia)', 22.00, 'kg', 0.78),
    'capocollo':      ('coppa di maiale fresca a braciole (resa alla griglia)', 8.00, 'kg', 0.80),
    'coniglio':       ('coniglio intero (resa dopo pulizia, porzionatura e avanzi)', 9.00, 'kg', 0.70),
    'girello':        ('girello di vitello (resa in cottura)', 17.00, 'kg', 0.70),
    'tonno':          ('tonno sott\'olio', 14.00, 'kg', 1.00),
    'maionese':       ('maionese', 4.50, 'kg', 1.00),
    'guancia':        ('guancia di manzo (resa in cottura)', 12.00, 'kg', 0.60),
    'anatra':         ('petto d\'anatra (resa rifilato e cotto)', 22.00, 'kg', 0.70),
    'agnello':        ('costolette d\'agnello (carre\' alla francese)', 26.00, 'kg', 0.85),
    'filetto_maiale': ('filetto di maiale', 11.00, 'kg', 0.90),
    'filetto_manzo':  ('filetto di manzo (resa dopo rifilatura)', 42.00, 'kg', 0.85),
    'asparagi':       ('asparagi (resa pelati)', 6.00, 'kg', 0.60),
    'radicchio':      ('radicchio tardivo (resa pulito)', 5.00, 'kg', 0.70),
    'noci':           ('gherigli di noce', 14.00, 'kg', 1.00),
    'calice_base':    ('vino al calice, etichette base', 8.00, 'l', 0.85),
    'calice_medio':   ('vino al calice, etichette medie', 12.00, 'l', 0.85),
    'calice_alto':    ('vino al calice, etichette importanti', 18.67, 'l', 0.85),
    # --- aggiunti in versione 5 (commesse 48 e 49); le voci sopra non cambiano ---
    # cucina emiliana (commessa 48)
    'crudo':          ('prosciutto crudo stagionato disossato', 19.00, 'kg', 0.92),
    'mortadella':     ('mortadella', 9.00, 'kg', 0.97),
    'parmigiano':     ('parmigiano reggiano 24 mesi (resa: crosta e fondo della forma)', 16.00, 'kg', 0.92),
    'cappone':        ('cappone intero per il brodo (peso a crudo per porzione di brodo)', 9.50, 'kg', 1.00),
    'ossa_manzo':     ('ossa e muscolo di manzo per il brodo', 5.00, 'kg', 1.00),
    'lingua':         ('lingua di manzo (resa pelata e cotta)', 10.00, 'kg', 0.65),
    'cotechino':      ('cotechino fresco (resa in cottura)', 8.50, 'kg', 0.85),
    'ricotta':        ('ricotta vaccina', 5.00, 'kg', 1.00),
    'erbette':        ('erbette e spinaci (resa puliti e cotti)', 3.00, 'kg', 0.55),
    'strutto':        ('strutto', 3.50, 'kg', 1.00),
    'squacquerone':   ('formaggio fresco cremoso a pasta molle', 8.00, 'kg', 1.00),
    'alchermes':      ('liquore rosso per dolci', 10.00, 'l', 1.00),
    'lambrusco':      ('vino rosso frizzante della casa, bottiglia 0,75 l', 3.20, 'pz', 1.00),
    'tortellini_lab': ('tortellini freschi di laboratorio, chiusi a macchina', 13.00, 'kg', 1.00),
    # pizzeria a lunga lievitazione (commessa 49)
    'farina_t1':      ('farina tipo 1 macinata a pietra (resa: panetti buttati)', 1.30, 'kg', 1.00),
    'farina_cereali': ('miscela di farine ai cereali e semi per l\'impasto speciale', 2.60, 'kg', 1.00),
    'pelati':         ('pomodoro pelato di qualita\'', 2.60, 'kg', 1.00),
    'pomodorini':     ('pomodorini rossi e gialli in barattolo', 4.50, 'kg', 1.00),
    'fiordilatte':    ('fiordilatte (resa sgocciolato)', 6.80, 'kg', 0.92),
    'bufala':         ('mozzarella di bufala (resa sgocciolata)', 12.00, 'kg', 0.90),
    'burrata':        ('burrata', 11.50, 'kg', 1.00),
    'stracciatella':  ('stracciatella', 10.50, 'kg', 1.00),
    'crudo_24':       ('prosciutto crudo stagionato 24 mesi disossato', 24.00, 'kg', 0.92),
    'salame_piccante': ('salame piccante', 14.00, 'kg', 0.97),
    'friarielli':     ('friarielli saltati sott\'olio', 7.50, 'kg', 1.00),
    'nduja':          ('salame spalmabile piccante', 18.00, 'kg', 1.00),
    'pistacchio_crema': ('pesto di pistacchio', 28.00, 'kg', 1.00),
    'pistacchio_granella': ('granella di pistacchio', 36.00, 'kg', 1.00),
    'provola':        ('provola affumicata', 9.50, 'kg', 0.95),
    'cartone':        ('cartone per pizza da asporto', 0.22, 'pz', 1.00),
    'birra_fusto':    ('birra artigianale in fusto (resa: schiuma, prima spillatura e fine fusto)', 4.20, 'l', 0.90),
    'birra_bottiglia': ('birra artigianale in bottiglia 0,75 l', 5.20, 'pz', 1.00),
    'bibita':         ('bibita in lattina', 0.45, 'pz', 1.00),
    # --- aggiunti in versione 6 (commessa 71, pizzeria con cucina toscana); le voci sopra non cambiano ---
    'lombata':        ('lombata di manzo con osso per bistecca (resa: rifilatura, punte e osso di testa non venduti)', 19.00, 'kg', 0.85),
    'rifilature_manzo': ('rifilature magre della lombata (gia\' pagate nel costo della bistecca)', 0.00, 'kg', 1.00),
    'cinghiale':      ('polpa di cinghiale (resa in cottura)', 11.00, 'kg', 0.65),
    'fegatini':       ('fegatini di pollo (resa puliti)', 6.00, 'kg', 0.90),
    'finocchiona':    ('salame al finocchio', 17.00, 'kg', 0.95),
    'pecorino':       ('pecorino stagionato (resa: crosta)', 15.00, 'kg', 0.92),
    'cotto':          ('prosciutto cotto', 11.00, 'kg', 0.97),
    'salsiccia':      ('salsiccia di maiale fresca (resa in cottura)', 8.50, 'kg', 0.85),
    'cavolo_nero':    ('cavolo nero (resa pulito)', 3.50, 'kg', 0.65),
    'cannellini':     ('fagioli cannellini secchi (resa dopo ammollo e cottura)', 3.80, 'kg', 2.40),
    'pane_toscano':   ('pane toscano senza sale', 2.60, 'kg', 1.00),
    'cantucci':       ('cantucci alle mandorle', 11.00, 'kg', 1.00),
    'vin_santo':      ('vino dolce da dessert', 9.00, 'l', 1.00),
    'birra_chiara':   ('birra chiara in fusto (resa: schiuma e fine fusto)', 2.30, 'l', 0.92),
    # --- aggiunti in versione 7 (commessa 76, pizzeria di quartiere per famiglie); le voci sopra non cambiano ---
    'patatine':       ('patatine surgelate prefritte (resa: peso perso in frittura)', 1.60, 'kg', 0.75),
    'crocchette':     ('crocchette di patate surgelate', 4.20, 'kg', 1.00),
    'olive_ascolane': ('olive ripiene impanate surgelate', 9.50, 'kg', 1.00),
    'mozzarelline':   ('mozzarelline impanate surgelate', 7.50, 'kg', 1.00),
    'wurstel':        ('wurstel di suino e pollo', 5.50, 'kg', 1.00),
    'stracchino':     ('stracchino', 7.00, 'kg', 1.00),
    'carciofini':     ('carciofini sott\'olio (resa sgocciolati)', 8.00, 'kg', 0.85),
    'olive_nere':     ('olive nere denocciolate (peso sgocciolato)', 6.50, 'kg', 1.00),
    'gelato':         ('gelato in vaschetta per le coppette', 6.00, 'kg', 1.00),
    'succo':          ('succo di frutta in brick 0,2 l', 0.35, 'pz', 1.00),
    'bibita15':       ('bibita in bottiglia 1,5 l', 0.95, 'pz', 1.00),
    'crema_nocciole': ('crema spalmabile alle nocciole', 9.00, 'kg', 1.00),
}

IVA = 0.10


# ---------------------------------------------------------------------------------------------
# Motore di calcolo
# ---------------------------------------------------------------------------------------------
def prezzo_oggi(loc, k):
    """Prezzo d'acquisto attuale (gia' aumentato) di un ingrediente per il locale."""
    _d, p, _u, _r = LISTINO[k]
    if k in loc.get('prezzi_propri', {}):
        p = loc['prezzi_propri'][k]
    if k in ('varie', 'giardiniera', 'pane_coperto'):
        return p  # forfait gia' espresso in euro di oggi
    return p * (1 + loc['aumento'])


def resa(loc, k):
    return loc.get('rese', {}).get(k, LISTINO[k][3])


def costo_riga(loc, k, q):
    _d, _p, u, _r = LISTINO[k]
    div = 1000.0 if u in ('kg', 'l') else 1.0
    return q / div * prezzo_oggi(loc, k) / resa(loc, k)


def costo_ricetta(loc, ricetta):
    tot = 0.0
    for k, q in ricetta:
        if k.startswith('@'):
            tot += q * costo_sotto(loc, k[1:])
        else:
            tot += costo_riga(loc, k, q)
    return tot


def costo_sotto(loc, nome):
    s = loc['sottoricette'][nome]
    if isinstance(s, dict) and 'media' in s:
        voci = s['media']
        return sum(costo_sotto(loc, v) for v in voci) / len(voci)
    return costo_ricetta(loc, s)


def valuta(loc):
    righe = []
    tot = dict(ricavi=0.0, costo=0.0, margine=0.0, aumento=0.0, pezzi=0)
    for p in loc['menu']:
        if p['pz'] <= 0:
            continue
        netto = p['prezzo'] / (1 + IVA)
        c = costo_ricetta(loc, p['ricetta'])
        a = loc['aumento']
        aum = c * a / (1 + a)
        m = netto - c
        r = dict(nome=p['nome'], prezzo=p['prezzo'], netto=netto, costo=c, fc=c / netto,
                 margine=m, pz=p['pz'], mmese=m * p['pz'], aum=aum, aummese=aum * p['pz'])
        righe.append(r)
        tot['ricavi'] += netto * p['pz']
        tot['costo'] += c * p['pz']
        tot['margine'] += m * p['pz']
        tot['aumento'] += aum * p['pz']
        tot['pezzi'] += p['pz']
    return righe, tot


def piatto(loc, nome):
    for p in loc['menu']:
        if p['nome'] == nome:
            return p
    raise KeyError(nome)


def consumo_mensile(loc, k):
    """kg (o l, o pezzi) di un ingrediente che arrivano nei piatti in un mese, e quanto costano."""
    q_tot, eur = 0.0, 0.0
    def visita(ric, molt):
        nonlocal q_tot, eur
        for kk, q in ric:
            if kk.startswith('@'):
                s = loc['sottoricette'][kk[1:]]
                if isinstance(s, dict):
                    for v in s['media']:
                        visita(loc['sottoricette'][v], molt * q / len(s['media']))
                else:
                    visita(s, molt * q)
            elif kk == k:
                q_tot += q * molt
                eur += costo_riga(loc, kk, q) * molt
    for p in loc['menu']:
        visita(p['ricetta'], p['pz'])
    div = 1000.0 if LISTINO[k][2] in ('kg', 'l') else 1.0
    return q_tot / div, eur


# --- azioni (ognuna modifica una copia del locale) ---
def az_prezzo(loc, nome, nuovo, calo):
    p = piatto(loc, nome)
    p['prezzo'] = nuovo
    p['pz'] = round(p['pz'] * (1 - calo))


def az_grammi(loc, nome, k, nuovi):
    """Cambia la quantita' di un ingrediente in un piatto (o in una sotto-ricetta se nome inizia con @)."""
    ric = loc['sottoricette'][nome[1:]] if nome.startswith('@') else piatto(loc, nome)['ricetta']
    for i, (kk, q) in enumerate(ric):
        if kk == k:
            ric[i] = (kk, nuovi)
            return
    raise KeyError((nome, k))


def az_ricetta(loc, nome, ricetta):
    if nome.startswith('@'):
        loc['sottoricette'][nome[1:]] = ricetta
    else:
        piatto(loc, nome)['ricetta'] = ricetta


def az_resa(loc, k, nuova):
    loc.setdefault('rese', {})[k] = nuova


def az_nuovo(loc, nome, prezzo, pz, ricetta):
    loc['menu'].append(dict(nome=nome, prezzo=prezzo, pz=pz, ricetta=ricetta))


def az_volumi(loc, nome, pz):
    piatto(loc, nome)['pz'] = pz


def az_sposta(loc, da, quote):
    """Toglie un piatto; una parte dei suoi clienti sceglie altri piatti (quote = {piatto: frazione})."""
    p = piatto(loc, da)
    for altro, f in quote.items():
        piatto(loc, altro)['pz'] += round(p['pz'] * f)
    p['pz'] = 0


def valuta_azioni(loc):
    base = valuta(loc)[1]['margine']
    singole, cumulate = [], []
    cur = copy.deepcopy(loc)
    prec = base
    for titolo, fn in loc['azioni']:
        c1 = copy.deepcopy(loc)
        fn(c1)
        singole.append((titolo, valuta(c1)[1]['margine'] - base))
        fn(cur)
        m = valuta(cur)[1]['margine']
        cumulate.append((titolo, m - prec))
        prec = m
    return singole, cumulate, prec - base, cur


# --- versione 4: categorie e coerenza dei prezzi (facoltative: i locali senza 'cat' non cambiano) ---
def per_categoria(loc):
    """Ricavi, margine e aumento per categoria di piatto ('cat' nel menu), con le quote sul totale."""
    righe, tot = valuta(loc)
    cat = {}
    for p, r in zip([p for p in loc['menu'] if p['pz'] > 0], righe):
        c = cat.setdefault(p.get('cat', 'altro'), dict(ricavi=0.0, costo=0.0, margine=0.0, aumento=0.0, pezzi=0))
        c['ricavi'] += r['netto'] * r['pz']
        c['costo'] += r['costo'] * r['pz']
        c['margine'] += r['mmese']
        c['aumento'] += r['aummese']
        c['pezzi'] += r['pz']
    return cat, tot


def categorie_md(loc):
    cat, tot = per_categoria(loc)
    out = ['| Gruppo di piatti | Ricavi netti/mese | Quota ricavi | Food cost | Margine/mese | Aumento/mese | Quota aumento |',
           '|---|---|---|---|---|---|---|']
    for n, c in cat.items():
        out.append(f"| {n} | {e(c['ricavi'], 0)} | {c['ricavi']/tot['ricavi']*100:.0f}% | {c['costo']/c['ricavi']*100:.0f}% | "
                   f"{e(c['margine'], 0)} | {e(c['aumento'], 0)} | {c['aumento']/tot['aumento']*100:.0f}% |")
    return '\n'.join(out)


def incoerenze(loc, scarto=0.25, minimo=1.00):
    """Prezzi incoerenti (lezione della commessa 25): nello stesso gruppo, un piatto che costa di materie almeno il 25%
    (e almeno 1 euro) in piu' di un altro ma si vende allo stesso prezzo o meno.
    Restituisce le coppie (caro, economico, differenza di costo, prezzo caro, prezzo economico)."""
    righe, _t = valuta(loc)
    menu = [p for p in loc['menu'] if p['pz'] > 0]
    out = []
    for p1, r1 in zip(menu, righe):
        for p2, r2 in zip(menu, righe):
            if p1 is p2 or p1.get('cat') is None or p1.get('cat') != p2.get('cat'):
                continue
            if (r1['prezzo'] <= r2['prezzo'] and r1['costo'] >= r2['costo'] * (1 + scarto)
                    and r1['costo'] - r2['costo'] >= minimo):
                out.append((r1['nome'], r2['nome'], r1['costo'] - r2['costo'], r1['prezzo'], r2['prezzo']))
    return out


# --- versione 5: lavoro a mano per porzione (facoltativo: solo i locali con 'costo_ora' lo usano e lo stampano) ---
# 'min' nel menu = minuti di lavoro a mano per porzione (stima: per esempio tirare la sfoglia e chiudere la pasta ripiena);
# 'costo_ora' nel locale = costo di un'ora di quel lavoro per l'azienda. Il costo della mano NON entra nel food cost
# ne' nel margine sulle materie: si stampa a parte, per vedere quanto resta di un piatto dopo aver pagato chi lo fa a mano.
def az_minuti(loc, nome, minuti):
    piatto(loc, nome)['min'] = minuti


def costo_mano(loc, p):
    return p.get('min', 0) / 60.0 * loc.get('costo_ora', 0.0)


def mano_totale(loc):
    return sum(costo_mano(loc, p) * p['pz'] for p in loc['menu'] if p['pz'] > 0)


def margine_con_mano(loc):
    return valuta(loc)[1]['margine'] - mano_totale(loc)


def mano_md(loc):
    righe, _t = valuta(loc)
    menu = [p for p in loc['menu'] if p['pz'] > 0]
    out = ['| Piatto | Minuti a mano/porz. | Costo della mano/porz. | Margine materie/porz. | Margine dopo la mano/porz. | '
           'Materie + mano sul netto | Ore di lavoro/mese | Margine dopo la mano/mese |',
           '|---|---|---|---|---|---|---|---|']
    for p, r in zip(menu, righe):
        if not p.get('min'):
            continue
        cm = costo_mano(loc, p)
        out.append(f"| {r['nome']} | {e(p['min'], 1)} | {e(cm)} | {e(r['margine'])} | {e(r['margine'] - cm)} | "
                   f"{(r['costo'] + cm) / r['netto'] * 100:.0f}% | {e(p['min'] * p['pz'] / 60, 0)} | {e((r['margine'] - cm) * p['pz'], 0)} |")
    return '\n'.join(out)


def stampa_mano(loc):
    print(f"\nLavoro a mano (stima, {e(loc['costo_ora'])} euro l'ora; non entra nel food cost):")
    print(mano_md(loc))
    ore = sum(p.get('min', 0) * p['pz'] for p in loc['menu'] if p['pz'] > 0) / 60
    print(f"  Ore di lavoro a mano al mese: {e(ore, 1)} | costo {e(mano_totale(loc), 0)} euro | "
          f"margine sulle materie meno la mano: {e(margine_con_mano(loc), 0)}")
    base_m, base_mm = valuta(loc)[1]['margine'], margine_con_mano(loc)
    cur = copy.deepcopy(loc)
    prec = base_mm
    print('  Azioni contando anche la mano (valore da sola | in sequenza):')
    for titolo, fn in loc['azioni']:
        c1 = copy.deepcopy(loc)
        fn(c1)
        fn(cur)
        m = margine_con_mano(cur)
        print(f"    {titolo[:60]}...: {e(margine_con_mano(c1) - base_mm, 0)} | {e(m - prec, 0)}")
        prec = m
    for titolo, fn in loc.get('alternative', []):
        c1 = copy.deepcopy(loc)
        fn(c1)
        print(f"  Alternativa '{titolo[:60]}...': materie {e(valuta(c1)[1]['margine'] - base_m, 0)}, "
              f"contando la mano {e(margine_con_mano(c1) - base_mm, 0)}")


# --- stampa ---
def e(x, dec=2):
    s = f"{x:,.{dec}f}"
    return s.replace(',', 'X').replace('.', ',').replace('X', '.')


def tabella(loc):
    righe, tot = valuta(loc)
    out = ['| Piatto | Prezzo | Netto IVA | Costo porzione | Food cost | Margine/porz. | Porzioni/mese | Margine/mese | Aumento costo/porz. | Aumento/mese |',
           '|---|---|---|---|---|---|---|---|---|---|']
    for r in righe:
        out.append(f"| {r['nome']} | {e(r['prezzo'])} | {e(r['netto'])} | {e(r['costo'])} | {r['fc']*100:.0f}% | "
                   f"{e(r['margine'])} | {e(r['pz'], 0)} | {e(r['mmese'], 0)} | {e(r['aum'])} | {e(r['aummese'], 0)} |")
    return '\n'.join(out), righe, tot


def nome_breve(k):
    return LISTINO[k][0].split(' (')[0]


def voce_md(loc, k, q):
    """Una riga di ricetta leggibile: quantita' x prezzo / resa = costo."""
    if k.startswith('@'):
        n = k[1:]
        s = loc['sottoricette'][n]
        tipo = 'media della rotazione' if isinstance(s, dict) else 'ricetta a parte'
        molt = '' if q == 1 else f"{e(q).rstrip('0').rstrip(',')} x "
        return f"{molt}{n} ({tipo}) {e(costo_sotto(loc, n) * q)}"
    _d, _p, u, _r = LISTINO[k]
    c = costo_riga(loc, k, q)
    if k in ('varie', 'giardiniera', 'pane_coperto'):
        return f"{nome_breve(k)} {e(q)}"
    qq = e(q, 2).rstrip('0').rstrip(',')
    if u == 'pz':
        txt = f"{nome_breve(k)} {qq} x {e(prezzo_oggi(loc, k))}"
    else:
        txt = f"{nome_breve(k)} {qq} {'g' if u == 'kg' else 'ml'} a {e(prezzo_oggi(loc, k))} euro/{u}"
    r = resa(loc, k)
    if r != 1:
        txt += f" (resa {r*100:.0f}%)" if r < 1 else f" (resa {e(r,1)} kg per kg secco)"
    return f"{txt} = {e(c)}"


def ricette_md(loc):
    out = []
    for p in loc['menu']:
        if p['pz'] <= 0:
            continue
        c = costo_ricetta(loc, p['ricetta'])
        out.append(f"- **{p['nome']}** - {e(c)} euro: " + '; '.join(voce_md(loc, k, q) for k, q in p['ricetta']) + '.')
    for nome, s in loc.get('sottoricette', {}).items():
        if isinstance(s, dict):
            out.append(f"- *{nome}* = media di {', '.join(s['media'])}: {e(costo_sotto(loc, nome))} euro.")
        else:
            out.append(f"- *{nome}* - {e(costo_sotto(loc, nome))} euro: " + '; '.join(voce_md(loc, k, q) for k, q in s) + '.')
    return '\n'.join(out)


def stampa(cid):
    loc = LOCALI[cid]
    print('=' * 100)
    print(f"Commessa {cid} - {loc['nome']} - aumento {loc['aumento']*100:.0f}%")
    t, righe, tot = tabella(loc)
    print(t)
    print(f"\nRicavi netti {e(tot['ricavi'],0)} | costo materie {e(tot['costo'],0)} ({tot['costo']/tot['ricavi']*100:.1f}%) | "
          f"margine {e(tot['margine'],0)} | aumento/mese {e(tot['aumento'],0)} ({tot['aumento']/tot['ricavi']*100:.1f}% dei ricavi) "
          f"| aumento/anno {e(tot['aumento']*12,0)} | porzioni {tot['pezzi']}")
    if any('cat' in p for p in loc['menu']):
        print('\nPer gruppo di piatti:')
        print(categorie_md(loc))
        inc = incoerenze(loc)
        print('\nPrezzi incoerenti (stesso gruppo, materie +25% e +1 euro o piu\', prezzo uguale o minore):')
        for caro, eco, diff, pc, pe in inc:
            print(f"  {caro} ({e(pc)}) costa {e(diff)} euro di materie in piu' di {eco} ({e(pe)})")
        if not inc:
            print('  nessuno')
    print('\nRicette (costo per ingrediente):')
    for p in loc['menu']:
        parti = []
        for k, q in p['ricetta']:
            c = costo_sotto(loc, k[1:]) * q if k.startswith('@') else costo_riga(loc, k, q)
            parti.append(f"{k} {q:g} = {c:.2f}")
        print(f"  {p['nome']}: " + '; '.join(parti))
    for nome, s in loc.get('sottoricette', {}).items():
        if isinstance(s, dict):
            print(f"  [@{nome}] media di {s['media']} = {costo_sotto(loc, nome):.2f}")
        else:
            print(f"  [@{nome}] = {costo_sotto(loc, nome):.2f}: " + '; '.join(f"{k} {q:g} = {costo_riga(loc,k,q):.2f}" for k, q in s))
    print('\nPrezzi d\'acquisto di oggi usati (IVA esclusa):')
    usati = set()
    def raccogli(ric):
        for k, _q in ric:
            if k.startswith('@'):
                s = loc['sottoricette'][k[1:]]
                if isinstance(s, dict):
                    for v in s['media']:
                        raccogli(loc['sottoricette'][v])
                else:
                    raccogli(s)
            else:
                usati.add(k)
    for p in loc['menu']:
        raccogli(p['ricetta'])
    for k in sorted(usati):
        print(f"  {k}: {e(prezzo_oggi(loc,k))} euro/{LISTINO[k][2]}, resa {resa(loc,k):g}"
              f" -> costo utile {e(prezzo_oggi(loc,k)/resa(loc,k))}; consumo/mese {consumo_mensile(loc,k)[0]:.1f}, euro {consumo_mensile(loc,k)[1]:.0f}")
    singole, cumulate, totale, finale = valuta_azioni(loc)
    print('\nAzioni (valore da sola | valore in sequenza):')
    for (t1, v1), (_t2, v2) in zip(singole, cumulate):
        print(f"  {t1}: {e(v1,0)} | {e(v2,0)}")
    print(f"  TOTALE in sequenza: {e(totale,0)} euro/mese, copre il {totale/tot['aumento']*100:.0f}% dell'aumento")
    _r2, t2 = valuta(finale)
    print(f"  Dopo le azioni: ricavi {e(t2['ricavi'],0)}, margine {e(t2['margine'],0)}, food cost {t2['costo']/t2['ricavi']*100:.1f}%")
    # versione 4: alternative valutate e scartate (valore da sola sul locale di oggi, non entrano nel totale)
    if loc.get('alternative'):
        print('\nAlternative valutate e scartate (valore da sola, non nel totale):')
        base = valuta(loc)[1]['margine']
        for titolo, fn in loc['alternative']:
            c1 = copy.deepcopy(loc)
            fn(c1)
            print(f"  {titolo}: {e(valuta(c1)[1]['margine'] - base, 0)}")
    if 'costo_ora' in loc:  # versione 5, solo per i locali che hanno il lavoro a mano
        stampa_mano(loc)
    for extra in loc.get('controlli', []):
        extra(loc)


# ---------------------------------------------------------------------------------------------
# Locali d'esempio (inventati). Per un nuovo cliente: copiare un locale, cambiare menu, porzioni e prezzi.
# ---------------------------------------------------------------------------------------------
LOCALI = {}

# Commessa 21 - Osteria Rivcinia (Lombardia), +20%. Osteria serale con tanto vino al calice e taglieri.
LOCALI[21] = dict(
    nome='Osteria Rivcinia (Lombardia)', aumento=0.20, sottoricette={},
    menu=[
        dict(nome='Tagliere di salumi', prezzo=14.00, pz=430, ricetta=[
            ('salame', 70), ('coppa', 50), ('bresaola', 45), ('lardo', 25), ('giardiniera', 0.45)]),
        dict(nome='Tagliere di formaggi con mostarda', prezzo=13.00, pz=290, ricetta=[
            ('taleggio', 60), ('gorgonzola', 55), ('grana', 45), ('alpe', 45), ('mostarda', 25), ('giardiniera', 0.35)]),
        dict(nome='Tagliere misto per due', prezzo=24.00, pz=190, ricetta=[
            ('salame', 90), ('coppa', 60), ('bresaola', 55), ('lardo', 30),
            ('taleggio', 50), ('gorgonzola', 45), ('grana', 40), ('alpe', 40), ('mostarda', 30), ('giardiniera', 0.80)]),
        dict(nome='Nervetti in insalata con cipolla', prezzo=9.00, pz=90, ricetta=[
            ('nervetti', 150), ('cipolle', 60), ('olio', 12), ('aceto', 8), ('varie', 0.10)]),
        dict(nome='Polenta e gorgonzola', prezzo=10.00, pz=170, ricetta=[
            ('mais', 80), ('gorgonzola', 100), ('burro', 10), ('varie', 0.10)]),
        dict(nome='Pizzoccheri', prezzo=13.00, pz=250, ricetta=[
            ('saraceno', 90), ('farina', 25), ('patate', 90), ('verza', 90), ('latteria', 70), ('grana', 15),
            ('burro', 30), ('varie', 0.15)]),
        dict(nome='Risotto alla milanese', prezzo=13.00, pz=220, ricetta=[
            ('carnaroli', 90), ('zafferano', 0.08), ('burro', 25), ('grana', 18), ('cipolle', 20), ('varie', 0.35)]),
        dict(nome='Casoncelli burro e salvia', prezzo=13.00, pz=200, ricetta=[
            ('farina', 70), ('uova', 0.5), ('salame', 25), ('macinato', 30), ('pane_raffermo', 15), ('grana', 25),
            ('amaretti', 3), ('burro', 25), ('pancetta', 15), ('varie', 0.10)]),
        dict(nome='Busecca (trippa in umido)', prezzo=12.00, pz=80, ricetta=[
            ('trippa', 260), ('borlotti', 25), ('pancetta', 20), ('verdure', 80), ('pomodoro', 60), ('grana', 10),
            ('varie', 0.20)]),
        dict(nome='Cotoletta alla milanese con patate', prezzo=22.00, pz=240, ricetta=[
            ('fesa_vitello', 230), ('uova', 0.5), ('pangrattato', 40), ('burro', 60), ('patate', 220), ('olio', 10),
            ('varie', 0.10)]),
        dict(nome='Brasato con polenta', prezzo=19.00, pz=190, ricetta=[
            ('manzo_brasato', 200), ('verdure', 80), ('vino_sfuso', 150), ('mais', 70), ('burro', 10), ('varie', 0.25)]),
        dict(nome='Ossobuco con polenta', prezzo=20.00, pz=130, ricetta=[
            ('ossobuco', 420), ('verdure', 80), ('farina', 10), ('burro', 20), ('vino_sfuso', 80), ('pomodoro', 40),
            ('mais', 70), ('varie', 0.25)]),
        dict(nome='Torta sbrisolona', prezzo=6.00, pz=230, ricetta=[
            ('farina', 25), ('mais', 20), ('mandorle', 20), ('burro', 22), ('zucchero', 20), ('uova', 0.15)]),
        dict(nome='Vino al calice (0,15 l)', prezzo=5.50, pz=980, ricetta=[('vino_calice', 150)]),
        dict(nome='Vino in bottiglia (media della carta)', prezzo=24.00, pz=240, ricetta=[('vino_bottiglia', 1)]),
        dict(nome='Acqua 0,75 l', prezzo=3.00, pz=700, ricetta=[('acqua75', 1)]),
        dict(nome='Coperto', prezzo=2.50, pz=1450, ricetta=[('pane_coperto', 0.35)]),
    ],
)
LOCALI[21]['azioni'] = [
    ('1. Taglieri pesati: salumi da 190 a 160 g, formaggi da 205 a 175 g, misto da 410 a 350 g',
     lambda l: (az_ricetta(l, 'Tagliere di salumi', [('salame', 60), ('coppa', 40), ('bresaola', 40), ('lardo', 20), ('giardiniera', 0.45)]),
                az_ricetta(l, 'Tagliere di formaggi con mostarda', [('taleggio', 50), ('gorgonzola', 45), ('grana', 40), ('alpe', 40), ('mostarda', 25), ('giardiniera', 0.35)]),
                az_ricetta(l, 'Tagliere misto per due', [('salame', 75), ('coppa', 50), ('bresaola', 45), ('lardo', 25),
                                                          ('taleggio', 45), ('gorgonzola', 40), ('grana', 35), ('alpe', 35), ('mostarda', 30), ('giardiniera', 0.80)]))),
    ('2. Vino al calice: tappi sottovuoto e massimo 4 etichette aperte (spreco dal 15% al 5%) e calice da 5,50 a 6,00 euro (calo 4%)',
     lambda l: (az_resa(l, 'vino_calice', 0.95), az_prezzo(l, 'Vino al calice (0,15 l)', 6.00, 0.04))),
    ('3. Carta dei vini: nessuna bottiglia sotto 2,5 volte il costo, prezzo medio da 24 a 26 euro (calo 4%)',
     lambda l: az_prezzo(l, 'Vino in bottiglia (media della carta)', 26.00, 0.04)),
    ('4. Ossobuco da 20 a 22 euro e brasato da 19 a 20 euro (calo 6% e 4%)',
     lambda l: (az_prezzo(l, 'Ossobuco con polenta', 22.00, 0.06), az_prezzo(l, 'Brasato con polenta', 20.00, 0.04))),
    ('5. Taglieri di salumi a prezzo pieno: misto per due da 24 a 26 euro, salumi da 14 a 15 euro (calo 5%)',
     lambda l: (az_prezzo(l, 'Tagliere misto per due', 26.00, 0.05), az_prezzo(l, 'Tagliere di salumi', 15.00, 0.05))),
]

# Commessa 22 - Trattoria Casmerasco (Lombardia), +18%. Trattoria di famiglia: a pranzo menu del giorno a prezzo fisso.
LOCALI[22] = dict(
    nome='Trattoria Casmerasco (Lombardia)', aumento=0.18,
    sottoricette={
        # primi in rotazione nel menu del giorno
        'pasta al ragu\'': [('pasta_secca', 100), ('macinato', 60), ('pomodoro', 80), ('verdure', 25), ('grana', 8), ('olio', 8), ('varie', 0.10)],
        'risotto giallo': [('carnaroli', 85), ('zafferano', 0.05), ('burro', 18), ('grana', 12), ('cipolle', 15), ('varie', 0.25)],
        'minestrone col riso': [('verdure', 220), ('borlotti', 20), ('patate', 60), ('vialone', 30), ('grana', 8), ('olio', 8), ('varie', 0.15)],
        'pizzoccheri': [('saraceno', 80), ('farina', 20), ('patate', 80), ('verza', 80), ('latteria', 60), ('grana', 12), ('burro', 25), ('varie', 0.10)],
        'pasta e fagioli': [('pasta_secca', 50), ('borlotti', 50), ('pancetta', 15), ('verdure', 60), ('pomodoro', 30), ('olio', 8), ('varie', 0.10)],
        # secondi in rotazione
        'cotoletta di vitello': [('fesa_vitello', 140), ('uova', 0.5), ('pangrattato', 30), ('burro', 35), ('olio', 5)],
        'arrosto di vitello': [('fesa_vitello', 150), ('verdure', 40), ('burro', 15), ('vino_sfuso', 50), ('varie', 0.15)],
        'bollito con mostarda': [('manzo_bollito', 180), ('mostarda', 25), ('verdure', 60), ('varie', 0.10)],
        'lonza al latte': [('lonza_maiale', 170), ('latte', 150), ('burro', 15), ('varie', 0.10)],
        'pollo arrosto': [('pollo', 300), ('olio', 10), ('varie', 0.10)],
        'polpette in umido': [('macinato', 140), ('uova', 0.3), ('pane_raffermo', 25), ('grana', 10), ('pomodoro', 90), ('olio', 10), ('varie', 0.10)],
        # medie della settimana
        'primo del giorno': {'media': ['pasta al ragu\'', 'risotto giallo', 'minestrone col riso', 'pizzoccheri', 'pasta e fagioli']},
        'secondo del giorno': {'media': ['cotoletta di vitello', 'arrosto di vitello', 'bollito con mostarda', 'lonza al latte', 'cotoletta di vitello']},
        'contorno del giorno': [('patate', 180), ('insalata', 40), ('olio', 10), ('varie', 0.05)],
        'caffe\'': [('caffe', 7), ('zucchero', 5)],
    },
    menu=[
        dict(nome='Menu del giorno completo (primo, secondo, contorno, acqua 0,5, caffe\')', prezzo=13.00, pz=1150, ricetta=[
            ('@primo del giorno', 1), ('@secondo del giorno', 1), ('@contorno del giorno', 0.6), ('acqua50', 1),
            ('@caffe\'', 1), ('pane_coperto', 0.25)]),
        dict(nome='Menu ridotto (un piatto, contorno, acqua 0,5, caffe\')', prezzo=9.50, pz=330, ricetta=[
            ('@primo del giorno', 0.5), ('@secondo del giorno', 0.5), ('@contorno del giorno', 1), ('acqua50', 1),
            ('@caffe\'', 1), ('pane_coperto', 0.25)]),
        dict(nome='Antipasto della casa (salumi e nervetti)', prezzo=10.00, pz=140, ricetta=[
            ('salame', 50), ('coppa', 40), ('nervetti', 70), ('cipolle', 30), ('giardiniera', 0.35)]),
        dict(nome='Risotto alla milanese', prezzo=12.00, pz=150, ricetta=[
            ('carnaroli', 90), ('zafferano', 0.08), ('burro', 25), ('grana', 18), ('cipolle', 20), ('varie', 0.35)]),
        dict(nome='Pizzoccheri', prezzo=12.00, pz=170, ricetta=[
            ('saraceno', 90), ('farina', 25), ('patate', 90), ('verza', 90), ('latteria', 70), ('grana', 15), ('burro', 30), ('varie', 0.15)]),
        dict(nome='Casoncelli burro e salvia', prezzo=12.00, pz=120, ricetta=[
            ('farina', 70), ('uova', 0.5), ('salame', 25), ('macinato', 30), ('pane_raffermo', 15), ('grana', 25),
            ('amaretti', 3), ('burro', 25), ('pancetta', 15), ('varie', 0.10)]),
        dict(nome='Cassoeula con polenta', prezzo=16.00, pz=110, ricetta=[
            ('costine', 200), ('verzini', 100), ('cotenne', 60), ('verza', 350), ('verdure', 50), ('pomodoro', 30),
            ('mais', 70), ('varie', 0.20)]),
        dict(nome='Cotoletta alla milanese con patate', prezzo=17.00, pz=210, ricetta=[
            ('fesa_vitello', 230), ('uova', 0.5), ('pangrattato', 40), ('burro', 60), ('patate', 220), ('olio', 10), ('varie', 0.10)]),
        dict(nome='Bollito misto con mostarda', prezzo=16.00, pz=90, ricetta=[
            ('manzo_bollito', 300), ('mostarda', 35), ('verdure', 80), ('patate', 120), ('varie', 0.15)]),
        dict(nome='Trippa in umido', prezzo=11.00, pz=70, ricetta=[
            ('trippa', 260), ('borlotti', 25), ('pancetta', 20), ('verdure', 80), ('pomodoro', 60), ('grana', 10), ('varie', 0.20)]),
        dict(nome='Torta di mele della casa', prezzo=5.00, pz=260, ricetta=[
            ('farina', 30), ('uova', 0.4), ('burro', 15), ('zucchero', 25), ('verdure', 0), ('latte', 20), ('varie', 0.25)]),
        dict(nome='Vino della casa 0,25 l', prezzo=4.00, pz=620, ricetta=[('vino_sfuso', 250)]),
        dict(nome='Acqua 0,75 l (alla carta)', prezzo=2.00, pz=430, ricetta=[('acqua75', 1)]),
        dict(nome='Caffe\' (alla carta)', prezzo=1.30, pz=520, ricetta=[('@caffe\'', 1)]),
        dict(nome='Coperto (alla carta)', prezzo=2.00, pz=760, ricetta=[('pane_coperto', 0.30)]),
    ],
)
# Torta di mele: le mele stanno nel forfait 'varie'; la riga 'verdure' a 0 g e' solo un segnaposto, togliamola.
piatto(LOCALI[22], 'Torta di mele della casa')['ricetta'] = [
    ('farina', 30), ('uova', 0.4), ('burro', 15), ('zucchero', 25), ('latte', 20), ('varie', 0.30)]
LOCALI[22]['azioni'] = [
    ('1. Rotazione dei secondi del menu ricalcolata: vitello 2 giorni su 5 invece di 3, bollito sostituito da polpette e pollo',
     lambda l: az_ricetta(l, '@secondo del giorno', {'media': ['cotoletta di vitello', 'polpette in umido', 'lonza al latte', 'pollo arrosto', 'arrosto di vitello']})),
    ('2. Menu del giorno completo da 13,00 a 13,50 euro (calo ipotizzato 3%)',
     lambda l: az_prezzo(l, 'Menu del giorno completo (primo, secondo, contorno, acqua 0,5, caffe\')', 13.50, 0.03)),
    ('3. Cotoletta alla carta da 17,00 a 18,50 euro (calo 4%) e bollito alla carta da 300 a 250 g di carne',
     lambda l: (az_prezzo(l, 'Cotoletta alla milanese con patate', 18.50, 0.04),
                az_grammi(l, 'Bollito misto con mostarda', 'manzo_bollito', 250))),
    ('4. Vino della casa 0,25 l da 4,00 a 4,50 euro (calo 3%)',
     lambda l: az_prezzo(l, 'Vino della casa 0,25 l', 4.50, 0.03)),
    ('5. Menu ridotto da 9,50 a 10,00 euro (calo 3%)',
     lambda l: az_prezzo(l, 'Menu ridotto (un piatto, contorno, acqua 0,5, caffe\')', 10.00, 0.03)),
]

# Commessa 27 - Osteria Prarighera (Lombardia), +14%. Osteria di fascia piu' alta, piatti di carne e di lago.
LOCALI[27] = dict(
    nome='Osteria Prarighera (Lombardia)', aumento=0.14, sottoricette={},
    menu=[
        dict(nome='Carpaccio di manzo, grana e rucola', prezzo=16.00, pz=150, ricetta=[
            ('controfiletto', 110), ('grana', 20), ('insalata', 25), ('olio', 15), ('varie', 0.15)]),
        dict(nome='Missoltini con polenta abbrustolita', prezzo=14.00, pz=70, ricetta=[
            ('missoltini', 80), ('mais', 50), ('olio', 15), ('aceto', 5), ('varie', 0.10)]),
        dict(nome='Selezione di formaggi lombardi e mostarde', prezzo=15.00, pz=110, ricetta=[
            ('taleggio', 40), ('gorgonzola', 40), ('alpe', 50), ('grana', 30), ('mostarda', 30), ('giardiniera', 0.40)]),
        dict(nome='Risotto alla milanese col midollo', prezzo=18.00, pz=180, ricetta=[
            ('carnaroli', 90), ('zafferano', 0.10), ('burro', 30), ('grana', 22), ('cipolle', 20), ('ossobuco', 30), ('varie', 0.45)]),
        dict(nome='Risotto con filetti di pesce persico', prezzo=24.00, pz=120, ricetta=[
            ('carnaroli', 90), ('persico', 130), ('burro', 40), ('grana', 10), ('cipolle', 15), ('varie', 0.45)]),
        dict(nome='Tortelli di zucca, burro e salvia', prezzo=17.00, pz=140, ricetta=[
            ('farina', 70), ('uova', 0.7), ('zucca', 120), ('amaretti', 15), ('mostarda', 15), ('grana', 30), ('burro', 30), ('varie', 0.10)]),
        dict(nome='Casoncelli bergamaschi', prezzo=17.00, pz=120, ricetta=[
            ('farina', 70), ('uova', 0.7), ('salame', 25), ('macinato', 35), ('pane_raffermo', 15), ('grana', 30),
            ('amaretti', 3), ('burro', 30), ('pancetta', 20), ('varie', 0.10)]),
        dict(nome='Costoletta alla milanese con l\'osso', prezzo=34.00, pz=210, ricetta=[
            ('carre_vitello', 400), ('uova', 0.7), ('pangrattato', 45), ('burro', 90), ('patate', 150), ('varie', 0.20)]),
        dict(nome='Ossobuco con risotto giallo', prezzo=32.00, pz=150, ricetta=[
            ('ossobuco', 450), ('verdure', 80), ('farina', 10), ('burro', 35), ('vino_sfuso', 100), ('carnaroli', 80),
            ('zafferano', 0.08), ('grana', 15), ('varie', 0.40)]),
        dict(nome='Filetti di pesce persico dorati, burro e salvia', prezzo=26.00, pz=130, ricetta=[
            ('persico', 200), ('uova', 0.5), ('pangrattato', 40), ('burro', 60), ('patate', 150), ('varie', 0.15)]),
        dict(nome='Brasato al vino rosso con polenta', prezzo=26.00, pz=140, ricetta=[
            ('manzo_brasato', 230), ('vino_sfuso', 200), ('verdure', 80), ('mais', 70), ('burro', 15), ('varie', 0.30)]),
        dict(nome='Sbrisolona con zabaione', prezzo=9.00, pz=160, ricetta=[
            ('farina', 25), ('mais', 20), ('mandorle', 25), ('burro', 25), ('zucchero', 35), ('uova', 1.2), ('vino_sfuso', 30)]),
        dict(nome='Vino in bottiglia (media della carta, costo 16 euro)', prezzo=42.00, pz=230, ricetta=[('vino_bottiglia', 1)]),
        dict(nome='Vino al calice (0,15 l, bottiglia da 11 euro)', prezzo=8.00, pz=260, ricetta=[('vino_calice', 150)]),
        dict(nome='Acqua 0,75 l', prezzo=3.50, pz=520, ricetta=[('acqua75', 1)]),
        dict(nome='Coperto (pane fatto in casa, grissini, burro)', prezzo=3.50, pz=900, ricetta=[('pane_coperto', 0.55)]),
    ],
    # vini di fascia piu' alta: prezzi propri prima dell'aumento (16 euro a bottiglia, calice da bottiglia da 11 euro)
    prezzi_propri={'vino_bottiglia': 16.00 / 1.14, 'vino_calice': 11.00 / 0.75 / 1.14},
)
LOCALI[27]['azioni'] = [
    ('1. Rifilature del carre\' recuperate in un antipasto nuovo: mondeghili (polpette milanesi) a 12 euro, 100 porzioni, '
     'di cui 30 tolte a carpaccio e formaggi',
     lambda l: (az_nuovo(l, 'Mondeghili (polpette milanesi)', 12.00, 100, [
         ('rifilature', 80), ('uova', 0.5), ('pane_raffermo', 30), ('grana', 15), ('burro', 25), ('latte', 30),
         ('insalata', 20), ('varie', 0.25)]),
                az_volumi(l, 'Carpaccio di manzo, grana e rucola', 130),
                az_volumi(l, 'Selezione di formaggi lombardi e mostarde', 100))),
    ('2. Pesce persico: risotto da 24 a 27 e filetti da 26 a 29 euro (calo 8%)',
     lambda l: (az_prezzo(l, 'Risotto con filetti di pesce persico', 27.00, 0.08),
                az_prezzo(l, 'Filetti di pesce persico dorati, burro e salvia', 29.00, 0.08))),
    ('3. Costoletta con l\'osso da 34 a 36 euro (calo 3%): e\' il piatto firma, chi la sceglie non guarda 2 euro',
     lambda l: az_prezzo(l, 'Costoletta alla milanese con l\'osso', 36.00, 0.03)),
    ('4. Calice consigliato scritto accanto a ogni secondo: +100 calici al mese, 10 bottiglie in meno (ipotesi)',
     lambda l: (az_volumi(l, 'Vino al calice (0,15 l, bottiglia da 11 euro)', 360),
                az_volumi(l, 'Vino in bottiglia (media della carta, costo 16 euro)', 220))),
    ('5. Brasato a bassa temperatura (piu\' ore a 140 gradi invece che a fuoco vivo): resa in cottura dal 62% al 68%',
     lambda l: az_resa(l, 'manzo_brasato', 0.68)),
]

# Commessa 28 - Trattoria Casripiano (Veneto), +19%. Trattoria veneta di laguna: baccala', sarde, seppie, fritto.
LOCALI[28] = dict(
    nome='Trattoria Casripiano (Veneto)', aumento=0.19, sottoricette={},
    menu=[
        dict(nome='Sarde in saor', prezzo=10.00, pz=260, ricetta=[
            ('sarde', 150), ('farina', 15), ('olio_frittura', 25), ('cipolle', 150), ('aceto', 40), ('olio', 15), ('varie', 0.30)]),
        dict(nome='Baccala\' mantecato con polenta', prezzo=12.00, pz=280, ricetta=[
            ('stoccafisso', 100), ('olio', 45), ('mais', 50), ('varie', 0.10)]),
        dict(nome='Bigoli in salsa', prezzo=12.00, pz=190, ricetta=[
            ('bigoli', 110), ('acciughe', 25), ('cipolle', 120), ('olio', 25), ('varie', 0.05)]),
        dict(nome='Spaghetti alle vongole', prezzo=16.00, pz=240, ricetta=[
            ('spaghetti', 100), ('vongole', 300), ('olio', 20), ('vino_sfuso', 30), ('varie', 0.15)]),
        dict(nome='Risi e bisi', prezzo=12.00, pz=110, ricetta=[
            ('vialone', 85), ('piselli', 120), ('pancetta', 20), ('burro', 20), ('grana', 15), ('cipolle', 20), ('varie', 0.30)]),
        dict(nome='Pasta e fasioi', prezzo=10.00, pz=150, ricetta=[
            ('borlotti', 70), ('pasta_secca', 40), ('cotenne', 25), ('verdure', 60), ('olio', 10), ('varie', 0.10)]),
        dict(nome='Seppie al nero con polenta', prezzo=17.00, pz=200, ricetta=[
            ('seppie', 200), ('nero_seppia', 4), ('cipolle', 40), ('olio', 20), ('vino_sfuso', 40), ('pomodoro', 30),
            ('mais', 70), ('varie', 0.10)]),
        dict(nome='Baccala\' alla vicentina con polenta', prezzo=19.00, pz=210, ricetta=[
            ('stoccafisso', 150), ('latte', 150), ('cipolle', 80), ('acciughe', 8), ('grana', 15), ('olio', 60), ('farina', 10),
            ('mais', 70), ('varie', 0.10)]),
        dict(nome='Fegato alla veneziana con polenta', prezzo=16.00, pz=130, ricetta=[
            ('fegato', 200), ('cipolle', 150), ('burro', 15), ('olio', 15), ('mais', 70), ('varie', 0.10)]),
        dict(nome='Fritto misto di laguna', prezzo=20.00, pz=320, ricetta=[
            ('calamari', 150), ('gamberi', 120), ('latterini', 80), ('farina', 40), ('olio_frittura', 60), ('varie', 0.15)]),
        dict(nome='Tiramisu\'', prezzo=6.00, pz=300, ricetta=[
            ('mascarpone', 80), ('uova', 1), ('zucchero', 25), ('savoiardi', 40), ('caffe', 6), ('varie', 0.08)]),
        dict(nome='Ombra di vino al banco (0,1 l)', prezzo=1.80, pz=900, ricetta=[('vino_sfuso', 100)]),
        dict(nome='Spritz', prezzo=4.50, pz=650, ricetta=[('prosecco', 90), ('bitter', 60), ('varie', 0.10)]),
        dict(nome='Vino della casa 0,5 l', prezzo=7.00, pz=520, ricetta=[('vino_sfuso', 500)]),
        dict(nome='Acqua 0,75 l', prezzo=2.50, pz=650, ricetta=[('acqua75', 1)]),
        dict(nome='Coperto', prezzo=2.00, pz=1650, ricetta=[('pane_coperto', 0.30)]),
    ],
)
LOCALI[28]['azioni'] = [
    ('1. Fritto misto rivisto: mazzancolle da 120 a 60 g, calamari da 150 a 170 g, latterini da 80 a 100 g, piu\' 60 g di verdure '
     'in pastella; prezzo da 20 a 21 euro (calo 3%)',
     lambda l: (az_ricetta(l, 'Fritto misto di laguna', [
         ('calamari', 170), ('gamberi', 60), ('latterini', 100), ('verdure', 60), ('farina', 45), ('olio_frittura', 65), ('varie', 0.15)]),
                az_prezzo(l, 'Fritto misto di laguna', 21.00, 0.03))),
    ('2. Baccala\' mantecato anche come cicchetto al banco: crostino di polenta da 2,50 euro, 500 al mese (ipotesi)',
     lambda l: az_nuovo(l, 'Cicchetto di baccala\' mantecato', 2.50, 500, [('stoccafisso', 25), ('olio', 10), ('mais', 12), ('varie', 0.02)])),
    ('3. Vongole da 16 a 17 euro, seppie al nero da 17 a 18 euro (calo 4%)',
     lambda l: (az_prezzo(l, 'Spaghetti alle vongole', 17.00, 0.04), az_prezzo(l, 'Seppie al nero con polenta', 18.00, 0.04))),
    ('4. Spritz da 4,50 a 5,00 euro (calo 5%)',
     lambda l: az_prezzo(l, 'Spritz', 5.00, 0.05)),
    ('5. Stoccafisso: ammollo controllato e pesato (3 giorni, acqua cambiata 2 volte al giorno), resa da 2,1 a 2,3',
     lambda l: az_resa(l, 'stoccafisso', 2.30)),
]


# Commessa 32 - Trattoria Torcighera (Veneto), +15%. Trattoria di entroterra con griglia a legna: carne alla griglia,
# polenta, funghi; la domenica solo menu a prezzo fisso con il bis di grigliata portato al tavolo.
LOCALI[32] = dict(
    nome='Trattoria Torcighera (Veneto)', aumento=0.15,
    # la luganega alla griglia perde grasso e acqua: resa 85% invece del 100% di listino (venduta cruda a peso)
    rese={'luganega': 0.85},
    # vini del territorio: costo medio 7,50 euro a bottiglia oggi
    prezzi_propri={'vino_bottiglia': 7.50 / 1.15},
    sottoricette={
        'grigliata mista': [('luganega', 100), ('costine', 150), ('capocollo', 130), ('pancetta', 40), ('pollo', 150)],
        'antipasto della domenica': [('sopressa', 40), ('formaggio_piastra', 50), ('mais', 40), ('varie', 0.05)],
        'tagliatelle ai porcini': [('pasta_uovo', 110), ('porcini', 100), ('burro', 15), ('olio', 10), ('grana', 10), ('varie', 0.15)],
        'gnocchi al ragu\'': [('patate', 220), ('farina', 60), ('uova', 0.25), ('macinato', 70), ('pomodoro', 70), ('verdure', 25),
                              ('grana', 10), ('olio', 8), ('varie', 0.10)],
        'contorno della domenica': [('patate', 150), ('insalata', 40), ('olio', 10), ('varie', 0.05)],
        'crostata': [('farina', 45), ('burro', 22), ('zucchero', 20), ('uova', 0.4), ('varie', 0.35)],
        'caffe\'': [('caffe', 7), ('zucchero', 5)],
    },
    menu=[
        dict(nome='Menu della domenica (antipasto, due primi, grigliata con bis, contorno, dolce, acqua, caffe\')', cat='menu della domenica',
             prezzo=32.00, pz=520, ricetta=[
                 ('@antipasto della domenica', 1), ('@tagliatelle ai porcini', 0.5), ('@gnocchi al ragu\'', 0.5),
                 ('@grigliata mista', 1.45), ('mais', 100), ('@contorno della domenica', 1), ('@crostata', 1),
                 ('acqua75', 0.5), ('@caffe\'', 1), ('pane_coperto', 0.30)]),
        dict(nome='Sopressa e polenta abbrustolita', cat='antipasti e primi', prezzo=9.00, pz=210, ricetta=[
            ('sopressa', 80), ('mais', 50), ('varie', 0.10)]),
        dict(nome='Formaggio alla piastra con polenta e funghi', cat='antipasti e primi', prezzo=10.00, pz=130, ricetta=[
            ('formaggio_piastra', 130), ('mais', 50), ('funghi_misti', 60), ('olio', 8), ('varie', 0.10)]),
        dict(nome='Tagliatelle ai porcini', cat='antipasti e primi', prezzo=14.00, pz=260, ricetta=[
            ('pasta_uovo', 110), ('porcini', 100), ('burro', 15), ('olio', 10), ('grana', 10), ('varie', 0.15)]),
        dict(nome='Gnocchi al ragu\' di carne', cat='antipasti e primi', prezzo=11.00, pz=190, ricetta=[
            ('patate', 220), ('farina', 60), ('uova', 0.25), ('macinato', 70), ('pomodoro', 70), ('verdure', 25),
            ('grana', 10), ('olio', 8), ('varie', 0.10)]),
        dict(nome='Risotto al radicchio', cat='antipasti e primi', prezzo=13.00, pz=110, ricetta=[
            ('vialone', 85), ('radicchio', 80), ('burro', 20), ('grana', 15), ('cipolle', 20), ('vino_sfuso', 30), ('varie', 0.25)]),
        dict(nome='Grigliata mista con polenta', cat='secondi', prezzo=17.00, pz=380, ricetta=[
            ('@grigliata mista', 1), ('mais', 80), ('olio', 10), ('varie', 0.15)]),
        dict(nome='Tagliata di scottona, rucola e grana', cat='secondi', prezzo=19.00, pz=220, ricetta=[
            ('scottona', 250), ('insalata', 50), ('grana', 20), ('olio', 15), ('varie', 0.10)]),
        dict(nome='Salsiccia, polenta e funghi', cat='secondi', prezzo=13.00, pz=170, ricetta=[
            ('luganega', 200), ('mais', 80), ('funghi_misti', 80), ('olio', 10), ('varie', 0.10)]),
        dict(nome='Coniglio in umido con polenta', cat='secondi', prezzo=15.00, pz=70, ricetta=[
            ('coniglio', 350), ('verdure', 50), ('vino_sfuso', 60), ('olio', 15), ('mais', 80), ('varie', 0.20)]),
        dict(nome='Crostata della casa', cat='dolci, caffe\', acqua e coperto', prezzo=5.00, pz=260, ricetta=[
            ('farina', 45), ('burro', 22), ('zucchero', 20), ('uova', 0.4), ('varie', 0.35)]),
        dict(nome='Vino della casa 1 l', cat='vino', prezzo=9.00, pz=200, ricetta=[('vino_sfuso', 1000)]),
        dict(nome='Vino della casa 0,5 l', cat='vino', prezzo=5.00, pz=320, ricetta=[('vino_sfuso', 500)]),
        dict(nome='Vino in bottiglia (vini del territorio)', cat='vino', prezzo=20.00, pz=100, ricetta=[('vino_bottiglia', 1)]),
        dict(nome='Acqua 0,75 l', cat='dolci, caffe\', acqua e coperto', prezzo=2.50, pz=600, ricetta=[('acqua75', 1)]),
        dict(nome='Caffe\'', cat='dolci, caffe\', acqua e coperto', prezzo=1.30, pz=500, ricetta=[('@caffe\'', 1)]),
        dict(nome='Coperto', cat='dolci, caffe\', acqua e coperto', prezzo=2.00, pz=1050, ricetta=[('pane_coperto', 0.30)]),
    ],
)
MENU_DOM = 'Menu della domenica (antipasto, due primi, grigliata con bis, contorno, dolce, acqua, caffe\')'
TAGL_PORCINI_MEDIA = [('pasta_uovo', 110), ('porcini', 17), ('porcini_surg', 83), ('burro', 15), ('olio', 10), ('grana', 10), ('varie', 0.15)]
LOCALI[32]['azioni'] = [
    ('1. Porcini: freschi solo in settembre e ottobre, gli altri dieci mesi porcini surgelati con l\'asterisco in menu; '
     'in media d\'anno 17 g freschi e 83 g surgelati per porzione (carta e menu della domenica)',
     lambda l: (az_ricetta(l, 'Tagliatelle ai porcini', list(TAGL_PORCINI_MEDIA)),
                az_ricetta(l, '@tagliatelle ai porcini', list(TAGL_PORCINI_MEDIA)))),
    ('2. Menu della domenica: il bis di grigliata non si porta piu\' a tutti i tavoli ma si offre a voce; in automatico arriva '
     'il bis di polenta. Carne di bis da 0,45 a 0,15 porzioni a coperto, polenta da 100 a 140 g (calo 2%)',
     lambda l: (az_grammi(l, MENU_DOM, '@grigliata mista', 1.15), az_grammi(l, MENU_DOM, 'mais', 140),
                az_prezzo(l, MENU_DOM, 32.00, 0.02))),
    ('3. Tagliata di scottona da 250 a 220 g nel piatto (da circa 320 a 280 g di controfiletto crudo), prezzo fermo a 19 euro',
     lambda l: az_grammi(l, 'Tagliata di scottona, rucola e grana', 'scottona', 220)),
    ('4. Vino della casa: litro da 9,00 a 10,00 euro e mezzo litro da 5,00 a 5,50 euro (calo 3%)',
     lambda l: (az_prezzo(l, 'Vino della casa 1 l', 10.00, 0.03), az_prezzo(l, 'Vino della casa 0,5 l', 5.50, 0.03))),
]
LOCALI[32]['alternative'] = [
    ('Togliere il coniglio: 40% dei clienti alla grigliata, 25% alla salsiccia, 15% alla tagliata, 20% persi',
     lambda l: az_sposta(l, 'Coniglio in umido con polenta', {'Grigliata mista con polenta': 0.40,
                                                               'Salsiccia, polenta e funghi': 0.25,
                                                               'Tagliata di scottona, rucola e grana': 0.15})),
    ('Menu della domenica da 32 a 34 euro senza toccare il bis (calo 5%)',
     lambda l: az_prezzo(l, MENU_DOM, 34.00, 0.05)),
]

# Commessa 33 - Osteria Cassopiano (Lombardia), +12%. Osteria piccola, solo la sera (30 posti, circa 700 coperti al mese):
# lavagna con un antipasto, un primo e un secondo che cambiano ogni settimana, pochi piatti fissi, molto vino al calice.
# Le righe "della settimana" sono le ultime 4 settimane: ogni piatto ha le porzioni vendute nella sua settimana.
LOCALI[33] = dict(
    nome='Osteria Cassopiano (Lombardia)', aumento=0.12,
    # un filetto tenuto in frigo tutta la settimana per 10-12 porzioni: rifilature e avanzi portano la resa dall'85% al 75%
    rese={'filetto_manzo': 0.75},
    # prezzi delle bottiglie di oggi: calice da bottiglie da 6, 9 e 14 euro; carta 10 euro di costo medio
    prezzi_propri={'calice_base': 6.00 / 0.75 / 1.12, 'calice_medio': 9.00 / 0.75 / 1.12, 'calice_alto': 14.00 / 0.75 / 1.12,
                   'vino_bottiglia': 10.00 / 1.12},
    sottoricette={
        'polenta, gorgonzola e noci': [('mais', 50), ('gorgonzola', 70), ('noci', 10), ('varie', 0.10)],
        'insalata di nervetti': [('nervetti', 130), ('cipolle', 50), ('olio', 10), ('aceto', 5), ('varie', 0.10)],
        'flan di zucca e grana': [('zucca', 150), ('uova', 1), ('grana', 20), ('latte', 50), ('burro', 10), ('varie', 0.10)],
        'bresaola, rucola e grana': [('bresaola', 70), ('insalata', 30), ('grana', 20), ('olio', 10), ('varie', 0.10)],
        'antipasto della settimana': {'media': ['polenta, gorgonzola e noci', 'insalata di nervetti', 'flan di zucca e grana',
                                                'bresaola, rucola e grana']},
        'tiramisu\'': [('mascarpone', 80), ('uova', 1), ('zucchero', 25), ('savoiardi', 40), ('caffe', 6), ('varie', 0.08)],
        'sbrisolona': [('farina', 25), ('mais', 20), ('mandorle', 20), ('burro', 22), ('zucchero', 20), ('uova', 0.15)],
        'panna cotta': [('latte', 120), ('zucchero', 20), ('varie', 0.45)],
        'dolce della settimana': {'media': ['tiramisu\'', 'sbrisolona', 'panna cotta']},
        'caffe\'': [('caffe', 7), ('zucchero', 5)],
    },
    menu=[
        dict(nome='Vitello tonnato (fisso)', cat='antipasti', prezzo=12.00, pz=190, ricetta=[
            ('girello', 110), ('tonno', 25), ('maionese', 40), ('varie', 0.20)]),
        dict(nome='Antipasto della settimana (media di 4 settimane)', cat='antipasti', prezzo=10.00, pz=200, ricetta=[
            ('@antipasto della settimana', 1)]),
        dict(nome='Risotto alla milanese (fisso)', cat='primi', prezzo=14.00, pz=160, ricetta=[
            ('carnaroli', 90), ('zafferano', 0.08), ('burro', 25), ('grana', 18), ('cipolle', 20), ('varie', 0.35)]),
        dict(nome='Primo sett. 1: tortelli di zucca', cat='primi', prezzo=13.00, pz=85, ricetta=[
            ('farina', 70), ('uova', 0.7), ('zucca', 120), ('amaretti', 15), ('mostarda', 15), ('grana', 30), ('burro', 30), ('varie', 0.10)]),
        dict(nome='Primo sett. 2: risotto agli asparagi', cat='primi', prezzo=13.00, pz=85, ricetta=[
            ('carnaroli', 90), ('asparagi', 150), ('burro', 25), ('grana', 20), ('cipolle', 20), ('varie', 0.30)]),
        dict(nome='Primo sett. 3: pizzoccheri', cat='primi', prezzo=13.00, pz=85, ricetta=[
            ('saraceno', 90), ('farina', 25), ('patate', 90), ('verza', 90), ('latteria', 70), ('grana', 15), ('burro', 30), ('varie', 0.15)]),
        dict(nome='Primo sett. 4: risotto con filetti di persico', cat='primi', prezzo=13.00, pz=85, ricetta=[
            ('carnaroli', 90), ('persico', 120), ('burro', 35), ('grana', 10), ('cipolle', 15), ('varie', 0.40)]),
        dict(nome='Filetto di manzo al pepe verde (fisso)', cat='secondi', prezzo=26.00, pz=45, ricetta=[
            ('filetto_manzo', 200), ('patate', 150), ('burro', 15), ('varie', 0.40)]),
        dict(nome='Secondo sett. 1: guancia brasata con polenta', cat='secondi', prezzo=19.00, pz=95, ricetta=[
            ('guancia', 220), ('verdure', 80), ('vino_sfuso', 150), ('mais', 70), ('burro', 10), ('varie', 0.25)]),
        dict(nome='Secondo sett. 2: filetto di maiale alle mele', cat='secondi', prezzo=19.00, pz=95, ricetta=[
            ('filetto_maiale', 200), ('burro', 15), ('patate', 150), ('varie', 0.40)]),
        dict(nome='Secondo sett. 3: petto d\'anatra al radicchio', cat='secondi', prezzo=19.00, pz=95, ricetta=[
            ('anatra', 200), ('radicchio', 80), ('burro', 10), ('vino_sfuso', 50), ('varie', 0.20)]),
        dict(nome='Secondo sett. 4: costolette d\'agnello con patate', cat='secondi', prezzo=19.00, pz=95, ricetta=[
            ('agnello', 250), ('patate', 180), ('olio', 15), ('varie', 0.15)]),
        dict(nome='Dolce della settimana (media)', cat='dolci, caffe\', acqua e coperto', prezzo=6.00, pz=330, ricetta=[
            ('@dolce della settimana', 1)]),
        dict(nome='Calice, etichette base (bottiglia 6 euro)', cat='vino', prezzo=6.00, pz=420, ricetta=[('calice_base', 150)]),
        dict(nome='Calice, etichette medie (bottiglia 9 euro)', cat='vino', prezzo=6.00, pz=330, ricetta=[('calice_medio', 150)]),
        dict(nome='Calice, etichette importanti (bottiglia 14 euro)', cat='vino', prezzo=6.00, pz=190, ricetta=[('calice_alto', 150)]),
        dict(nome='Vino in bottiglia (costo medio 10 euro)', cat='vino', prezzo=26.00, pz=60, ricetta=[('vino_bottiglia', 1)]),
        dict(nome='Acqua 0,75 l', cat='dolci, caffe\', acqua e coperto', prezzo=3.00, pz=380, ricetta=[('acqua75', 1)]),
        dict(nome='Caffe\'', cat='dolci, caffe\', acqua e coperto', prezzo=1.50, pz=350, ricetta=[('@caffe\'', 1)]),
        dict(nome='Coperto (pane fatto in casa)', cat='dolci, caffe\', acqua e coperto', prezzo=2.50, pz=700, ricetta=[('pane_coperto', 0.40)]),
    ],
)
LOCALI[33]['azioni'] = [
    ('1. Secondi della lavagna a due prezzi: 19 euro, 22 euro nelle settimane di anatra e agnello (calo 6%)',
     lambda l: (az_prezzo(l, 'Secondo sett. 3: petto d\'anatra al radicchio', 22.00, 0.06),
                az_prezzo(l, 'Secondo sett. 4: costolette d\'agnello con patate', 22.00, 0.06))),
    ('2. Calice a tre prezzi secondo la bottiglia: base fermo a 6,00, medie da 6,00 a 6,50 (calo 5%), '
     'importanti da 6,00 a 8,00 euro (calo 15%)',
     lambda l: (az_prezzo(l, 'Calice, etichette medie (bottiglia 9 euro)', 6.50, 0.05),
                az_prezzo(l, 'Calice, etichette importanti (bottiglia 14 euro)', 8.00, 0.15))),
    ('3. Etichette aperte al calice da 12 a 8 (le altre solo in bottiglia): spreco dal 15% all\'8%',
     lambda l: (az_resa(l, 'calice_base', 0.92), az_resa(l, 'calice_medio', 0.92), az_resa(l, 'calice_alto', 0.92))),
    ('4. Risotto col persico a 15 euro nella sua settimana (calo 6%)',
     lambda l: az_prezzo(l, 'Primo sett. 4: risotto con filetti di persico', 15.00, 0.06)),
]
LOCALI[33]['alternative'] = [
    ('Filetto di manzo solo venerdi\' e sabato: resa dal 75% all\'85%, 5 porzioni in meno al mese',
     lambda l: (az_resa(l, 'filetto_manzo', 0.85), az_volumi(l, 'Filetto di manzo al pepe verde (fisso)', 40))),
    ('Togliere il filetto: 15% dei clienti a ciascuno dei 4 secondi della lavagna, 40% persi',
     lambda l: az_sposta(l, 'Filetto di manzo al pepe verde (fisso)', {
         'Secondo sett. 1: guancia brasata con polenta': 0.15, 'Secondo sett. 2: filetto di maiale alle mele': 0.15,
         'Secondo sett. 3: petto d\'anatra al radicchio': 0.15, 'Secondo sett. 4: costolette d\'agnello con patate': 0.15})),
    ('Tutti i secondi della lavagna da 19 a 20 euro (calo 4%)',
     lambda l: [az_prezzo(l, n, 20.00, 0.04) for n in ['Secondo sett. 1: guancia brasata con polenta',
                'Secondo sett. 2: filetto di maiale alle mele', 'Secondo sett. 3: petto d\'anatra al radicchio',
                'Secondo sett. 4: costolette d\'agnello con patate']]),
]


# Commessa 48 - Trattoria Pranalisca (Emilia-Romagna), +19%. Trattoria di pianura aperta a pranzo e a cena (circa 1.500 coperti
# al mese): sfoglia tirata a mano ogni mattina (tortellini, tortelloni, tagliatelle, lasagne verdi), bollito servito dal carrello,
# salumi con gnocco fritto e tigelle, lambrusco della casa in bottiglia, parmigiano in ciotola su ogni tavolo.
# 'min' = minuti di lavoro della sfoglina per porzione (stima: chiudere 1 kg di tortellini a mano richiede circa un'ora).
LOCALI[48] = dict(
    nome='Trattoria Pranalisca (Emilia-Romagna)', aumento=0.19, costo_ora=20.00,
    sottoricette={
        'brodo di cappone': [('cappone', 90), ('ossa_manzo', 60), ('verdure', 50), ('varie', 0.10)],
        'ripieno dei tortellini': [('lonza_maiale', 9), ('crudo', 6), ('mortadella', 6), ('parmigiano', 9), ('uova', 0.05)],
        'ragu\'': [('macinato', 70), ('pancetta', 15), ('pomodoro', 40), ('verdure', 30), ('vino_sfuso', 15), ('latte', 10),
                   ('olio', 5), ('varie', 0.10)],
        'gnocco fritto': [('farina', 70), ('strutto', 25), ('latte', 20), ('varie', 0.05)],
        'tigelle': [('farina', 50), ('strutto', 5), ('latte', 20), ('varie', 0.03)],
        'salsa verde e mostarda': [('olio', 20), ('acciughe', 4), ('pane_raffermo', 10), ('mostarda', 30), ('varie', 0.20)],
        'caffe\'': [('caffe', 7), ('zucchero', 5)],
    },
    menu=[
        dict(nome='Salumi misti con gnocco fritto e tigelle (a persona)', cat='antipasti', prezzo=14.00, pz=420, ricetta=[
            ('crudo', 35), ('mortadella', 35), ('salame', 30), ('coppa', 30), ('squacquerone', 30),
            ('@gnocco fritto', 1), ('@tigelle', 1), ('giardiniera', 0.20)]),
        dict(nome='Erbazzone (torta salata di erbette)', cat='antipasti', prezzo=7.00, pz=120, ricetta=[
            ('farina', 40), ('strutto', 8), ('erbette', 150), ('parmigiano', 25), ('uova', 0.3), ('pancetta', 10),
            ('cipolle', 20), ('varie', 0.05)]),
        dict(nome='Tortellini in brodo di cappone', cat='primi', prezzo=14.00, pz=420, min=6.0, ricetta=[
            ('farina', 40), ('uova', 0.4), ('@ripieno dei tortellini', 1), ('@brodo di cappone', 1), ('parmigiano', 8)]),
        dict(nome='Tortelloni di ricotta ed erbette, burro e salvia', cat='primi', prezzo=12.00, pz=260, min=3.0, ricetta=[
            ('farina', 55), ('uova', 0.65), ('ricotta', 60), ('erbette', 60), ('parmigiano', 25), ('burro', 25), ('varie', 0.10)]),
        dict(nome='Tagliatelle al ragu\'', cat='primi', prezzo=12.00, pz=400, min=1.2, ricetta=[
            ('farina', 80), ('uova', 0.8), ('@ragu\'', 1), ('parmigiano', 10)]),
        dict(nome='Lasagne verdi alla bolognese', cat='primi', prezzo=12.00, pz=240, min=2.0, ricetta=[
            ('farina', 60), ('uova', 0.5), ('erbette', 15), ('@ragu\'', 1), ('latte', 120), ('burro', 12), ('parmigiano', 25),
            ('varie', 0.05)]),
        dict(nome='Bollito misto dal carrello, salsa verde e mostarda', cat='secondi', prezzo=19.00, pz=280, ricetta=[
            ('manzo_bollito', 200), ('lingua', 80), ('cotechino', 100), ('@salsa verde e mostarda', 1), ('patate', 150),
            ('burro', 10)]),
        dict(nome='Cotoletta alla bolognese (crudo e parmigiano) con patate', cat='secondi', prezzo=18.00, pz=200, ricetta=[
            ('fesa_vitello', 160), ('crudo', 25), ('parmigiano', 20), ('uova', 0.5), ('pangrattato', 30), ('burro', 40),
            ('@brodo di cappone', 0.15), ('patate', 200), ('olio', 10), ('varie', 0.05)]),
        dict(nome='Cotechino con pure\'', cat='secondi', prezzo=13.00, pz=120, ricetta=[
            ('cotechino', 200), ('patate', 200), ('latte', 50), ('burro', 15), ('parmigiano', 10), ('varie', 0.05)]),
        dict(nome='Zuppa inglese', cat='dolci, caffe\', acqua e coperto', prezzo=6.00, pz=300, ricetta=[
            ('savoiardi', 40), ('alchermes', 15), ('latte', 120), ('uova', 1), ('zucchero', 30), ('varie', 0.15)]),
        dict(nome='Torta di riso', cat='dolci, caffe\', acqua e coperto', prezzo=5.00, pz=180, ricetta=[
            ('vialone', 30), ('latte', 120), ('uova', 0.6), ('zucchero', 30), ('mandorle', 8), ('varie', 0.10)]),
        dict(nome='Lambrusco della casa (bottiglia 0,75 l)', cat='vino', prezzo=12.00, pz=520, ricetta=[('lambrusco', 1)]),
        dict(nome='Vino in bottiglia (media della carta)', cat='vino', prezzo=22.00, pz=90, ricetta=[('vino_bottiglia', 1)]),
        dict(nome='Acqua 0,75 l', cat='dolci, caffe\', acqua e coperto', prezzo=2.50, pz=900, ricetta=[('acqua75', 1)]),
        dict(nome='Caffe\'', cat='dolci, caffe\', acqua e coperto', prezzo=1.30, pz=800, ricetta=[('@caffe\'', 1)]),
        dict(nome='Coperto (pane e ciotola di parmigiano in tavola)', cat='dolci, caffe\', acqua e coperto', prezzo=2.50, pz=1500,
             ricetta=[('pane_coperto', 0.30), ('parmigiano', 12)]),
    ],
)
TORT_48 = 'Tortellini in brodo di cappone'
BOLL_48 = 'Bollito misto dal carrello, salsa verde e mostarda'
PRIMI_48 = [TORT_48, 'Tortelloni di ricotta ed erbette, burro e salvia', 'Tagliatelle al ragu\'', 'Lasagne verdi alla bolognese']
LOCALI[48]['azioni'] = [
    ('1. Tortellini in brodo da 14 a 16 euro, con "chiusi a mano ogni mattina" scritto in menu (calo 5%)',
     lambda l: az_prezzo(l, TORT_48, 16.00, 0.05)),
    ('2. Bollito dal carrello a peso: carni cotte nel piatto da 380 a 300 g (manzo 200->160, lingua 80->60, cotechino 100->80), '
     'prezzo fermo a 19 euro',
     lambda l: (az_grammi(l, BOLL_48, 'manzo_bollito', 160), az_grammi(l, BOLL_48, 'lingua', 60),
                az_grammi(l, BOLL_48, 'cotechino', 80))),
    ('3. Lambrusco della casa da 12 a 13 euro la bottiglia (calo 3%)',
     lambda l: az_prezzo(l, 'Lambrusco della casa (bottiglia 0,75 l)', 13.00, 0.03)),
    ('4. Parmigiano: via la ciotola dai tavoli (12 g a coperto), il cameriere lo grattugia sul primo a richiesta (5 g in piu\' '
     'a primo in cucina)',
     lambda l: (az_grammi(l, 'Coperto (pane e ciotola di parmigiano in tavola)', 'parmigiano', 0),
                [az_grammi(l, n, 'parmigiano', dict(piatto(l, n)['ricetta'])['parmigiano'] + 5) for n in PRIMI_48])),
    ('5. Cotoletta alla bolognese da 18 a 19 euro (calo 3%)',
     lambda l: az_prezzo(l, 'Cotoletta alla bolognese (crudo e parmigiano) con patate', 19.00, 0.03)),
    ('6. Carta dei vini: nessuna bottiglia sotto 2,5 volte il costo, prezzo medio da 22 a 24 euro (calo 4%)',
     lambda l: az_prezzo(l, 'Vino in bottiglia (media della carta)', 24.00, 0.04)),
]
LOCALI[48]['alternative'] = [
    ('Tortellini comprati da un laboratorio (chiusi a macchina, 13 euro/kg prima dell\'aumento), prezzo fermo a 14 euro, '
     'nessun minuto di sfoglina',
     lambda l: (az_ricetta(l, TORT_48, [('tortellini_lab', 100), ('@brodo di cappone', 1), ('parmigiano', 8)]),
                az_minuti(l, TORT_48, 0))),
    ('Tortellini in brodo a 15 euro invece di 16 (calo 3%)',
     lambda l: az_prezzo(l, TORT_48, 15.00, 0.03)),
    ('Bollito da 19 a 21 euro lasciando il carrello com\'e\' (calo 6%)',
     lambda l: az_prezzo(l, BOLL_48, 21.00, 0.06)),
]


# Commessa 49 - Pizzeria Beldalume (Lombardia), +13%. Pizzeria contemporanea solo da sala (asporto 10%): impasto a 72 ore di
# lievitazione con farina tipo 1 macinata a pietra, cornicione alto, panetti da 260 g; impasto ai cereali a +1,50 euro;
# pizze con ingredienti messi dopo la cottura (burrata, crudo 24 mesi, mortadella e pistacchio); birre artigianali alla spina.
# Circa 1.850 pizze e 1.950 coperti al mese. Una pizza e' una ricetta: panetto (sotto-ricetta) + farcitura + quota di cartone.
# La resa della farina tipo 1 (88%) conta i panetti fatti 3 giorni prima e buttati perche' non venduti (12 su 100).
LOCALI[49] = dict(
    nome='Pizzeria Beldalume (Lombardia)', aumento=0.13,
    rese={'farina_t1': 0.88},
    sottoricette={
        # panetto da circa 260 g: 150 g di farina, acqua al 70%, sale, poco lievito, olio
        'panetto': [('farina_t1', 150), ('olio', 3), ('varie', 0.03)],
        # base rossa: pomodoro, olio a crudo, basilico; 10% delle pizze va via in cartone
        'base rossa': [('pelati', 80), ('olio', 6), ('varie', 0.04), ('cartone', 0.10)],
        'base bianca': [('olio', 8), ('varie', 0.04), ('cartone', 0.10)],
        'tiramisu\'': [('mascarpone', 80), ('uova', 1), ('zucchero', 25), ('savoiardi', 40), ('caffe', 6), ('varie', 0.08)],
        'caffe\'': [('caffe', 7), ('zucchero', 5)],
    },
    menu=[
        dict(nome='Marinara', cat='pizze', prezzo=7.00, pz=90, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('pelati', 20), ('varie', 0.05)]),
        dict(nome='Margherita', cat='pizze', prezzo=9.00, pz=520, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('fiordilatte', 110)]),
        dict(nome='Margherita con bufala', cat='pizze', prezzo=11.00, pz=230, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('bufala', 120)]),
        dict(nome='Diavola', cat='pizze', prezzo=10.50, pz=180, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('fiordilatte', 100), ('salame_piccante', 50)]),
        dict(nome='Salsiccia e friarielli', cat='pizze', prezzo=12.00, pz=150, ricetta=[
            ('@panetto', 1), ('@base bianca', 1), ('provola', 100), ('luganega', 80), ('friarielli', 70)]),
        dict(nome='Provola e patate al rosmarino', cat='pizze', prezzo=11.00, pz=90, ricetta=[
            ('@panetto', 1), ('@base bianca', 1), ('provola', 110), ('patate', 100), ('varie', 0.03)]),
        dict(nome='Nduja, stracciatella e cipolla', cat='pizze', prezzo=13.00, pz=110, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('fiordilatte', 70), ('nduja', 35), ('stracciatella', 70), ('cipolle', 40)]),
        dict(nome='Crudo 24 mesi e burrata (dopo cottura)', cat='pizze', prezzo=15.00, pz=170, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('pomodorini', 60), ('crudo_24', 60), ('burrata', 125)]),
        dict(nome='Mortadella, pistacchio e burrata (dopo cottura)', cat='pizze', prezzo=14.00, pz=210, ricetta=[
            ('@panetto', 1), ('@base bianca', 1), ('fiordilatte', 80), ('mortadella', 70), ('pistacchio_crema', 20),
            ('pistacchio_granella', 10), ('burrata', 125)]),
        dict(nome='Verdure di stagione', cat='pizze', prezzo=11.00, pz=100, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('fiordilatte', 90), ('verdure', 150), ('olio', 5)]),
        dict(nome='Supplemento impasto ai cereali (+1,50)', cat='supplementi', prezzo=1.50, pz=300, ricetta=[
            ('farina_cereali', 150), ('farina_t1', -150)]),
        dict(nome='Montanarine fritte (3 pezzi, pomodoro e parmigiano)', cat='fritti e dolci', prezzo=7.00, pz=160, ricetta=[
            ('farina_t1', 120), ('pelati', 60), ('parmigiano', 15), ('olio_frittura', 40), ('varie', 0.05)]),
        dict(nome='Tiramisu\'', cat='fritti e dolci', prezzo=6.00, pz=180, ricetta=[('@tiramisu\'', 1)]),
        dict(nome='Birra artigianale alla spina 0,4 l', cat='bevande', prezzo=6.50, pz=950, ricetta=[('birra_fusto', 400)]),
        dict(nome='Birra artigianale in bottiglia 0,75 l', cat='bevande', prezzo=16.00, pz=80, ricetta=[('birra_bottiglia', 1)]),
        dict(nome='Bibita in lattina', cat='bevande', prezzo=3.50, pz=300, ricetta=[('bibita', 1)]),
        dict(nome='Acqua 0,75 l', cat='bevande', prezzo=3.00, pz=620, ricetta=[('acqua75', 1)]),
        dict(nome='Caffe\'', cat='bevande', prezzo=1.50, pz=500, ricetta=[('@caffe\'', 1)]),
        dict(nome='Coperto', cat='coperto', prezzo=2.00, pz=1950, ricetta=[('pane_coperto', 0.10)]),
    ],
)
MORT_49 = 'Mortadella, pistacchio e burrata (dopo cottura)'
CRUDO_49 = 'Crudo 24 mesi e burrata (dopo cottura)'
SPINA_49 = 'Birra artigianale alla spina 0,4 l'
LOCALI[49]['azioni'] = [
    ('1. Birra alla spina 0,4 l da 6,50 a 7,00 euro (calo 4%)',
     lambda l: az_prezzo(l, SPINA_49, 7.00, 0.04)),
    ('2. Impasto ai cereali proposto a voce a ogni tavolo ("la vuole con l\'impasto ai cereali?"): da 300 a 450 pizze al mese',
     lambda l: az_volumi(l, 'Supplemento impasto ai cereali (+1,50)', 450)),
    ('3. Mortadella, pistacchio e burrata da 14 a 15 euro, come la crudo e burrata (calo 3%)',
     lambda l: az_prezzo(l, MORT_49, 15.00, 0.03)),
    ('4. Burrata da 125 a 100 g (formato da 100 g, sempre intera al centro della pizza) sulle due pizze dopo cottura',
     lambda l: (az_grammi(l, MORT_49, 'burrata', 100), az_grammi(l, CRUDO_49, 'burrata', 100))),
    ('5. Birre in bottiglia da 0,75 l da 16 a 18 euro (calo 4%)',
     lambda l: az_prezzo(l, 'Birra artigianale in bottiglia 0,75 l', 18.00, 0.04)),
    ('6. Spina: linea pulita ogni 15 giorni, primo bicchiere di ogni fusto non buttato, fusto cambiato a fine vero: '
     'resa del fusto dal 90% al 95%',
     lambda l: az_resa(l, 'birra_fusto', 0.95)),
]
LOCALI[49]['alternative'] = [
    ('Panetti fatti giorno per giorno con il foglio delle previsioni: panetti buttati dal 12% al 5%',
     lambda l: az_resa(l, 'farina_t1', 0.95)),
    ('Margherita da 9,00 a 9,50 euro (calo 3%)',
     lambda l: az_prezzo(l, 'Margherita', 9.50, 0.03)),
    ('Burrata intera sostituita da 80 g di stracciatella sulle due pizze dopo cottura',
     lambda l: [az_ricetta(l, n, [(k, q) if k != 'burrata' else ('stracciatella', 80) for k, q in piatto(l, n)['ricetta']])
                for n in (MORT_49, CRUDO_49)]),
]


# Commessa 71 - Pizzeria Sersonia (Toscana), +12%. Pizzeria con cucina, aperta la sera tutti i giorni e a pranzo nel fine
# settimana (circa 2.400 coperti al mese): forno a legna con circa 1.780 pizze al mese (un quarto da asporto) e una cucina
# toscana con primi fatti in casa (pici, pappardelle), ribollita, crostini e taglieri e la griglia: bistecca venduta a peso
# (5 euro l'etto, in media 1,1 kg per due persone), tagliata, grigliata mista. Pane toscano nel cestino a ogni coperto.
# Bistecca: i grammi sono il peso venduto (crudo, pesato al tavolo); la resa 85% e' la parte della lombata comprata che
# diventa bistecca vendibile (il resto: grasso, punte e osso di testa).
LOCALI[71] = dict(
    nome='Pizzeria Sersonia (Toscana)', aumento=0.12,
    # olio extravergine del territorio: 9 euro/l prima dell'aumento; vini della carta 9 euro di costo medio oggi
    prezzi_propri={'olio': 9.00, 'vino_bottiglia': 9.00 / 1.12},
    sottoricette={
        # panetto da circa 260 g con farina 00: 160 g di farina, acqua, sale, lievito, olio
        'panetto': [('farina', 160), ('olio', 3), ('varie', 0.03)],
        # un quarto delle pizze va via in cartone
        'base rossa': [('pelati', 80), ('olio', 5), ('varie', 0.04), ('cartone', 0.25)],
        'base bianca': [('olio', 7), ('varie', 0.04), ('cartone', 0.25)],
        'ragu\'': [('macinato', 70), ('pomodoro', 60), ('verdure', 30), ('vino_sfuso', 15), ('olio', 8), ('varie', 0.10)],
        'tiramisu\'': [('mascarpone', 80), ('uova', 1), ('zucchero', 25), ('savoiardi', 40), ('caffe', 6), ('varie', 0.08)],
        'caffe\'': [('caffe', 7), ('zucchero', 5)],
    },
    menu=[
        dict(nome='Marinara', cat='pizze', prezzo=6.00, pz=110, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('pelati', 20), ('varie', 0.05)]),
        dict(nome='Margherita', cat='pizze', prezzo=7.50, pz=600, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('fiordilatte', 110)]),
        dict(nome='Diavola', cat='pizze', prezzo=9.00, pz=220, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('fiordilatte', 100), ('salame_piccante', 50)]),
        dict(nome='Prosciutto e funghi', cat='pizze', prezzo=9.50, pz=210, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('fiordilatte', 100), ('cotto', 60), ('funghi_misti', 60)]),
        dict(nome='Salsiccia e funghi', cat='pizze', prezzo=9.50, pz=200, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('fiordilatte', 100), ('salsiccia', 70), ('funghi_misti', 60)]),
        dict(nome='Quattro formaggi', cat='pizze', prezzo=9.50, pz=120, ricetta=[
            ('@panetto', 1), ('@base bianca', 1), ('fiordilatte', 90), ('gorgonzola', 40), ('pecorino', 25), ('latteria', 40)]),
        dict(nome='Bufala', cat='pizze', prezzo=10.00, pz=150, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('bufala', 120)]),
        dict(nome='Toscana (finocchiona, pecorino, cipolla)', cat='pizze', prezzo=10.50, pz=170, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('fiordilatte', 90), ('finocchiona', 50), ('pecorino', 25), ('cipolle', 40)]),
        dict(nome='Crostini toscani di fegatini', cat='antipasti e primi', prezzo=8.00, pz=150, ricetta=[
            ('pane_toscano', 80), ('fegatini', 70), ('cipolle', 20), ('burro', 8), ('vino_sfuso', 15), ('acciughe', 3), ('olio', 5),
            ('varie', 0.10)]),
        dict(nome='Tagliere toscano (finocchiona, salame, crudo, pecorino)', cat='antipasti e primi', prezzo=14.00, pz=160, ricetta=[
            ('finocchiona', 50), ('salame', 40), ('crudo', 40), ('pecorino', 60), ('pane_toscano', 60), ('giardiniera', 0.30)]),
        dict(nome='Pici al ragu\'', cat='antipasti e primi', prezzo=11.00, pz=180, ricetta=[
            ('farina', 100), ('olio', 3), ('@ragu\'', 1), ('pecorino', 10)]),
        dict(nome='Pappardelle al cinghiale', cat='antipasti e primi', prezzo=13.00, pz=170, ricetta=[
            ('pasta_uovo', 110), ('cinghiale', 100), ('verdure', 40), ('pomodoro', 40), ('vino_sfuso', 40), ('olio', 10),
            ('varie', 0.15)]),
        dict(nome='Ribollita', cat='antipasti e primi', prezzo=9.00, pz=110, ricetta=[
            ('cannellini', 60), ('cavolo_nero', 120), ('verza', 60), ('verdure', 100), ('patate', 50), ('pomodoro', 30),
            ('pane_raffermo', 60), ('olio', 15), ('varie', 0.10)]),
        dict(nome='Bistecca alla fiorentina (5 euro l\'etto, media 1,1 kg per due)', cat='griglia e secondi', prezzo=55.00, pz=160,
             ricetta=[('lombata', 1100), ('varie', 0.20)]),
        dict(nome='Tagliata di manzo, rucola e pecorino', cat='griglia e secondi', prezzo=18.00, pz=170, ricetta=[
            ('scottona', 220), ('insalata', 40), ('pecorino', 15), ('olio', 15), ('varie', 0.10)]),
        dict(nome='Grigliata mista (salsiccia, rosticciana, pollo)', cat='griglia e secondi', prezzo=16.00, pz=140, ricetta=[
            ('salsiccia', 120), ('costine', 180), ('pollo', 180), ('olio', 5), ('varie', 0.10)]),
        dict(nome='Peposo con patate', cat='griglia e secondi', prezzo=15.00, pz=90, ricetta=[
            ('manzo_brasato', 220), ('vino_sfuso', 150), ('patate', 150), ('olio', 10), ('varie', 0.30)]),
        dict(nome='Patate arrosto', cat='contorni e dolci', prezzo=4.50, pz=300, ricetta=[
            ('patate', 250), ('olio', 15), ('varie', 0.05)]),
        dict(nome='Fagioli all\'olio', cat='contorni e dolci', prezzo=4.50, pz=160, ricetta=[
            ('cannellini', 70), ('olio', 15), ('varie', 0.05)]),
        dict(nome='Cantucci e vino dolce', cat='contorni e dolci', prezzo=6.00, pz=170, ricetta=[
            ('cantucci', 60), ('vin_santo', 60)]),
        dict(nome='Tiramisu\'', cat='contorni e dolci', prezzo=5.50, pz=180, ricetta=[('@tiramisu\'', 1)]),
        dict(nome='Vino rosso della casa 1 l', cat='bevande', prezzo=10.00, pz=220, ricetta=[('vino_sfuso', 1000)]),
        dict(nome='Vino rosso della casa 0,5 l', cat='bevande', prezzo=6.00, pz=300, ricetta=[('vino_sfuso', 500)]),
        dict(nome='Vino in bottiglia (costo medio 9 euro)', cat='bevande', prezzo=24.00, pz=110, ricetta=[('vino_bottiglia', 1)]),
        dict(nome='Birra chiara alla spina 0,4 l', cat='bevande', prezzo=5.00, pz=1100, ricetta=[('birra_chiara', 400)]),
        dict(nome='Bibita in lattina', cat='bevande', prezzo=3.00, pz=350, ricetta=[('bibita', 1)]),
        dict(nome='Acqua 0,75 l', cat='bevande', prezzo=2.50, pz=1000, ricetta=[('acqua75', 1)]),
        dict(nome='Caffe\'', cat='bevande', prezzo=1.50, pz=800, ricetta=[('@caffe\'', 1)]),
        dict(nome='Coperto (cestino di pane toscano a tutti i tavoli)', cat='coperto', prezzo=2.00, pz=2400, ricetta=[
            ('pane_toscano', 70)]),
    ],
)
BIST_71 = 'Bistecca alla fiorentina (5 euro l\'etto, media 1,1 kg per due)'
COP_71 = 'Coperto (cestino di pane toscano a tutti i tavoli)'
PIZZE_71 = [p['nome'] for p in LOCALI[71]['menu'] if p['cat'] == 'pizze']
RAGU_71_RIFILATURE = [('macinato', 35), ('rifilature_manzo', 35), ('pomodoro', 60), ('verdure', 30), ('vino_sfuso', 15),
                      ('olio', 8), ('varie', 0.10)]
LOCALI[71]['azioni'] = [
    ('1. Bistecca da 5,00 a 5,50 euro l\'etto (calo 5%): in media da 55,00 a 60,50 euro a bistecca',
     lambda l: az_prezzo(l, BIST_71, 60.50, 0.05)),
    ('2. Contorno proposto a voce con ogni bistecca, tagliata e grigliata ("patate arrosto o fagioli all\'olio?"): '
     'patate da 300 a 380 e fagioli da 160 a 200 al mese',
     lambda l: (az_volumi(l, 'Patate arrosto', 380), az_volumi(l, 'Fagioli all\'olio', 200))),
    ('3. Cestino del pane portato ai tavoli della cucina; ai tavoli solo pizza a richiesta: pane da 70 a 40 g a coperto in media',
     lambda l: az_grammi(l, COP_71, 'pane_toscano', 40)),
    ('4. Vino rosso della casa: litro da 10,00 a 11,00 euro (calo 3%), mezzo litro fermo a 6,00',
     lambda l: az_prezzo(l, 'Vino rosso della casa 1 l', 11.00, 0.03)),
    ('5. Peposo da 15 a 17 euro (calo 5%): oggi costa 2,20 euro di materie piu\' della grigliata e si vende a 1 euro in meno',
     lambda l: az_prezzo(l, 'Peposo con patate', 17.00, 0.05)),
    ('6. Rifilature magre della lombata macinate nel ragu\' dei pici: meta\' della carne del ragu\' (35 g su 70)',
     lambda l: az_ricetta(l, '@ragu\'', list(RAGU_71_RIFILATURE))),
]
LOCALI[71]['alternative'] = [
    ('Togliere la bistecca: per ogni bistecca 0,8 tagliate, 0,4 grigliate e 0,2 peposi (70% delle persone), 30% persi',
     lambda l: az_sposta(l, BIST_71, {'Tagliata di manzo, rucola e pecorino': 0.8,
                                      'Grigliata mista (salsiccia, rosticciana, pollo)': 0.4, 'Peposo con patate': 0.2})),
    ('Lombata comprata gia\' rifilata dal macellaio: 21,50 euro/kg prima dell\'aumento invece di 19,00, resa dall\'85% al 95%',
     lambda l: (l.setdefault('prezzi_propri', {}).__setitem__('lombata', 21.50), az_resa(l, 'lombata', 0.95))),
    ('Tutte le pizze +0,50 euro, Margherita e Marinara comprese (calo 3%)',
     lambda l: [az_prezzo(l, n, piatto(l, n)['prezzo'] + 0.50, 0.03) for n in PIZZE_71]),
    ('Margherita da 7,50 a 8,00 euro (calo 3%)',
     lambda l: az_prezzo(l, 'Margherita', 8.00, 0.03)),
]


# Commessa 76 - Pizzeria Fonnaghera (Toscana), +20%. Pizzeria di quartiere per famiglie in periferia, aperta la sera (chiusa il
# lunedi'), piena il venerdi', il sabato e la domenica: circa 2.360 pizze al mese (2.100 da adulto, un terzo da asporto, piu' 260
# pizze baby del menu bambini), fritti da friggitrice (patatine, fritto misto di surgelati, coccoli fatti in casa con stracchino e
# crudo), bibite da 1,5 l per il tavolo. Prezzi popolari: Margherita a 6,50. Il menu bambini (pizza baby, bibita o succo, coppetta
# di gelato) e' a prezzo fisso. Coperto solo agli adulti in sala.
LOCALI[76] = dict(
    nome='Pizzeria Fonnaghera (Toscana)', aumento=0.20,
    sottoricette={
        # panetto da circa 250 g con farina 00: 150 g di farina, acqua, sale, lievito, olio
        'panetto': [('farina', 150), ('olio', 3), ('varie', 0.03)],
        # un terzo delle pizze da adulto va via in cartone (asporto e ritiro al banco)
        'base rossa': [('pelati', 80), ('olio', 5), ('varie', 0.04), ('cartone', 0.35)],
        'base bianca': [('olio', 7), ('varie', 0.04), ('cartone', 0.35)],
        # pizza baby: panetto da 160 g, solo in sala; meta' dei bambini la vuole con i wurstel
        'pizza baby': [('farina', 95), ('olio', 2), ('pelati', 50), ('fiordilatte', 80), ('wurstel', 20), ('varie', 0.04)],
        'tiramisu\'': [('mascarpone', 80), ('uova', 1), ('zucchero', 25), ('savoiardi', 40), ('caffe', 6), ('varie', 0.08)],
        'caffe\'': [('caffe', 7), ('zucchero', 5)],
    },
    menu=[
        dict(nome='Marinara', cat='pizze', prezzo=5.50, pz=120, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('pelati', 20), ('varie', 0.05)]),
        dict(nome='Margherita', cat='pizze', prezzo=6.50, pz=700, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('fiordilatte', 130)]),
        dict(nome='Napoli (acciughe e capperi)', cat='pizze', prezzo=7.50, pz=90, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('fiordilatte', 110), ('acciughe', 15), ('varie', 0.05)]),
        dict(nome='Diavola', cat='pizze', prezzo=7.50, pz=230, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('fiordilatte', 120), ('salame_piccante', 50)]),
        dict(nome='Prosciutto cotto', cat='pizze', prezzo=7.50, pz=220, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('fiordilatte', 120), ('cotto', 60)]),
        dict(nome='Wurstel e patatine', cat='pizze', prezzo=7.50, pz=210, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('fiordilatte', 120), ('wurstel', 60), ('patatine', 80), ('olio_frittura', 10)]),
        dict(nome='Tonno e cipolla', cat='pizze', prezzo=8.00, pz=110, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('fiordilatte', 110), ('tonno', 60), ('cipolle', 40)]),
        dict(nome='Capricciosa', cat='pizze', prezzo=8.50, pz=200, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('fiordilatte', 120), ('cotto', 40), ('funghi_misti', 40), ('carciofini', 30),
            ('olive_nere', 15)]),
        dict(nome='Quattro formaggi', cat='pizze', prezzo=8.50, pz=100, ricetta=[
            ('@panetto', 1), ('@base bianca', 1), ('fiordilatte', 100), ('gorgonzola', 40), ('pecorino', 25), ('latteria', 40)]),
        dict(nome='Bufala', cat='pizze', prezzo=9.00, pz=120, ricetta=[
            ('@panetto', 1), ('@base rossa', 1), ('bufala', 125)]),
        dict(nome='Menu bambini (pizza baby, bibita o succo, coppetta di gelato)', cat='menu bambini', prezzo=9.00, pz=260, ricetta=[
            ('@pizza baby', 1), ('bibita', 0.6), ('succo', 0.4), ('gelato', 90), ('varie', 0.06)]),
        dict(nome='Patatine fritte', cat='fritti', prezzo=4.00, pz=380, ricetta=[
            ('patatine', 180), ('olio_frittura', 30), ('varie', 0.03)]),
        dict(nome='Fritto misto (crocchette, olive ascolane, mozzarelline, patatine)', cat='fritti', prezzo=7.00, pz=230, ricetta=[
            ('crocchette', 80), ('olive_ascolane', 80), ('mozzarelline', 80), ('patatine', 80), ('olio_frittura', 45), ('varie', 0.05)]),
        dict(nome='Coccoli con stracchino e crudo (8 pezzi)', cat='fritti', prezzo=7.50, pz=170, ricetta=[
            ('farina', 90), ('stracchino', 60), ('crudo', 40), ('olio_frittura', 35), ('varie', 0.04)]),
        dict(nome='Tiramisu\'', cat='dolci', prezzo=4.50, pz=140, ricetta=[('@tiramisu\'', 1)]),
        dict(nome='Pizza dolce alla crema di nocciole (per due)', cat='dolci', prezzo=6.00, pz=120, ricetta=[
            ('@panetto', 1), ('crema_nocciole', 80), ('zucchero', 5)]),
        dict(nome='Birra chiara alla spina 0,4 l', cat='bevande', prezzo=4.50, pz=650, ricetta=[('birra_chiara', 400)]),
        dict(nome='Bibita in lattina', cat='bevande', prezzo=2.50, pz=600, ricetta=[('bibita', 1)]),
        dict(nome='Bibita da 1,5 l per il tavolo', cat='bevande', prezzo=5.00, pz=220, ricetta=[('bibita15', 1)]),
        dict(nome='Acqua 0,75 l', cat='bevande', prezzo=2.00, pz=600, ricetta=[('acqua75', 1)]),
        dict(nome='Caffe\'', cat='bevande', prezzo=1.20, pz=450, ricetta=[('@caffe\'', 1)]),
        dict(nome='Coperto (adulti in sala)', cat='coperto', prezzo=1.50, pz=1450, ricetta=[('pane_coperto', 0.05)]),
    ],
)
MARG_76 = 'Margherita'
BAMB_76 = 'Menu bambini (pizza baby, bibita o succo, coppetta di gelato)'
FRITTO_76 = 'Fritto misto (crocchette, olive ascolane, mozzarelline, patatine)'
COCCOLI_76 = 'Coccoli con stracchino e crudo (8 pezzi)'
PIZZE_76 = [p['nome'] for p in LOCALI[76]['menu'] if p['cat'] == 'pizze']
FARCITE_76 = [n for n in PIZZE_76 if n not in ('Marinara', MARG_76)]
LOCALI[76]['azioni'] = [
    ('1. Fiordilatte pesato con la bilancina sul banco: Margherita da 130 a 115 g, Diavola, Prosciutto cotto, Wurstel e '
     'Capricciosa da 120 a 110 g',
     lambda l: (az_grammi(l, MARG_76, 'fiordilatte', 115),
                [az_grammi(l, n, 'fiordilatte', 110) for n in ('Diavola', 'Prosciutto cotto', 'Wurstel e patatine', 'Capricciosa')])),
    ('2. Coccoli proposti a voce ai tavoli mentre aspettano la pizza ("intanto vi porto i coccoli?"): da 170 a 220 al mese',
     lambda l: az_volumi(l, COCCOLI_76, 220)),
    ('3. Patatine fritte dosate col misurino: da 180 a 150 g nel piatto',
     lambda l: az_grammi(l, 'Patatine fritte', 'patatine', 150)),
    ('4. Pizze farcite +0,50 euro (otto pizze, calo 3%); Margherita, Marinara e menu bambini fermi',
     lambda l: [az_prezzo(l, n, piatto(l, n)['prezzo'] + 0.50, 0.03) for n in FARCITE_76]),
    ('5. Bibita in lattina da 2,50 a 3,00 euro (calo 3%) e bottiglia da 1,5 l da 5,00 a 5,50 (calo 3%)',
     lambda l: (az_prezzo(l, 'Bibita in lattina', 3.00, 0.03), az_prezzo(l, 'Bibita da 1,5 l per il tavolo', 5.50, 0.03))),
    ('6. Birra alla spina 0,4 l da 4,50 a 5,00 euro (calo 3%)',
     lambda l: az_prezzo(l, 'Birra chiara alla spina 0,4 l', 5.00, 0.03)),
    ('7. Fritto misto da 7,00 a 7,50 euro (calo 4%): costa quasi 0,70 euro di materie piu\' dei coccoli e si vende a 0,50 in meno',
     lambda l: az_prezzo(l, FRITTO_76, 7.50, 0.04)),
]
LOCALI[76]['alternative'] = [
    ('Tutte le pizze +0,50 euro, Margherita e Marinara comprese (calo 3% sulle farcite, 4% su Margherita e Marinara)',
     lambda l: [az_prezzo(l, n, piatto(l, n)['prezzo'] + 0.50, 0.03 if n in FARCITE_76 else 0.04) for n in PIZZE_76]),
    ('Pizze farcite +1,00 euro (calo 8%)',
     lambda l: [az_prezzo(l, n, piatto(l, n)['prezzo'] + 1.00, 0.08) for n in FARCITE_76]),
    ('Solo la Margherita da 6,50 a 7,00 euro (calo 4%)',
     lambda l: az_prezzo(l, MARG_76, 7.00, 0.04)),
    ('Coperto da 1,50 a 2,00 euro (nessun calo contato: il modello non sa contare le famiglie che non tornano)',
     lambda l: az_prezzo(l, 'Coperto (adulti in sala)', 2.00, 0.0)),
    ('Menu bambini da 9,00 a 9,50 euro (calo 4%)',
     lambda l: az_prezzo(l, BAMB_76, 9.50, 0.04)),
    ('Tiramisu\' da 4,50 a 5,00 euro (calo 5%)',
     lambda l: az_prezzo(l, 'Tiramisu\'', 5.00, 0.05)),
]


def confronto_76(loc):
    """Commessa 76: con +20% i piccoli ritocchi non bastano. Confronta le strade di listino applicate DOPO le azioni 1-3."""
    base = valuta(loc)[1]
    picc = copy.deepcopy(loc)
    for _t, fn in loc['azioni'][:3]:
        fn(picc)
    m_picc = valuta(picc)[1]['margine']
    strade = [
        ('A. Solo piccoli ritocchi (azioni 1-3), nessun prezzo cambiato', []),
        ('B. Consigliata: A + farcite +0,50, bibite, birra, fritto misto (azioni 4-7)', [fn for _t, fn in loc['azioni'][3:]]),
        ('C. A + solo farcite +0,50 (azione 4)', [loc['azioni'][3][1]]),
        ('D. A + tutte le pizze +0,50, Margherita e Marinara comprese', [loc['alternative'][0][1]]),
        ('E. A + farcite +1,00', [loc['alternative'][1][1]]),
        ('F. A + farcite +0,50 + coperto 2,00, bevande e fritto fermi', [loc['azioni'][3][1], loc['alternative'][3][1]]),
    ]
    print('\nConfronto delle strade (listino applicato dopo le azioni 1-3; recupero | quota dell\'aumento | '
          'pizze da adulto rincarate al mese | food cost dopo):')
    for titolo, fns in strade:
        c = copy.deepcopy(picc)
        for fn in fns:
            fn(c)
        t = valuta(c)[1]
        rinc = sum(p0['pz'] for p0, p1 in zip(picc['menu'], c['menu'])
                   if p0.get('cat') == 'pizze' and p1['prezzo'] != p0['prezzo'])
        print(f"  {titolo}: {e(t['margine'] - base['margine'], 0)} | {(t['margine'] - base['margine']) / base['aumento'] * 100:.0f}% | "
              f"{e(rinc, 0)} | {t['costo'] / t['ricavi'] * 100:.1f}%")
    print(f"  (piccoli ritocchi da soli: {e(m_picc - base['margine'], 0)} euro/mese)")


LOCALI[76]['controlli'] = [confronto_76]


if __name__ == '__main__':
    md = '--md' in sys.argv
    scelte = [int(a) for a in sys.argv[1:] if a != '--md'] or sorted(LOCALI)
    for cid in scelte:
        if md:
            # pezzi pronti da incollare nella relazione: tabella e ricette
            print(tabella(LOCALI[cid])[0])
            print()
            if any('cat' in p for p in LOCALI[cid]['menu']):
                print(categorie_md(LOCALI[cid]))
                print()
            print(ricette_md(LOCALI[cid]))
            if 'costo_ora' in LOCALI[cid]:
                print()
                print(mano_md(LOCALI[cid]))
        else:
            stampa(cid)
