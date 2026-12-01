# Uusi automaatioputki: ohje Stefu-agentille

Tällä ohjeella Stefu (tai kuka tahansa Claude) tekee uuden sähköpostiautomaatioputken tai kokonaiset putket uudelle sivustolle. Pyyntö voi olla esimerkiksi:

- ”Tee LohiAI:lle syntymäpäiväviesti-putki.”
- ”Tee yleisimmät automaatioputket sivustolle https://esimerkki.fi.”

## 1. Lähtötiedot

1. Lue projektin Drive-dokumentit:
   - *Sähköpostipohjien design-kooste: värit, napit, linkit, fontit* (yksi pää-CTA bulletproof-nappina, 16/24 px leipäteksti, kontrasti vähintään 4,5:1, alleviivatut linkit, lakisääteinen footer).
   - *Automaatiotyönkulut: lähteet ja tiivistelmä* (yleisimmät työnkulut: tervetuloa, nurturointi, hylätty ostoskori, oston jälkeinen seuranta, palaute, uudelleenaktivointi, perehdytys).
2. Hae sisältö sivustolta. WordPress.com-sivustolla käytä WordPress-liitännäistä (sivut ja niiden sisältö). **Älä keksi mitään, mitä sivustolla ei sanota.** Luvut, päivämäärät ja nimet tulevat sivulta.

## 2. Uusi sivusto?

Jos putket tehdään toiselle sivustolle, kopioi repo tai tee uusi kansio ja päivitä `asetukset.json`:
`sivusto_url`, `brandi`, `tagline`, lähettäjä, yhteystiedot, `tilauksen_syy`, `footer_iskulause`, `some` ja `varit` (sivuston omat värit; tarkastukset mittaavat kontrastit). Vaihda `kuvat/`-kansioon sivuston omat kuvat (1200 × 670, alle 200 kt).

Valitse putket sivuston luonteen mukaan:

| Sivusto | Putket |
|---|---|
| Verkkokauppa | tervetuloa, hylätty ostoskori, oston jälkeinen seuranta, arvostelupyyntö, uudelleenaktivointi, uutiskirje |
| Palvelu tai SaaS | tervetuloa, perehdytys (onboarding), kokeilun jälkeinen seuranta, nurturointi, uudelleenaktivointi |
| Henkilö- tai sisältösivusto (kuten LohiAI) | tervetuloa, nurturointi, selauksen hylkäys, käytön jälkeinen palaute, uudelleenaktivointi, viikkokirje |

## 3. Tee putken runko

```
python3 tyokalut/uusi_putki.py <id> "<Nimi>" <viestien määrä>
```

Täytä kaikki `TÄYTÄ`-kohdat. Kentät:

| Kenttä | Mitä siihen tulee |
|---|---|
| `laukaisija` | Mikä käynnistää putken (tilaus, klikkaus, sivukäynti, ajastus, passiivisuus). |
| `poistuminen` | Ehdot, joilla tilaaja poistuu putkesta. Aina myös peruutus. |
| `custobar` | Askeleet Custobarin automaatioeditoriin: aloitusehto, odotukset, ehdot, tagit. |
| `viestit[].ajoitus` | Milloin viesti lähtee suhteessa edelliseen. |
| `viestit[].kuva` | Valinnainen kuva `kuvat/`-kansiosta, aina `kuva_alt` mukaan. |
| `viestit[].lista` | Valinnainen numeroitu lista. |
| `viestit[].valinnat` | Valinnaiset tekstilinkit (esim. kiinnostus tai lähetystahti), joista Custobar tallentaa tagin (`tagi`). `valinnat_sijainti: "cta_jalkeen"` siirtää ne napin alle. |
| `viestit[].hyoty` | Valinnainen korostuslaatikko. |
| `viestit[].cta_tagi` | Valinnainen tagi pää-CTA:n klikkaukselle. |
| `viestit[].lopputervehdys` | Oletus ”Terveisin,”. |

Tekstissä toimivat `**lihavointi**` ja `[linkki](https://...)`.

## 4. Kirjoitussäännöt

- Aiherivi 30–50 merkkiä (n. 42), esikatseluteksti 80–100 merkkiä ja täydentää aiheriviä.
- Tärkein asia ensin, sinä-puhuttelu, kappaleet 2–3 virkettä.
- Yksi pää-CTA (verbi + hyöty, ei ”Klikkaa tästä”), muut linkit tekstilinkkeinä.
- P.S.-rivi, ei CAPSia, huutomerkkejä eikä roskapostisanoja.
- Suomen kirjoitusasu: ” ”-lainausmerkit, ajatusviiva –, päivämäärät 16.11., kellonajat klo 9.30.
- Kiire ja niukkuus vain todellisina.

## 5. Rakenna ja tarkasta

```
pip install jinja2 pillow playwright
python3 tyokalut/rakenna.py <id>     # yksi putki
python3 tyokalut/rakenna.py          # kaikki
```

Korjaa virheet. Huomiot paikkamerkeistä (tietosuojaseloste), etunimestä ja linkkitageista jäävät muistutuksiksi Custobarin asetuksia varten. Katso `viestit/<id>/viesti.png` ja `viesti-mobiili.png` silmämääräisesti.

## 6. Julkaise

Commit ja push. GitHub Pages päivittää sivun parissa minuutissa. **Viestejä ei lähetetä automaattisesti:** putket rakennetaan Custobariin sivun ohjeiden mukaan, ja testilähetys tehdään ennen käyttöönottoa.
