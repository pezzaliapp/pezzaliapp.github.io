# Scudo anti-truffa

App web installabile (iPhone e Android) per difendersi dalle truffe online e telefoniche, comprese quelle con voce clonata dall'AI e furto dell'account WhatsApp.

Indirizzo: https://www.alessandropezzali.it/scudo/

- **Gratuita**, senza pubblicità, non raccoglie dati: le spunte restano sul telefono di chi la usa.
- **Funziona offline** dopo il primo caricamento (service worker).
- **Avvisi ufficiali automatici**: ogni 6 ore una GitHub Action (`.github/workflows/scudo-avvisi.yml`) legge il feed RSS pubblico del CERT-AGID (https://cert-agid.gov.it/feed/) e aggiorna `avvisi.json`. L'app mostra solo titolo, data e link all'articolo ufficiale.
- **Consigli e regole** verificati a mano sulle fonti ufficiali elencate nella sezione "Fonti ufficiali" dell'app; ogni modifica è annotata nel "Registro delle correzioni".

## File

- `index.html` – l'app
- `manifest.webmanifest`, `sw.js`, `icon/` – installazione e funzionamento offline
- `avvisi.json` – avvisi ufficiali, aggiornato in automatico
- `tools/aggiorna-avvisi.mjs` – script che legge il feed del CERT-AGID (Node 20, nessuna dipendenza)
