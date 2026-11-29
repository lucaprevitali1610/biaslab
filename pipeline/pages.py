"""Pagine statiche indicizzabili da Google: una per mercato, una per valuta e un indice.

Si generano dopo il calcolo dei punteggi, leggendo i JSON in site/data, con i numeri del giorno
già scritti nel testo (Google legge l'HTML, non i dati caricati con JavaScript).

    site/mercati/index.html              indice di tutti i mercati
    site/mercati/<slug>/index.html       es. /mercati/eurusd/, /mercati/oro/
    site/valute/<slug>/index.html        es. /valute/euro/
    site/sitemap.xml                     rigenerata con tutte le pagine
"""
import html
import json
import logging
import re
import unicodedata
from pathlib import Path

log = logging.getLogger("pages")
BASE = "https://board.prvjournal.com"
TG = "https://t.me/prvbias"
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]
TYPE_LABEL = {"major": "Coppia forex major", "cross": "Coppia forex cross", "index": "Indice azionario", "commodity": "Materia prima"}
GROUP_LABEL = {"major": "Forex major", "cross": "Forex cross", "index": "Indici", "commodity": "Materie prime"}
PILL = {"Molto rialzista": "p-vb", "Rialzista": "p-b", "Neutrale": "p-n", "Ribassista": "p-be", "Molto ribassista": "p-vbe"}
e = html.escape


