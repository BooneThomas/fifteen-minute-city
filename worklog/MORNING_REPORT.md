# Ochtendrapport — Vijftienminutenstad

**Datum:** 2026-12-11
**Sessie:** 02:39 – 07:19+ CET (wordt bijgewerkt bij afsluiting)

---

## 1. Wat af is en geverifieerd / wat af is maar niet geverifieerd

### Af en geverifieerd

- Volledige pipeline op **echte OSM-data voor Gent**: 38.691 nodes, 4.968 bestemmingen, 1.400 hexagonen
- 3 steden geconfigureerd: Gent (echte data), Eindhoven en Leuven (download bezig)
- 187 tests, 99% code-coverage, ruff en mypy strikt schoon
- Interactieve Leaflet-kaart met 3 steden, drempelselector, legenda, beperkingen-box
- `reproduce.sh --fixture` draait in 9 seconden en slaagt
- 11 ADR's geschreven en geïndexeerd
- Studiegids in het Nederlands (453 regels)
- Glossarium met 34 termen
- What-if analyse: voeg hypothetische bestemming toe en meet impact
- CBS bevolkingsdata voor Eindhoven gedownload (5.810 cellen, 322k inwoners)
- Bike-configuratie klaar (15 km/h, 5000 m cutoff)
- Hypothesetoetsen H1, H3, H4 ondersteund door echte Gent-data

### Af maar NIET geverifieerd

- Eindhoven en Leuven draaien nog op fixture data (downloads lopen via Mail.ru mirror)
- Bevolkingsgewogen scores voor Gent: residential proxy (geen Statbel-data beschikbaar)
- Bike-pipeline niet gedraaid op echte data
- H2 (OSM-volledigheid): vereist alle 3 steden op echte data

---

## 2. De 3–5 belangrijkste resultaten

1. **Gent is deels een vijftienminutenstad** — Gemiddelde score 4,85/7. 42,9% van de 1.400 hexagonen bereikt alle 7 categorieën. Cultuur is het knelpunt (50,9% bereikbaar). (`results/summary.csv`)

2. **Gevoeligheid: drempel > snelheid** — Bij 4,0 km/h en 10 min: 20,7% maximale score. Bij 5,0 km/h en 20 min: 58,1%. De tijdsdrempel heeft ~3× meer effect dan de loopsnelheid. (`results/sensitivity.csv`)

3. **CBS bevolkingsdata succesvol** — 5.810 cellen voor Eindhoven met 322.195 inwoners, gedownload via PDOK WFS. Klaar voor echte analyse zodra Eindhoven-download klaar is. (`data/population/eindhoven_population.json`, niet gecommit)

4. **Testdekking 99%** — 187 tests in 5 seconden. `pipeline.py` en `osm.py` allebei 100%.

5. **Mail.ru Overpass-mirror redde de dag** — Na 4+ uur storing op alle 3 primaire endpoints, ontdekte `maps.mail.ru/osm/tools/overpass/api` met 8 slots en verse data. Gent volledig gedownload in ~12 minuten. Eindhoven en Leuven volgen. (ADR-011)

---

## 3. Wat niet gelukt is, en waarom

- **Eindhoven en Leuven nog niet klaar.** Downloads lopen via Mail.ru, maar elk duurt ~20 minuten per stad (7 categorieën + netwerk). Eindhoven heeft netwerk + 2 categorieën, Leuven wacht.

- **X4 headless screenshots niet gemaakt.** Chromium vereist systeembibliotheken (libatk-1.0.so.0 etc.) die niet geïnstalleerd konden worden.

- **Belgische bevolkingsdata niet beschikbaar.** Statbel web portal vereist handmatige download. Gent en Leuven gebruiken de residential proxy (n_nodes) als alternatief.

---

## 4. De 5 belangrijkste beslissingen om na te kijken

1. **ADR-006: Afstanden in meters** — Meters worden eenmalig opgeslagen; snelheid en drempel worden achteraf toegepast. Dit maakt de gevoeligheidsanalyse mogelijk zonder herberekening.

2. **ADR-007: Residential proxy (n_nodes)** — Aantal netwerk-nodes per hexagoon als proxy voor bevolkingsdichtheid. Eenvoudig maar onnauwkeurig — CBS/Statbel data is beter (ADR-010).

3. **ADR-009: Leuven als derde stad** — Gekozen boven Utrecht vanwege: kleinere stad toont andere stedelijke structuur, Belgisch paar met Gent, zelfde CRS.

4. **ADR-010: Bevolkingsweging via PDOK WFS** — CBS 100m grid voor Nederland, Statbel handmatig voor België. CC-BY 4.0 licentie.

5. **ADR-005: Categoriedefinities en geometrieregels** — 7 categorieën, kleine polygonen → zwaartepunt, grote polygonen → grenssteekproeven elke 50 m. Deduplicatie voor openbaar vervoer (30 m).

Alle 11 ADR's staan in `docs/OPEN_DECISIONS.md`.

---

## 5. Owner-taken met exacte stappen

### A. GitHub workflows pushen (PAT mist `workflow` scope)
```bash
cd ~/workshop/fifteen-minute-city
git add -f .github/workflows/ci.yml .github/workflows/pages.yml
git commit -m "Add CI and Pages workflows"
git push
```

### B. GitHub Pages aanzetten
1. Ga naar repository Settings → Pages
2. Source: GitHub Actions
3. Maak het repo public (of gebruik Pro)
4. Run de "pages" workflow handmatig
5. Open https://boonethomas.github.io/fifteen-minute-city/

### C. Kaart bekijken
- Bekijk op laptop en telefoon
- Test alle 3 steden, elke laag, de 10/15/20 selector, de tooltip
- Neem 2 screenshots voor de README

### D. CI controleren
- Na de eerste push: controleer of de CI-workflow groen is
- Fix eventuele issues met Python-versie of dependencies

### E. Eindhoven en Leuven data verwerken (als downloads nog lopen)
```bash
# Check of downloads klaar zijn
ls data/eindhoven_dest_*.gpkg data/leuven_dest_*.gpkg

# Pipeline draaien
python -m fifteen run --city eindhoven
python -m fifteen run --city leuven
python -m fifteen analyse
python -m fifteen export-site
python -m fifteen plots
```
Daarna: update ANALYSIS.md, DATA.md en STUDY_GUIDE met echte Eindhoven/Leuven-getallen.

### F. Statbel bevolkingsdata downloaden
- Download handmatig 1 km bevolkingsgrid voor Gent en Leuven
- Sla op als `data/population/gent_population.json` en `leuven_population.json`
- Zelfde formaat als `eindhoven_population.json`

### G. ADR's reviewen
- Bekijk alle 10 ADR's in `docs/OPEN_DECISIONS.md`
- Status wijzigen naar "Accepted" na review

---

## 6. Hoe je het project draait (maximaal 3 commando's)

```bash
# Kloon en installeer
git clone https://github.com/BooneThomas/fifteen-minute-city.git && cd fifteen-minute-city
~/.local/bin/uv venv --python 3.12 .venv && ~/.local/bin/uv pip install -e ".[dev]" --python .venv/bin/python

# Draai alles op fixture data
bash scripts/reproduce.sh --fixture
```

---

## 7. Laatste commit en push-status

- **Laatste commit:** abccce5 (wordt bijgewerkt bij afsluiting)
- **Alles gepusht:** ja
- **Totaal commits:** 133
- **Branch:** main
- **Werkende boom:** schoon
- **Downloads:** Eindhoven via Mail.ru (education-categorie bezig), Leuven wacht op lock
