# Ochtendrapport — Vijftienminutenstad

**Datum:** 2026-12-11
**Sessie:** 02:39 – 07:19+ CET (wordt bijgewerkt bij afsluiting)

---

## 1. Wat af is en geverifieerd / wat af is maar niet geverifieerd

### Af en geverifieerd (fixture data)

- Volledige pipeline: download → routing → H3-hexagonen → scores → vergelijking
- 3 steden geconfigureerd: Gent, Eindhoven, Leuven
- 187 tests, 99% code-coverage, ruff en mypy strikt schoon
- Interactieve Leaflet-kaart met 3 steden, drempelselector, legenda, beperkingen-box
- `reproduce.sh --fixture` draait in 9 seconden en slaagt
- 10 ADR's geschreven en geïndexeerd
- Studiegids in het Nederlands (453 regels)
- Glossarium met 34 termen
- What-if analyse: voeg hypothetische bestemming toe en meet impact
- CBS bevolkingsdata voor Eindhoven gedownload (5.810 cellen, 322k inwoners)
- Bike-configuratie klaar (15 km/h, 5000 m cutoff)

### Af maar NIET geverifieerd

- Alles draait op **fixture data** (8 nodes, 7 edges, 5 hexagonen). Geen echte stadsdata.
- Bevolkingsgewogen scores zijn triviaal op fixture (geen overlap Gent-hexagonen met Eindhoven-grid)
- Bike-pipeline niet gedraaid (geen fietsnetwerk zonder Overpass)
- Hypothesetoetsen H1–H4: allemaal "niet toetsbaar" op fixture
- Buffer-analyse (0 vs 1500 m): niet mogelijk zonder stadsgrens

---

## 2. De 3–5 belangrijkste resultaten

1. **Alle 3 steden scoren 7/7 op fixture** — Gemiddelde score 7.00, 100% maximale score. Dit bevestigt dat de pipeline correct werkt, maar zegt niets over de echte steden. (`results/summary.csv`)

2. **Gevoeligheidsanalyse laat één gevoelig punt zien** — Bij 4.0 km/h en 10 minuten daalt de score naar 6.40 (40% maximaal). Onderwijs is de knelpuntcategorie met 9.00 minuten mediaan. (`results/sensitivity.csv`)

3. **CBS bevolkingsdata succesvol** — 5.810 cellen voor Eindhoven met 322.195 inwoners, gedownload via PDOK WFS. Klaar voor echte analyse zodra Overpass werkt. (`data/population/eindhoven_population.json`, niet gecommit)

4. **Testdekking 99%** — Van 82% naar 99% gebracht met gerichte tests voor edge cases, mocked downloads, integratietests en configuratievalidatie. 187 tests in 5 seconden. `pipeline.py` en `osm.py` allebei 100%.

5. **Overpass grotendeels onbereikbaar** — Alle 3 endpoints faalden het merendeel van de sessie (database-fouten op kumi/private.coffee, timeout op overpass-api.de). Om 06:15 CET herstelde overpass-api.de kort: de Gent-boundary werd gedownload, maar het netwerk-download faalde (3 pogingen). De download probeert nu kumi. We hebben al een Gent-netwerk uit de eerdere sessie (27.174 nodes).

---

## 3. Wat niet gelukt is, en waarom

- **Geen echte stadsdata.** Overpass API was onbereikbaar de hele sessie (02:39–05:00+ CET). Alle endpoints gaven database-fouten of timeouts. Dit is een externe storing buiten onze controle.

- **X4 headless screenshots niet gemaakt.** Chromium vereist systeembibliotheken (libatk-1.0.so.0 etc.) die niet geïnstalleerd konden worden (geen sudo-rechten). Op fixture data zijn screenshots ook niet zinvol.

- **Belgische bevolkingsdata niet beschikbaar.** Statbel web portal vereist handmatige download. Gent en Leuven gebruiken de residential proxy (n_nodes) als alternatief.

---

## 4. De 5 belangrijkste beslissingen om na te kijken

1. **ADR-006: Afstanden in meters** — Meters worden eenmalig opgeslagen; snelheid en drempel worden achteraf toegepast. Dit maakt de gevoeligheidsanalyse mogelijk zonder herberekening.

2. **ADR-007: Residential proxy (n_nodes)** — Aantal netwerk-nodes per hexagoon als proxy voor bevolkingsdichtheid. Eenvoudig maar onnauwkeurig — CBS/Statbel data is beter (ADR-010).

3. **ADR-009: Leuven als derde stad** — Gekozen boven Utrecht vanwege: kleinere stad toont andere stedelijke structuur, Belgisch paar met Gent, zelfde CRS.

4. **ADR-010: Bevolkingsweging via PDOK WFS** — CBS 100m grid voor Nederland, Statbel handmatig voor België. CC-BY 4.0 licentie.

5. **ADR-005: Categoriedefinities en geometrieregels** — 7 categorieën, kleine polygonen → zwaartepunt, grote polygonen → grenssteekproeven elke 50 m. Deduplicatie voor openbaar vervoer (30 m).

Alle 10 ADR's staan in `docs/OPEN_DECISIONS.md`.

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

### E. Echte data downloaden (wanneer Overpass werkt)
```bash
python -m fifteen download --city all
python -m fifteen run --city all
python -m fifteen analyse
python -m fifteen export-site
python -m fifteen plots
```
Daarna: update ANALYSIS.md, DATA.md, README resultaattabel, en STUDY_GUIDE getallen.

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

- **Laatste commit:** 65d33ef (wordt bijgewerkt bij afsluiting)
- **Alles gepusht:** ja
- **Totaal commits:** 120
- **Branch:** main
- **Werkende boom:** schoon
- **Overpass monitoring:** blijft draaien tot 11:30 CET; als Overpass herstelt wordt echte data gedownload