# ------------------------------------------------------------------ formati italiani
def slug(s):
    s = unicodedata.normalize("NFD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s.replace("&", "")).strip("-")


def num(v, d=2):
    if v is None:
        return "—"
    s = f"{abs(v):,.{d}f}".replace(",", "§").replace(".", ",").replace("§", ".")
    return ("−" if v < 0 else "") + s


def sgn(v, d=0):
    if v is None:
        return "—"
    return ("+" if v > 0 else "") + num(v, d) if v >= 0 else num(v, d)


def date_it(iso):
    y, m, d = (int(x) for x in iso[:10].split("-"))
    return f"{d} {MESI[m - 1]} {y}"


# articoli corretti in italiano ("l'oro", "la sterlina", "dell'euro"...)
NOUN = {"Dollaro USA": "il dollaro USA", "Euro": "l'euro", "Sterlina": "la sterlina", "Yen": "lo yen", "Franco svizzero": "il franco svizzero",
        "Dollaro canadese": "il dollaro canadese", "Dollaro australiano": "il dollaro australiano", "Dollaro neozelandese": "il dollaro neozelandese",
        "Oro": "l'oro", "Argento": "l'argento", "Petrolio WTI": "il petrolio WTI", "Rame": "il rame", "S&P 500": "l'S&P 500",
        "Nasdaq 100": "il Nasdaq 100", "Dow Jones": "il Dow Jones", "Russell 2000": "il Russell 2000", "DAX 40": "il DAX 40",
        "FTSE 100": "il FTSE 100", "Nikkei 225": "il Nikkei 225"}
ARTS = (("il ", "del "), ("l'", "dell'"), ("la ", "della "), ("lo ", "dello "))


def the_parts(name):
    """('l\'', 'oro') · ('', 'EUR/USD')"""
    t = NOUN.get(name, name)
    for a, _ in ARTS:
        if t.startswith(a):
            return a, t[len(a):]
    return "", t


def of_parts(name):
    a, n = the_parts(name)
    return dict(ARTS).get(a, "di "), n


def the(name, b=False):
    a, n = the_parts(name)
    return a + (f"<b>{e(n)}</b>" if b else e(n))


def of(name, b=False):
    a, n = of_parts(name)
    return a + (f"<b>{e(n)}</b>" if b else e(n))


def cap(s):
    return s[:1].upper() + s[1:]


def bias_of(total, mx):
    r = total / mx if mx else 0
    return "Molto rialzista" if r >= .35 else "Rialzista" if r >= .12 else "Molto ribassista" if r <= -.35 else "Ribassista" if r <= -.12 else "Neutrale"


def tone(v):
    return "up" if (v or 0) > 0 else "dn" if (v or 0) < 0 else ""


def pill(label):
    return f'<span class="pill {PILL.get(label, "p-n")}">{e(label)}</span>'


def fmt_val(x, key, m):
    s = x.get(key + "_s")
    if s:
        return e(str(s).replace(".", ","))
    v = x.get(key)
    if v is None:
        return "—"
    unit = m.get("unit", "")
    d = 0 if unit == "k" else 1 if unit == "idx" else 2
    return num(v, d) + ("%" if unit.startswith("%") else "")


# ------------------------------------------------------------------ struttura comune
def page(*, path, title, desc, h1, sub, body, crumbs, demo, modified):
    url = BASE + path
    crumbs_ld = [{"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + p} for i, (n, p) in enumerate(crumbs)]
    ld = [
        {"@context": "https://schema.org", "@type": "WebPage", "name": title, "description": desc, "url": url, "inLanguage": "it-IT",
         "dateModified": modified, "isPartOf": {"@type": "WebSite", "name": "PRV Board", "url": BASE + "/"},
         "publisher": {"@type": "Organization", "name": "PRV Journal", "url": "https://prvjournal.com/"}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": crumbs_ld},
    ]
    nav = " · ".join(f'<a href="{p}">{e(n)}</a>' for n, p in crumbs[:-1]) + f" · <span>{e(crumbs[-1][0])}</span>"
    return f"""<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0e0f12">
<script>document.documentElement.dataset.theme="dark";try{{var t=localStorage.getItem("prv_theme");if(t==="light")document.documentElement.dataset.theme="light"}}catch(e){{}}</script>
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{'<meta name="robots" content="noindex">' if demo else ''}
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}/og.jpg">
<meta property="og:locale" content="it_IT">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<script>(function(){{try{{if(location.hash==="#escludimi")localStorage.setItem("umami.disabled","1")}}catch(e){{}}}})()</script>
<script defer src="https://cloud.umami.is/script.js" data-website-id="75d9e488-fb62-4892-b191-b3a72c148186" data-domains="prvjournal.com,www.prvjournal.com,tracking.prvjournal.com,board.prvjournal.com"></script>
<link rel="stylesheet" href="/fonts/fonts.css">
<link rel="stylesheet" href="/styles.css">
<style>
.sp{{max-width:980px;margin:0 auto;padding:22px 22px 60px}}
.sp-top{{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:26px}}
.sp-top .logo{{display:flex;align-items:center;gap:10px;font:600 16px var(--head);color:var(--ink);text-decoration:none}}
.sp-top nav a{{color:var(--ink2);text-decoration:none;font-size:13.5px;margin-left:16px}}
.sp-top nav a:hover{{color:var(--ink)}}
.crumbs{{font-size:12.5px;color:var(--mute);margin-bottom:8px}}.crumbs a{{color:var(--mute)}}
.sp h1{{font:700 clamp(28px,4.4vw,40px)/1.12 var(--head);letter-spacing:-.03em;margin:0 0 6px}}
.sp .lead{{color:var(--ink2);margin:0 0 22px;font-size:15px}}
.sp h2{{font:600 19px var(--head);margin:34px 0 12px;letter-spacing:-.02em}}
.sp p{{line-height:1.65;color:var(--ink2)}}
.sp .card{{padding:18px 20px}}
.kv{{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:14px}}
.kv .l{{font-size:12px;color:var(--mute)}}.kv .v{{font:600 20px var(--head);margin-top:2px}}
.up{{color:#12a568}}.dn{{color:#ee4637}}
.tb{{width:100%;border-collapse:collapse;font-size:14px}}
.tb th{{text-align:left;font-size:11.5px;color:var(--mute);font-weight:600;text-transform:uppercase;letter-spacing:.05em;padding:8px 10px;border-bottom:1px solid var(--line)}}
.tb td{{padding:9px 10px;border-bottom:1px solid var(--line)}}
.tb td.r,.tb th.r{{text-align:right}}
.tb a{{color:var(--ink);text-decoration:none}}.tb a:hover{{text-decoration:underline}}
.tbw{{overflow-x:auto}}
.cta{{display:flex;gap:10px;flex-wrap:wrap;margin:22px 0}}
.links{{display:flex;flex-wrap:wrap;gap:8px}}
.links a{{padding:7px 12px;border:1px solid var(--line);border-radius:999px;color:var(--ink2);text-decoration:none;font-size:13px}}
.links a:hover{{color:var(--ink);border-color:var(--faint)}}
.note{{font-size:12.5px;color:var(--mute)}}
.sp-foot{{margin-top:44px;padding-top:18px;border-top:1px solid var(--line);font-size:12.5px;color:var(--mute);line-height:1.7}}
.sp-foot a{{color:var(--mute)}}
</style>
</head>
<body>
<div class="sp">
  <div class="sp-top">
    <a class="logo" href="/"><span class="logo-mark"><svg width="16" height="16" viewBox="0 0 16 16"><rect x="1" y="8" width="3" height="7" rx="1.5" fill="#d9f56b"/><rect x="6.5" y="4" width="3" height="11" rx="1.5" fill="#fff"/><rect x="12" y="1" width="3" height="14" rx="1.5" fill="#d9f56b"/></svg></span>PRV Board</a>
    <nav><a href="/mercati/">Tutti i mercati</a><a href="/">Apri il Board</a><a href="{TG}" target="_blank" rel="noopener" data-umami-event="iscrizione-telegram" data-umami-event-sito="pagine-mercato">Telegram</a></nav>
  </div>
  <div class="crumbs">{nav}</div>
  <h1>{e(h1)}</h1>
  <p class="lead">{sub}</p>
{body}
  <div class="card" style="margin-top:28px;display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap">
    <div><b>📬 Il bias della settimana, ogni domenica</b><div class="note">Forza delle valute e setup principali, gratis sul canale Telegram.</div></div>
    <a class="btn" href="{TG}" target="_blank" rel="noopener" data-umami-event="iscrizione-telegram" data-umami-event-sito="pagine-mercato">Iscriviti gratis <span class="arr">→</span></a>
  </div>
  <div class="sp-foot">
    Fonti dei dati: CFTC (Commitments of Traders), FRED® della Federal Reserve Bank of St. Louis, OCSE (licenza CC BY 4.0), BIS e altre fonti pubbliche, aggiornate ogni giorno. Prezzi indicativi, possono essere in ritardo. This product uses the FRED® API but is not endorsed or certified by the Federal Reserve Bank of St. Louis.<br>
    Contenuto informativo, non costituisce consulenza finanziaria né sollecitazione all'investimento.<br>
    © PRV Journal · <a href="https://prvjournal.com/">prvjournal.com</a> · <a href="/privacy.html">Privacy e cookie</a> · <a href="/mercati/">Tutti i mercati</a>
  </div>
</div>
</body>
</html>
"""


# ------------------------------------------------------------------ testi automatici
def season_sentence(name, sd, horizon):
    if not sd:
        return ""
    w, avg, n = sd["winrate"], sd["avg"], sd["n"]
    mood = "favorevole" if sd["score"] > 0 else "sfavorevole" if sd["score"] < 0 else "neutra"
    return (f"La stagionalità dei prossimi {horizon} giorni è {mood}: negli ultimi {n} anni {the(name)} è salito "
            f"nel {w}% dei casi in questo periodo, con un rendimento medio di {sgn(avg, 2)}%.")


def fx_summary(r, B, M):
    b, q = r["base"], r["quote"]
    nb, nq = M["currency_names"][b], M["currency_names"][q]
    out = [f"Al {date_it(B['as_of'])} il bias {of(r['name'], True)} è <b>{e(r['bias'].lower())}</b>, "
           f"con un punteggio di <b>{sgn(r['total'])}</b> su un massimo di ±{r['max']}."]
    mac = r.get("macro") or 0
    out.append(f"I dati macro favoriscono {the(nb)} ({sgn(mac)})." if mac > 0 else
               f"I dati macro favoriscono {the(nq)} ({sgn(mac)})." if mac < 0 else
               "I dati macro delle due economie sono in equilibrio.")
    cot = r.get("cot") or 0
    out.append(f"Il momentum del posizionamento COT degli speculatori è a favore di {b} ({sgn(cot)})." if cot > 0 else
               f"Il momentum del posizionamento COT degli speculatori è a favore di {q} ({sgn(cot)})." if cot < 0 else
               "Il posizionamento COT non dà indicazioni nette.")
    s = season_sentence(r["name"], r.get("season_detail"), M["season_horizon"])
    if s:
        out.append(s)
    return " ".join(out)


def other_summary(r, B, M, cot_name):
    out = [f"Al {date_it(B['as_of'])} il bias {of(r['name'], True)} è <b>{e(r['bias'].lower())}</b>, "
           f"con un punteggio di <b>{sgn(r['total'])}</b> su ±{r['max']} (COT e stagionalità)."]
    cot = r.get("cot") or 0
    who = f" sul contratto {e(cot_name)}" if cot_name else ""
    out.append(f"Il posizionamento degli speculatori{who} si sta rafforzando al rialzo ({sgn(cot)})." if cot > 0 else
               f"Il posizionamento degli speculatori{who} si sta spostando al ribasso ({sgn(cot)})." if cot < 0 else
               f"Il posizionamento degli speculatori{who} è stabile.")
    s = season_sentence(r["name"], r.get("season_detail"), M["season_horizon"])
    if s:
        out.append(s)
    return " ".join(out)


def cot_rows(items):
    """items: [(etichetta, dizionario score del COT)]"""
    rows = "".join(
        f"<tr><td>{lab}</td><td class='r {tone(c['net'])}'>{sgn(c['net'])}</td><td class='r'>{sgn(c['chg_1w'])}</td>"
        f"<td class='r'>{sgn(c['chg_4w'])}</td><td class='r'>{c['pctile']}°</td><td class='r {tone(c['score'])}'>{sgn(c['score'])}</td></tr>"
        for lab, c in items if c)
    if not rows:
        return "<p class='note'>Dati COT non disponibili.</p>"
    return ("<div class='tbw'><table class='tb'><thead><tr><th>Mercato</th><th class='r'>Netto speculativo</th><th class='r'>1 sett.</th>"
            f"<th class='r'>4 sett.</th><th class='r'>Percentile 3 anni</th><th class='r'>Score</th></tr></thead><tbody>{rows}</tbody></table></div>")


def macro_table(cur, M):
    rows = ""
    for cid, clab in M["categories"]:
        for m in [m for m in M["indicators"] if m["cat"] == cid and cur["ind"].get(m["id"])]:
            x = cur["ind"][m["id"]]
            when = x.get("released") or x.get("period") or ""
            rows += (f"<tr><td>{e(m['label'])} <span class='note'>· {e(clab)}</span></td><td class='r'><b>{fmt_val(x, 'actual', m)}</b></td>"
                     f"<td class='r note'>{fmt_val(x, 'forecast', m) if x.get('forecast_s') or x.get('forecast') is not None else fmt_val(x, 'previous', m)}</td>"
                     f"<td class='r note'>{e(str(when))}</td><td class='r {tone(x.get('score'))}'>{sgn(x.get('score'))}</td></tr>")
    if not rows:
        return "<p class='note'>Dati macro non disponibili.</p>"
    return ("<div class='tbw'><table class='tb'><thead><tr><th>Dato</th><th class='r'>Attuale</th><th class='r'>Previsione / precedente</th>"
            f"<th class='r'>Periodo</th><th class='r'>Score</th></tr></thead><tbody>{rows}</tbody></table></div>")


def kv(items):
    return "<div class='kv'>" + "".join(f"<div><div class='l'>{l}</div><div class='v {c}'>{v}</div></div>" for l, v, c in items) + "</div>"


# ------------------------------------------------------------------ generazione
def build(site_dir):
    site = Path(site_dir)
    data = site / "data"
    B = json.loads((data / "board.json").read_text())
    M = json.loads((data / "meta.json").read_text())
    C = json.loads((data / "cot.json").read_text())
    demo, asof, mod = bool(B.get("demo")), B["as_of"], B["generated"]
    inst = B["instruments"]
    order = [i for g in ("major", "cross", "index", "commodity") for i in M["groups"][g] if i in inst]
    islug = {i: (i.lower() if inst[i]["type"] in ("major", "cross") else slug(inst[i]["name"])) for i in order}
    cslug = {c: slug(M["currency_names"][c]) for c in M["currencies"]}
    murl = lambda i: f"/mercati/{islug[i]}/"
    curl = lambda c: f"/valute/{cslug[c]}/"
    urls = ["/", "/mercati/"]
    hub = ("Tutti i mercati", "/mercati/")

    def write(path, content):
        f = site / path.strip("/") / "index.html"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(content)
        urls.append(path)

    def pchg(r):
        return f"{sgn(r.get('chg_1d'), 2)}%" if r.get("chg_1d") is not None else "—"

    # ---------------------------------------------------------- mercati
    for i in order:
        r = inst[i]
        fx = r["type"] in ("major", "cross")
        dg = (3 if "JPY" in i else 5) if fx else 2
        chg = r.get("chg") or {}
        top = kv([("Bias", pill(r["bias"]), ""), ("Score", f"{sgn(r['total'])} <span class='note'>/ ±{r['max']}</span>", tone(r["total"])),
                  *([("Macro", sgn(r.get("macro")), tone(r.get("macro")))] if fx else []),
                  ("COT", sgn(r.get("cot")), tone(r.get("cot"))), ("Stagionalità", sgn(r.get("season")), tone(r.get("season"))),
                  ("Ultimo prezzo", num(r.get("last"), dg), ""), ("1 giorno", pchg(r), tone(r.get("chg_1d")))])
        moves = kv([("Score, 1 settimana", sgn(chg.get("1w")), tone(chg.get("1w"))), ("1 mese", sgn(chg.get("1m")), tone(chg.get("1m"))),
                    ("3 mesi", sgn(chg.get("3m")), tone(chg.get("3m")))])
        if fx:
            b, q = r["base"], r["quote"]
            cb, cq = B["currencies"][b], B["currencies"][q]
            summary = fx_summary(r, B, M)
            sub = f"{e(M['currency_names'][b])} contro {e(M['currency_names'][q])} · aggiornato al {date_it(asof)}"
            strength = ("<div class='tbw'><table class='tb'><thead><tr><th>Valuta</th>" +
                        "".join(f"<th class='r'>{e(l)}</th>" for _, l in M["categories"]) + "<th class='r'>Macro</th><th class='r'>COT</th></tr></thead><tbody>" +
                        "".join(f"<tr><td><a href='{curl(c)}'>{c} · {e(M['currency_names'][c])}</a></td>" +
                                "".join(f"<td class='r {tone(cc['cats'].get(k))}'>{sgn(cc['cats'].get(k))}</td>" for k, _ in M["categories"]) +
                                f"<td class='r {tone(cc['total'])}'><b>{sgn(cc['total'])}</b></td><td class='r'>{sgn((cc.get('cot') or {}).get('score'))}</td></tr>"
                                for c, cc in ((b, cb), (q, cq))) + "</tbody></table></div>")
            cot = cot_rows([(f"{c} · {e(C.get(M['cot_currency'][c], {}).get('name', ''))}", B["currencies"][c].get("cot")) for c in (b, q)])
            body = (f"<div class='card'>{top}</div><p style='margin-top:18px'>{summary}</p>"
                    f"<div class='cta'><a class='btn' href='/#pair-{i}'>Apri l'analisi interattiva <span class='arr'>→</span></a></div>"
                    f"<h2>Forza delle due valute</h2>{strength}"
                    f"<p class='note'>Ogni dato macro è confrontato con la previsione degli analisti o con il dato precedente (da −2 a +2). Il macro della coppia è la differenza tra le due valute.</p>"
                    f"<h2>Posizionamento COT</h2>{cot}<p class='note'>Fonte: CFTC, Commitments of Traders. Il dollaro usa il contratto US Dollar Index. Lo score misura il momentum a 4 settimane della posizione netta.</p>"
                    f"<h2>Stagionalità</h2><p>{season_sentence(r['name'], r.get('season_detail'), M['season_horizon']) or 'Storico insufficiente.'}</p>"
                    f"<h2>Variazione del punteggio</h2><div class='card'>{moves}</div>")
            rel = [j for j in order if j != i and inst[j]["type"] in ("major", "cross") and {b, q} & {inst[j]["base"], inst[j]["quote"]}]
            title = f"{r['name']}: bias della settimana, COT e stagionalità · PRV Board"
            desc = (f"Bias {r['name']} al {date_it(asof)}: {r['bias'].lower()} ({sgn(r['total'])} su ±{r['max']}). "
                    f"Macro {sgn(r.get('macro'))}, COT {sgn(r.get('cot'))}, stagionalità {sgn(r.get('season'))}. Gratis, aggiornato ogni giorno.")
            h1 = f"{r['name']}: bias della settimana"
        else:
            code = r.get("cot_code")
            cc = C.get(code) if code else None
            summary = other_summary(r, B, M, cc["name"] if cc else "")
            sub = f"{TYPE_LABEL[r['type']]} · aggiornato al {date_it(asof)}"
            cot = cot_rows([(e(cc["name"]), cc.get("score"))]) if cc else "<p class='note'>Nessun contratto CFTC per questo mercato.</p>"
            body = (f"<div class='card'>{top}</div><p style='margin-top:18px'>{summary}</p>"
                    f"<div class='cta'><a class='btn' href='/#pair-{i}'>Apri l'analisi interattiva <span class='arr'>→</span></a></div>"
                    f"<h2>Posizionamento COT</h2>{cot}<p class='note'>Fonte: CFTC, Commitments of Traders. Lo score misura il momentum a 4 settimane della posizione netta degli speculatori.</p>"
                    f"<h2>Stagionalità</h2><p>{season_sentence(r['name'], r.get('season_detail'), M['season_horizon']) or 'Storico insufficiente.'}</p>"
                    f"<h2>Variazione del punteggio</h2><div class='card'>{moves}</div>")
            rel = [j for j in order if j != i and inst[j]["type"] == r["type"]]
            title = f"{r['name']}: bias, COT e stagionalità · PRV Board"
            desc = (f"Bias {''.join(of_parts(r['name']))} al {date_it(asof)}: {r['bias'].lower()} ({sgn(r['total'])} su ±{r['max']}). "
                    f"Posizionamento COT {sgn(r.get('cot'))}, stagionalità {sgn(r.get('season'))}. Gratis, aggiornato ogni giorno.")
            h1 = f"{r['name']}: bias, COT e stagionalità"
        body += ("<h2>Altri mercati</h2><div class='links'>" + "".join(f"<a href='{murl(j)}'>{e(inst[j]['name'])}</a>" for j in rel[:12]) +
                 "<a href='/mercati/'>Tutti i mercati →</a></div>")
        body += ("<h2>Come leggere il punteggio</h2><p>Il punteggio somma tre componenti: i dati macro delle due economie (solo per le coppie forex), "
                 "il momentum del posizionamento COT degli speculatori e la stagionalità dei prossimi 30 giorni. Va da ribassista a rialzista e serve "
                 "come contesto per preparare la settimana, non come segnale d'ingresso.</p>")
        write(murl(i), page(path=murl(i), title=title, desc=desc, h1=h1, sub=sub, body=body, demo=demo, modified=mod,
                            crumbs=[("PRV Board", "/"), hub, (r["name"], murl(i))]))

    # ---------------------------------------------------------- valute
    rank = sorted(M["currencies"], key=lambda c: -(B["currencies"][c]["total"] + ((B["currencies"][c].get("cot") or {}).get("score") or 0)))
    for c in M["currencies"]:
        cur = B["currencies"][c]
        cs = (cur.get("cot") or {}).get("score") or 0
        tot = cur["total"] + cs
        bias = bias_of(tot, 10)
        name = M["currency_names"][c]
        pos = rank.index(c) + 1
        pairs = sorted([(j, inst[j]["total"] if inst[j]["base"] == c else -inst[j]["total"]) for j in order
                        if inst[j]["type"] in ("major", "cross") and c in (inst[j]["base"], inst[j]["quote"])], key=lambda x: -x[1])
        top = kv([("Bias", pill(bias), ""), ("Forza (macro + COT)", f"{sgn(tot)} <span class='note'>/ ±10</span>", tone(tot)),
                  ("Posizione tra le 8 valute", f"{pos}ª", ""), ("Macro", sgn(cur["total"]), tone(cur["total"])), ("COT", sgn(cs), tone(cs))])
        summary = (f"Al {date_it(asof)} {the(name, True)} ({c}) è {pos}ª su 8 valute per forza, "
                   f"con un punteggio di <b>{sgn(tot)}</b> su ±10: bias <b>{e(bias.lower())}</b>. "
                   + ("Dati macro positivi: " + ", ".join(e(l.lower()) for k, l in M["categories"] if (cur["cats"].get(k) or 0) > 0) + ". "
                      if any((cur["cats"].get(k) or 0) > 0 for k, _ in M["categories"]) else "")
                   + ("Dati macro negativi: " + ", ".join(e(l.lower()) for k, l in M["categories"] if (cur["cats"].get(k) or 0) < 0) + "."
                      if any((cur["cats"].get(k) or 0) < 0 for k, _ in M["categories"]) else ""))
        pr = ("<div class='tbw'><table class='tb'><thead><tr><th>Coppia</th><th class='r'>Score con " + c + " come base</th></tr></thead><tbody>" +
              "".join(f"<tr><td><a href='{murl(j)}'>{e(inst[j]['name'])}</a></td><td class='r {tone(v)}'>{sgn(v)}</td></tr>" for j, v in pairs) +
              "</tbody></table></div>")
        body = (f"<div class='card'>{top}</div><p style='margin-top:18px'>{summary}</p>"
                f"<h2>Dati macro</h2>{macro_table(cur, M)}"
                f"<h2>Posizionamento COT</h2>{cot_rows([(e(C.get(M['cot_currency'][c], {}).get('name', c)), cur.get('cot'))])}"
                f"<h2>Coppie con {c}</h2>{pr}"
                "<h2>Altre valute</h2><div class='links'>" + "".join(f"<a href='{curl(k)}'>{k} · {e(M['currency_names'][k])}</a>" for k in M["currencies"] if k != c) + "</div>")
        path = curl(c)
        write(path, page(path=path, title=f"{name} ({c}): forza della valuta, dati macro e COT · PRV Board",
                         desc=f"{name} al {date_it(asof)}: {pos}ª su 8 valute, forza {sgn(tot)} su ±10 ({bias.lower()}). Dati macro, COT e coppie con {c}. Gratis.",
                         h1=f"{name} ({c}): forza della valuta", sub=f"Dati macro, COT e coppie · aggiornato al {date_it(asof)}",
                         body=body, demo=demo, modified=mod, crumbs=[("PRV Board", "/"), hub, (f"{name} ({c})", path)]))

    # ---------------------------------------------------------- indice
    strength = ("<div class='tbw'><table class='tb'><thead><tr><th>#</th><th>Valuta</th><th class='r'>Forza (macro + COT)</th></tr></thead><tbody>" +
                "".join(f"<tr><td>{k + 1}</td><td><a href='{curl(c)}'>{c} · {e(M['currency_names'][c])}</a></td>"
                        f"<td class='r {tone(v)}'>{sgn(v)}</td></tr>"
                        for k, (c, v) in enumerate((c, B['currencies'][c]['total'] + ((B['currencies'][c].get('cot') or {}).get('score') or 0)) for c in rank)) +
                "</tbody></table></div>")
    groups = ""
    for g in ("major", "cross", "index", "commodity"):
        ids = [i for i in M["groups"][g] if i in inst]
        groups += (f"<h2>{GROUP_LABEL[g]}</h2><div class='tbw'><table class='tb'><thead><tr><th>Mercato</th><th>Bias</th><th class='r'>Score</th><th class='r'>Score 1 sett.</th></tr></thead><tbody>" +
                   "".join(f"<tr><td><a href='{murl(i)}'>{e(inst[i]['name'])}</a></td><td>{pill(inst[i]['bias'])}</td>"
                           f"<td class='r {tone(inst[i]['total'])}'>{sgn(inst[i]['total'])} <span class='note'>/ {inst[i]['max']}</span></td>"
                           f"<td class='r {tone((inst[i].get('chg') or {}).get('1w'))}'>{sgn((inst[i].get('chg') or {}).get('1w'))}</td></tr>" for i in ids) +
                   "</tbody></table></div>")
    fxs = [i for i in order if inst[i]["type"] in ("major", "cross")]
    nb, ns = sum(1 for i in fxs if inst[i]["total"] / inst[i]["max"] >= .12), sum(1 for i in fxs if inst[i]["total"] / inst[i]["max"] <= -.12)
    body = (f"<p>Al {date_it(asof)}: {nb} coppie forex rialziste e {ns} ribassiste su {len(fxs)}. "
            f"La valuta più forte è {the(M['currency_names'][rank[0]])}, la più debole {the(M['currency_names'][rank[-1]])}.</p>"
            "<div class='cta'><a class='btn' href='/'>Apri il Board interattivo <span class='arr'>→</span></a></div>"
            f"<h2>Forza delle valute</h2>{strength}{groups}")
    (site / "mercati").mkdir(parents=True, exist_ok=True)
    (site / "mercati" / "index.html").write_text(page(
        path="/mercati/", title="Bias forex della settimana: coppie, indici e materie prime · PRV Board",
        desc=f"Il bias di 28 coppie forex, indici e materie prime al {date_it(asof)}: dati macro, COT e stagionalità in un punteggio. Gratis, aggiornato ogni giorno.",
        h1="Bias della settimana: tutti i mercati", sub=f"Forex, indici e materie prime · aggiornato al {date_it(asof)}",
        body=body, demo=demo, modified=mod, crumbs=[("PRV Board", "/"), hub]))

    # ---------------------------------------------------------- sitemap
    if not demo:
        day = asof[:10]
        freq = lambda u: "daily" if u != "/" else "daily"
        (site / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
            "".join(f"  <url><loc>{BASE}{u}</loc><lastmod>{day}</lastmod><changefreq>{freq(u)}</changefreq></url>\n" for u in urls) + "</urlset>\n")
    log.info("pagine indicizzabili: %d mercati, %d valute%s", len(order), len(M["currencies"]), " (demo: noindex, sitemap invariata)" if demo else "")
    return urls


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO)
    build(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "site")
