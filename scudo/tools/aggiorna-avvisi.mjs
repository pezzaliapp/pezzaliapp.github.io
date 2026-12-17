// Aggiorna scudo/avvisi.json leggendo il feed RSS ufficiale del CERT-AGID.
// Gira su GitHub Actions (vedi .github/workflows/scudo-avvisi.yml). Nessuna dipendenza esterna.
import { readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const FEED = 'https://cert-agid.gov.it/feed/';
const OUT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'avvisi.json');
const MAX = 15;

const CITTADINI = /phishing|smishing|truff|sms|pec|whatsapp|poste|bancoposta|postepay|banc|inps|spid|pagopa|agenzia delle entrate|multa|pacc|spedizion|rimbors|pagament|sollecit|falso|falsi|false|carta|cie|fascicolo sanitario|ministero|polizia|carabinier/i;

function decode(s) {
  return s
    .replace(/^<!\[CDATA\[/, '').replace(/\]\]>$/, '')
    .replace(/&#8211;|&#8212;/g, '–').replace(/&#8217;|&#8216;/g, "'").replace(/&#8220;|&#8221;/g, '"')
    .replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(+n))
    .replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&')
    .replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
}
const tag = (xml, t) => { const m = xml.match(new RegExp(`<${t}[^>]*>([\\s\\S]*?)</${t}>`)); return m ? decode(m[1]) : ''; };

async function main() {
  let prev = null;
  try { prev = JSON.parse(await readFile(OUT, 'utf8')); } catch {}

  let items = [];
  let errore = '';
  try {
    const res = await fetch(FEED, { headers: { 'User-Agent': 'ScudoAntiTruffa/1.0 (+https://www.alessandropezzali.it/scudo/)' } });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const xml = await res.text();
    for (const block of xml.split('<item>').slice(1)) {
      const it = block.split('</item>')[0];
      const titolo = tag(it, 'title');
      const link = tag(it, 'link');
      const data = new Date(tag(it, 'pubDate'));
      if (!titolo || !/^https:\/\/cert-agid\.gov\.it\//.test(link) || isNaN(data)) continue;
      const riepilogo = /sintesi riepilogativa/i.test(titolo);
      items.push({
        titolo, link, data: data.toISOString(),
        tipo: riepilogo ? 'riepilogo' : (CITTADINI.test(titolo) ? 'cittadini' : 'tecnico')
      });
    }
    items = items.slice(0, MAX);
    if (!items.length) throw new Error('feed vuoto o formato cambiato');
  } catch (e) {
    errore = String(e.message || e);
    items = prev?.items || [];
  }

  const out = {
    fonte: 'CERT-AGID, Agenzia per l\'Italia Digitale',
    fonte_url: FEED,
    aggiornato: errore ? (prev?.aggiornato || null) : new Date().toISOString(),
    ultimo_tentativo: new Date().toISOString(),
    errore,
    items
  };
  // Scrive solo se cambia qualcosa di sostanziale, per non creare commit inutili.
  const same = prev && JSON.stringify(prev.items) === JSON.stringify(out.items) && prev.errore === out.errore;
  if (same) { console.log('Nessuna novità.'); return; }
  await writeFile(OUT, JSON.stringify(out, null, 2) + '\n');
  console.log(errore ? 'Errore: ' + errore : `Aggiornati ${items.length} avvisi.`);
}
main();
