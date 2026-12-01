#!/usr/bin/env python3
"""Rakentaa sähköpostiautomaatioputket ja sivuston.

  python3 tyokalut/rakenna.py                 kaikki putket ja index.html
  python3 tyokalut/rakenna.py tervetuloa      vain yksi putki (+ index.html)
  python3 tyokalut/rakenna.py --ei-kuvakaappauksia

Lukee juuren asetukset.json-tiedoston ja putket/*.json-tiedostot ja tekee
jokaisesta viestistä kansion viestit/<viestin-id>/:
  viesti.html   Custobariin kopioitava HTML (taulukot + inline-tyylit)
  viesti.txt    tekstiversio
  viesti.png / viesti-mobiili.png  kuvakaappaukset sivustoa varten
  tarkastukset.json  tarkastusten tulokset
ja lopuksi sivuston index.html sekä koosteen viestit/index.json.
"""
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlencode, urlparse, parse_qsl, urlunparse

from jinja2 import Environment, FileSystemLoader
from markupsafe import Markup
from PIL import Image

JUURI = Path(__file__).resolve().parent.parent
TYOKALUT = JUURI / "tyokalut"


# ---------- apufunktiot ----------

def lue_json(polku):
    return json.loads(Path(polku).read_text(encoding="utf-8"))


def lisaa_utm(url, a, kampanja, sisalto=None):
    """Lisää UTM-parametrit vain oman sivuston linkkeihin (ankkuri säilyy)."""
    if not url.startswith(a["sivusto_url"]):
        return url
    osat = urlparse(url)
    q = dict(parse_qsl(osat.query))
    q.update(a["utm"])
    q["utm_campaign"] = kampanja
    if sisalto:
        q["utm_content"] = sisalto
    return urlunparse(osat._replace(query=urlencode(q)))


def md_html(teksti, linkkivari, linkki_fn):
    """**lihavointi** ja [teksti](url) -> HTML inline-tyyleillä."""
    t = html.escape(teksti, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)

    def korvaa(m):
        url = linkki_fn(html.unescape(m.group(2)))
        return (f'<a href="{html.escape(url)}" style="color:{linkkivari};'
                f'text-decoration:underline;">{m.group(1)}</a>')
    t = re.sub(r"\[(.+?)\]\((.+?)\)", korvaa, t)
    return Markup(t)


def md_teksti(teksti):
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", teksti)
    return re.sub(r"\[(.+?)\]\((.+?)\)", r"\1 (\2)", t)


