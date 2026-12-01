# LohiAI-sähköpostiautomaatiot

Sivusto, joka esittelee ja tuottaa LohiAI:n sähköpostiautomaatioputket: kuusi yleisintä putkea ja 14 valmista viestiä Custobariin. Sisältö on koottu [LohiAI-sivustolta](https://lohiai.wordpress.com/), ja ulkoasu seuraa [viikkokirjeiden projektisivua](https://lohiai.wordpress.com/projektit/viikkokirjeet/).

Sivusto: https://taimenmiesai.github.io/sahkopostiautomaatio/

| # | Putki | Tyyppi | Viestit |
|---|---|---|---|
| 01 | Tervetuloa-sarja | Tervetuloviestisarja | 3 |
| 02 | Opintopolku: tekoäly markkinoinnin apuna | Liidien nurturointi | 4 |
| 03 | Jäikö kesken? Sivutarkastaja-muistutus | Selauksen hylkäys (hylätyn ostoskorin vastine) | 2 |
| 04 | Kokeilun jälkeen: vinkit ja palaute | Käytön jälkeinen seuranta ja palautepyyntö | 2 |
| 05 | Uudelleenaktivointi ja listan siivous | Uudelleenaktivointi | 3 |
| 06 | Viikkokirje | Toistuva uutiskirje ([oma repo](https://github.com/taimenmiesai/sahkoposti)) | – |

Jokaisesta putkesta sivulla näkyvät laukaisija, kulku, poistumisehdot, mittarit ja Custobar-asetukset. Jokaisesta viestistä näkyvät kuva (työpöytä ja mobiili), aiherivi, esikatseluteksti, tekstiversio ja tarkastukset, ja **Kopioi HTML-koodi** -napilla koodin saa suoraan Custobariin.

## Rakenne
```
asetukset.json            lähettäjä, footerin tiedot, Custobar-tagit, värit
putket/NN-<id>.json       putken kuvaus ja viestien sisältö
kuvat/                    viestien ja sivun kuvat (LohiAI:n kuvitukset)
tyokalut/viesti.html.j2   sähköpostipohja Driven Custobar-kirjemoduulien päälle (sama kuin viikkokirjeessä)
tyokalut/sivu.html.j2     sivuston pohja
tyokalut/rakenna.py       rakentaa viestit, tekstiversiot, tarkastukset, kuvakaappaukset ja index.html
tyokalut/uusi_putki.py    tekee uuden putken rungon
viestit/<viestin-id>/     rakennetut viestit
UUSI_PUTKI.md             ohje uuden putken tai uuden sivuston putkien tekemiseen
```

## Rakentaminen
```
pip install jinja2 pillow playwright
python3 tyokalut/rakenna.py
```

## Ennen käyttöönottoa
1. Lisää `asetukset.json`-tiedostoon tietosuojaselosteen osoite (`CUSTOBAR_TIETOSUOJASELOSTE`).
2. Rakenna putket Custobariin kunkin putken ”Näin rakennat putken Custobariin” -ohjeen mukaan, ja lisää linkkien klikkauksille tagit (`kiinnostus_*`, `tahti_*`).
3. Putki 03 tarvitsee Custobarin seurantaskriptin sivustolle. WordPress.comissa omat skriptit vaativat maksullisen paketin, joten putki 03 odottaa sitä. Kerro sivukäyntien käytöstä tietosuojaselosteessa.
4. Päivitä putken 05 ensimmäisen viestin poiminnat aikajanan uusimmista vaiheista.
5. Lähetä jokainen viesti testinä itsellesi (Gmail, Outlook, Apple Mail, myös tumma tila) ja tarkista, miltä tervehdys näyttää ilman etunimeä.

## Tarkastukset
Rakennus tarkastaa jokaisesta viestistä aiherivin ja esikatselutekstin pituuden, HTML:n koon (Gmailin 102 kt raja), pääviestin tekstinä ennen kuvaa, yhden pää-CTA:n, alt-tekstit, kuvien koon, linkit ja UTM-seurannan (`utm_source=automaatio`, `utm_campaign=<putki>`, `utm_content=<viesti>-<kohta>`), värikontrastit (WCAG), lakisääteiset footer-osat sekä suomen kirjoitusasun yleisimmät virheet.
