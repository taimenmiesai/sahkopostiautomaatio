#!/usr/bin/env python3
"""Luo uuden automaatioputken rungon: python3 tyokalut/uusi_putki.py <id> "<Nimi>" [viestien määrä]

Esimerkki: python3 tyokalut/uusi_putki.py syntymapaiva "Syntymäpäiväviesti" 1

Tekee tiedoston putket/NN-<id>.json, jossa jokainen täytettävä kohta alkaa sanalla TÄYTÄ.
Täytä kohdat (ohje: UUSI_PUTKI.md) ja aja sitten python3 tyokalut/rakenna.py <id>.
"""
import json
import re
import sys
from pathlib import Path

JUURI = Path(__file__).resolve().parent.parent


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    pid, nimi = sys.argv[1], sys.argv[2]
    maara = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    if not re.fullmatch(r"[a-z0-9-]+", pid):
        raise SystemExit("Id saa sisältää vain pieniä kirjaimia a–z, numeroita ja väliviivoja")
    olemassa = sorted((JUURI / "putket").glob("*.json"))
    if any(json.loads(p.read_text(encoding="utf-8"))["id"] == pid for p in olemassa):
        raise SystemExit(f"Putki {pid} on jo olemassa")
    numero = f"{len(olemassa) + 1:02d}"
    T = "TÄYTÄ: "
    putki = {
        "id": pid, "numero": numero, "nimi": nimi,
        "tyyppi": T + "esim. Tervetuloviestisarja", "lappu": T + "lyhyt tunniste kortille",
        "lyhyesti": T + "yksi virke kortille", "kuvaus": T + "2–3 virkettä: mitä putki tekee ja miksi",
        "laukaisija": T + "mikä käynnistää putken", "tavoite": T + "mitä putkella halutaan saada aikaan",
        "kohderyhma": T + "keille putki lähtee",
        "poistuminen": ["Tilaaja perui tilauksen.", T + "muut poistumisehdot"],
        "mittarit": [T + "mittari"],
        "custobar": [T + "aloitusehto", T + "viestit ja odotukset"],
        "viestit": [],
    }
    for i in range(1, maara + 1):
        putki["viestit"].append({
            "id": f"{pid}-{i}", "ajoitus": T + ("Heti" if i == 1 else f"X päivää viestin {i - 1} jälkeen"),
            "aiherivi": T + "30–50 merkkiä", "preheader": T + "80–100 merkkiä, täydentää aiheriviä",
            "ylaotsikko": T + "yläotsikko", "otsikko": T + "otsikko",
            "ingressi": T + "tärkein asia ensin, **lihavointi** sallittu",
            "kuva": "", "kuva_alt": "",
            "kappaleet": [T + "2–3 virkettä"],
            "lista_otsikko": "", "lista": [],
            "hyoty": "", "cta_teksti": T + "verbi + hyöty", "cta_url": T + "https://...",
            "ps": T + "P.S.-rivi",
        })
    polku = JUURI / "putket" / f"{numero}-{pid}.json"
    polku.write_text(json.dumps(putki, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Luotu {polku.relative_to(JUURI)} – täytä TÄYTÄ-kohdat ja aja: python3 tyokalut/rakenna.py {pid}")


if __name__ == "__main__":
    main()