def md_sivu(teksti):
    """Sama kuin md_html, mutta sivuston omilla luokilla."""
    t = html.escape(teksti, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\[(.+?)\]\((.+?)\)", lambda m: f'<a href="{html.escape(html.unescape(m.group(2)))}">{m.group(1)}</a>', t)
    return Markup(t)


def kontrasti(c1, c2):
    def lum(hexv):
        hexv = hexv.lstrip("#")
        rgb = [int(hexv[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        rgb = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in rgb]
        return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    l1, l2 = sorted([lum(c1), lum(c2)], reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


# ---------- tarkastukset ----------

ROSKASANAT = ["ilmainen!", "100 % varma", "klikkaa tästä", "klikkaa heti", "voita",
              "rahaa nopeasti", "takuuvarma", "osta nyt!", "viimeinen mahdollisuus"]


def tarkasta(v, a, html_koodi, teksti, putki):
    tulos = []

    def lisaa(tila, ryhma, nimi, tieto):
        tulos.append({"tila": tila, "ryhma": ryhma, "nimi": nimi, "tieto": tieto})

    taytettavat = json.dumps(v, ensure_ascii=False).count("TÄYTÄ")
    if taytettavat:
        lisaa("virhe", "Sisältö", "Täyttämättömät kohdat", f"{taytettavat} TÄYTÄ-kohtaa jäljellä")

    # Aiherivi ja esikatseluteksti
    n = len(v["aiherivi"])
    lisaa("ok" if 30 <= n <= 50 else "varoitus", "Aiherivi", "Aiherivin pituus",
          f"{n} merkkiä (tavoite 30–50, paras n. 42)")
    n = len(v["preheader"])
    lisaa("ok" if 80 <= n <= 100 else "varoitus", "Aiherivi", "Esikatselutekstin pituus",
          f"{n} merkkiä (tavoite 80–100)")
    lisaa("ok" if v["preheader"].lower()[:25] != v["aiherivi"].lower()[:25] else "varoitus",
          "Aiherivi", "Esikatseluteksti täydentää aiheriviä", "Ei toista aiheriviä")
    ah = v["aiherivi"]
    huuto = ah.count("!") > 0 or bool(re.search(r"\b[A-ZÅÄÖ]{4,}\b", ah.replace("GEO", "").replace("SEO", "")))
    lisaa("virhe" if huuto else "ok", "Aiherivi", "Ei huutoa",
          "Ei CAPS-sanoja eikä huutomerkkejä" if not huuto else "Poista CAPS/huutomerkit")

    # Rakenne ja sisältö
    koko = len(html_koodi.encode("utf-8")) / 1024
    lisaa("ok" if koko < 90 else ("varoitus" if koko < 100 else "virhe"), "Tekniikka",
          "HTML:n koko (Gmailin 102 kt raja)", f"{koko:.1f} kt")
    h1 = html_koodi.find("<h1")
    img = html_koodi.find('class="cb-module-image"')
    if img > 0:
        lisaa("ok" if 0 < h1 < img else "virhe", "Sisältö", "Pääviesti tekstinä ennen kuvaa",
              "Otsikko ja ingressi ovat HTML-tekstiä ennen kuvaa (näkyy, vaikka kuvat olisi estetty)")
    else:
        lisaa("ok", "Sisältö", "Tekstipainotteinen viesti", "Ei pääkuvaa: viesti toimii myös, kun kuvat on estetty")
    ctat = html_koodi.count('data-paa-cta="1"')
    lisaa("ok" if ctat == 1 else "virhe", "Sisältö", "Yksi pää-CTA",
          f"{ctat} bulletproof-nappi(a), muut linkit tekstilinkkeinä")
    cta = v["cta_teksti"]
    lisaa("ok" if not re.match(r"(?i)klikkaa|lue tästä|tästä", cta) else "varoitus", "Sisältö",
          "CTA kertoo hyödyn", f"”{cta}” (verbi + hyöty, ei ”Klikkaa tästä”)")
    sanat = len(re.findall(r"\w+", teksti))
    kuvia = len(re.findall(r'class="cb-module-image"', html_koodi))
    lisaa("ok" if sanat >= 90 else "varoitus", "Toimitettavuus", "Kuva/teksti-tasapaino",
          f"{sanat} sanaa tekstiä, {kuvia} kuva(a)")

    # Kuvat
    imgs = re.findall(r"<img[^>]*>", html_koodi)
    ilman_alt = [i for i in imgs if not re.search(r'alt="[^"]{5,}"', i)]
    lisaa("ok" if not ilman_alt else "virhe", "Saavutettavuus", "Kuvien alt-tekstit",
          f"{len(imgs) - len(ilman_alt)}/{len(imgs)} kuvalla kuvaava alt-teksti" if imgs else "Ei kuvia")
    if v.get("kuva"):
        f = JUURI / "kuvat" / v["kuva"]
        kt = f.stat().st_size // 1024
        lisaa("ok" if kt <= 200 else "varoitus", "Tekniikka", "Kuvan koko (alle 200 kt)", f"{v['kuva']} {kt} kt")

    # Linkit
    hrefit = re.findall(r'href="([^"]+)"', html_koodi)
    huonot = [h for h in hrefit if not (h.startswith("https://") or h.startswith("mailto:")
                                        or h.startswith("CUSTOBAR_") or re.fullmatch(r"--[a-z_]+--", h))]
    lisaa("ok" if not huonot else "virhe", "Linkit", "Linkit ovat https- tai mailto-muotoisia",
          f"{len(hrefit)} linkkiä" + (f", korjaa: {huonot}" if huonot else ""))
    omat = [h for h in hrefit if h.startswith(a["sivusto_url"])]
    ilman_utm = [h for h in omat if "utm_campaign=" not in h]
    lisaa("ok" if not ilman_utm else "varoitus", "Mittaus", "UTM-seuranta omissa linkeissä",
          f"{len(omat) - len(ilman_utm)}/{len(omat)} linkissä utm_campaign={putki['id']}")
    tagit = re.findall(r'data-tagi="([^"]+)"', html_koodi)
    if tagit:
        lisaa("varoitus", "Mittaus", "Linkkitagit Custobariin",
              "Lisää Custobarin automaatioon linkin klikkauksesta tagi: " + ", ".join(tagit))
    lisaa("ok" if 'href="--weblink--"' in html_koodi else "virhe", "Rakenne", "Avaa selaimessa -linkki",
          "Ylhäällä, Custobarin tagi --weblink--")
    moduulit = re.findall(r'data-generator-module-title="([^"]+)"', html_koodi)
    lisaa("ok" if moduulit and len(re.findall(r'class="cb-module[ "]', html_koodi)) == len(moduulit) else "virhe",
          "Rakenne", "Custobar-kirjemoduulit (Drive)",
          f"{len(moduulit)} moduulia: " + ", ".join(dict.fromkeys(moduulit)))
    if a.get("etunimi_tagi"):
        lisaa("varoitus", "Rakenne", "Etunimen varmistus",
              f"Tervehdys käyttää tagia {a['etunimi_tagi']} – tarkista testilähetyksellä, miltä viesti näyttää, jos etunimi puuttuu")

    # Värikontrastit
    c = a["varit"]
    parit = [
        ("Leipäteksti", c["teksti"], c["valkoinen"], 4.5),
        ("Nappi (valkoinen teksti)", "#FFFFFF", c["korostus_tumma"], 4.5),
        ("Linkit ja yläotsikot", c["korostus_tumma"], c["valkoinen"], 4.5),
        ("Valinnat ja hyötylaatikko lämpimällä pohjalla", c["korostus_tumma"], c["pohja_lammin"], 4.5),
        ("AI-ribboni", c["tumma"], c["korostus"], 4.5),
        ("Footerin pienet tekstit", "#C9CBC4", c["tumma"], 4.5),
        ("Avaa selaimessa", c["harmaa"], c["valkoinen"], 4.5),
    ]
    for nimi, etu, tausta, raja in parit:
        r = kontrasti(etu, tausta)
        lisaa("ok" if r >= raja else "virhe", "Saavutettavuus", f"Kontrasti: {nimi}",
              f"{r:.1f}:1 (vaatimus {raja}:1)")
    lisaa("ok", "Saavutettavuus", "Värisokeus", "Leipätekstin linkit alleviivattu, tieto ei pelkän värin varassa")

    # Lainsäädäntö
    for avain, nimi in [("peruutus_url", "Maksuton peruutuslinkki"),
                        ("asetukset_url", "Tilausasetukset (preference center)"),
                        ("tietosuoja_url", "Linkki tietosuojaselosteeseen")]:
        arvo = a[avain]
        if not arvo:
            lisaa("varoitus", "Lainsäädäntö", nimi, "Ei käytössä – lisää asetukset.json-tiedostoon, jos Custobarissa on tähän tagi tai sivu")
        elif arvo.startswith("CUSTOBAR_"):
            lisaa("varoitus", "Lainsäädäntö", nimi, f"Paikkamerkki {arvo} – vaihda asetukset.json-tiedostoon oikea osoite")
        else:
            lisaa("ok", "Lainsäädäntö", nimi, arvo)
    lisaa("ok" if a["yhteys_email"] in html_koodi and a["yritys"] in html_koodi else "virhe",
          "Lainsäädäntö", "Lähettäjän nimi ja yhteystiedot", f"{a['yritys']}, {a['yhteys_email']}")
    syy = putki.get("tilauksen_syy") or a["tilauksen_syy"]
    lisaa("ok" if syy in html_koodi else "virhe", "Lainsäädäntö", "Kerrotaan, miksi viesti tulee", syy)

    # Kieli
    kaikki = " ".join([v["aiherivi"], v["preheader"], teksti])
    loydetyt = [s for s in ROSKASANAT if s in kaikki.lower()]
    lisaa("ok" if not loydetyt else "varoitus", "Teksti", "Roskapostisanat",
          "Ei löytynyt" if not loydetyt else ", ".join(loydetyt))
    ongelmat = []
    if '"' in kaikki:
        ongelmat.append('suorat lainausmerkit " (käytä ”)')
    if re.search(r"\s-\s", kaikki.replace("-" * 40, "")):
        ongelmat.append("yhdysmerkki välissä (käytä ajatusviivaa –)")
    if re.search(r"klo\.?\s*\d{1,2}:\d{2}", kaikki):
        ongelmat.append("kellonaika kaksoispisteellä (klo 9.30)")
    if re.search(r"\d%", kaikki):
        ongelmat.append("prosentti ilman välilyöntiä (29 %)")
    lisaa("ok" if not ongelmat else "varoitus", "Teksti", "Kirjoitusasu (Kielitoimiston ohjeet)",
          "Lainausmerkit, viivat ja kellonajat kunnossa" if not ongelmat else "; ".join(ongelmat))
    pitkat = [kp for kp in v.get("kappaleet", []) if len(re.findall(r"[.!?](\s|$)", kp)) > 3]
    lisaa("ok" if not pitkat else "varoitus", "Teksti", "Lyhyet kappaleet", "Enintään 2–3 virkettä per kappale")
    lisaa("ok" if teksti.strip() else "virhe", "Toimitettavuus", "Tekstiversio", "viesti.txt luotu")
    return tulos


# ---------- kuvakaappaus ----------

def kuvakaappaukset(tehtavat):
    """tehtavat: lista (kansio, html_koodi)."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright puuttuu, kuvakaappaukset ohitetaan (pip install playwright)")
        return
    selaimet = ["/usr/bin/google-chrome", "/opt/pw-browsers/chromium/chrome-linux64/chrome", None]
    with sync_playwright() as pw:
        selain = None
        for polku in selaimet:
            try:
                selain = pw.chromium.launch(executable_path=polku, args=["--no-sandbox"]) if polku else pw.chromium.launch()
                break
            except Exception:
                continue
        if not selain:
            print("Selainta ei löytynyt, kuvakaappaukset ohitetaan")
            return
        for kansio, koodi in tehtavat:
            tmp = kansio / "_esikatselu.html"
            tmp.write_text(koodi, encoding="utf-8")
            for nimi, leveys, skaala in [("viesti.png", 860, 1.5), ("viesti-mobiili.png", 390, 2)]:
                sivu = selain.new_page(viewport={"width": leveys, "height": 800}, device_scale_factor=skaala)
                sivu.goto(tmp.resolve().as_uri())
                sivu.wait_for_load_state("networkidle")
                sivu.screenshot(path=str(kansio / nimi), full_page=True)
                sivu.close()
                im = Image.open(kansio / nimi).convert("P", palette=Image.ADAPTIVE, colors=256)
                im.save(kansio / nimi, optimize=True)
            tmp.unlink()
        selain.close()


# ---------- päärunko ----------

def tekstiversio(v, a, putki, linkki, selain_url):
    rivit = [f"{a['brandi']} – {putki['nimi']}", f"Näytä selaimessa: {selain_url}", "",
             v["ylaotsikko"].upper(), v["otsikko"], "",
             (f"Hei {a['etunimi_tagi']}! " if a.get("etunimi_tagi") else "Hei! ") + md_teksti(v["ingressi"]), ""]
    rivit += [md_teksti(x) + "\n" for x in v.get("kappaleet", [])]
    if v.get("lista"):
        rivit.append(v["lista_otsikko"])
        rivit += [f"{i}. {md_teksti(x)}" for i, x in enumerate(v["lista"], 1)]
        rivit.append("")

    def valinnat():
        r = [v["valinnat_otsikko"]]
        for va in v["valinnat"]:
            r.append(f"• {va['teksti']}: {linkki(va['url'], 'valinta-' + (va.get('tagi') or 'x'))}")
        return r + [""]
    if v.get("valinnat") and v.get("valinnat_sijainti") != "cta_jalkeen":
        rivit += valinnat()
    if v.get("hyoty"):
        rivit += [md_teksti(v["hyoty"]), ""]
    rivit += [f"{v['cta_teksti']}: {linkki(v['cta_url'], 'cta')}", ""]
    if v.get("valinnat") and v.get("valinnat_sijainti") == "cta_jalkeen":
        rivit += valinnat()
    rivit += ["-" * 40, v.get("lopputervehdys") or "Terveisin,", a["allekirjoitus"], ""]
    if v.get("ps"):
        rivit += ["P.S. " + re.sub(r"\[(.+?)\]\((.+?)\)", lambda m: f"{m.group(1)}: {linkki(m.group(2))}",
                                   v["ps"].replace("**", "")), ""]
    rivit += ["-" * 40, putki.get("tilauksen_syy") or a["tilauksen_syy"],
              f"Peru tilaus: {a['peruutus_url']}",
              *([f"Muokkaa tilausasetuksia: {a['asetukset_url']}"] if a["asetukset_url"] else []),
              *([f"Tietosuojaseloste: {a['tietosuoja_url']}"] if a["tietosuoja_url"] else []),
              f"{a['yritys']} · {a['postiosoite']} · {a['yhteys_email']}"]
    return "\n".join(rivit)


def rakenna(rajaus=None, kuvat=True):
    a = lue_json(JUURI / "asetukset.json")
    c = a["varit"]
    putket = [lue_json(p) for p in sorted((JUURI / "putket").glob("*.json"))]
    env = Environment(loader=FileSystemLoader(TYOKALUT), autoescape=True, trim_blocks=True, lstrip_blocks=True)
    pohja = env.get_template("viesti.html.j2")
    kaappaukset = []
    kooste = []

    for putki in putket:
        for i, v in enumerate(putki["viestit"], 1):
            v["numero"] = i
            kansio = JUURI / "viestit" / v["id"]
            v["kansio"] = f"viestit/{v['id']}"
            if rajaus and putki["id"] != rajaus:
                # käytetään aiemmin rakennettuja tarkastuksia sivulla
                tp = kansio / "tarkastukset.json"
                v["tarkastukset"] = lue_json(tp) if tp.exists() else {"yhteenveto": {}, "tarkastukset": []}
                tx = kansio / "viesti.txt"
                v["teksti"] = tx.read_text(encoding="utf-8") if tx.exists() else ""
                continue
            kansio.mkdir(parents=True, exist_ok=True)
            if v.get("kuva"):
                v["kuva_url"] = f"{a['julkaisu_url']}/kuvat/{v['kuva']}"
            selain_url = f"{a['julkaisu_url']}/{v['kansio']}/viesti.html"

            def linkki(url, sisalto=None, _v=v):
                return lisaa_utm(url, a, putki["id"], f"{_v['id']}-{sisalto}" if sisalto else _v["id"])

            koodi = pohja.render(v=v, a=a, c=c, putki=putki, linkki=linkki,
                                 md=lambda t, _l=linkki: md_html(t, c["korostus_tumma"], _l))
            koodi = re.sub(r"\n\s*\n+", "\n", koodi)
            (kansio / "viesti.html").write_text(koodi, encoding="utf-8")
            teksti = tekstiversio(v, a, putki, linkki, selain_url)
            (kansio / "viesti.txt").write_text(teksti, encoding="utf-8")
            tulos = tarkasta(v, a, koodi, teksti, putki)
            yht = {t: sum(1 for x in tulos if x["tila"] == t) for t in ("ok", "varoitus", "virhe")}
            v["tarkastukset"] = {"yhteenveto": yht, "tarkastukset": tulos}
            v["teksti"] = teksti
            (kansio / "tarkastukset.json").write_text(
                json.dumps(v["tarkastukset"], ensure_ascii=False, indent=2), encoding="utf-8")
            kaappaukset.append((kansio, koodi.replace(a["julkaisu_url"] + "/kuvat/", "../../kuvat/")))
            print(f"  {v['id']}: ok={yht['ok']} varoitus={yht['varoitus']} virhe={yht['virhe']}")
            for x in tulos:
                if x["tila"] == "virhe":
                    print(f"    [virhe] {x['nimi']}: {x['tieto']}")
        kooste.append({
            "id": putki["id"], "nimi": putki["nimi"], "tyyppi": putki["tyyppi"], "laukaisija": putki["laukaisija"],
            "viestit": [{"id": v["id"], "ajoitus": v["ajoitus"], "aiherivi": v["aiherivi"], "preheader": v["preheader"],
                         "html": f"{a['julkaisu_url']}/{v['kansio']}/viesti.html",
                         "yhteenveto": v["tarkastukset"]["yhteenveto"]} for v in putki["viestit"]],
        })

    if kuvat and kaappaukset:
        print("Kuvakaappaukset...")
        kuvakaappaukset(kaappaukset)

    (JUURI / "viestit").mkdir(exist_ok=True)
    (JUURI / "viestit" / "index.json").write_text(
        json.dumps({"lahettaja": f"{a['lahettaja_nimi']} <{a['lahettaja_osoite']}>", "putket": kooste},
                   ensure_ascii=False, indent=2), encoding="utf-8")

    sivu = env.get_template("sivu.html.j2")
    viesteja = sum(len(p["viestit"]) for p in putket)
    (JUURI / "index.html").write_text(
        sivu.render(a=a, c=c, putket=putket, viesteja=viesteja, md=md_sivu, utm=lambda u, s: lisaa_utm(u, a, "sahkopostiautomaatio-sivu", s)),
        encoding="utf-8")
    print(f"Valmis: {len(putket)} putkea, {viesteja} viestiä, index.html päivitetty")


if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    rakenna(args[0] if args else None, kuvat="--ei-kuvakaappauksia" not in sys.argv)
