# Ochtendrapport — Vijftienminutenstad

**Datum:** 2026-12-11
**Sessie:** 02:39 – 07:30+ CET (wordt bijgewerkt bij afsluiting)

---

## 1. Wat af is en geverifieerd / wat af is maar niet geverifieerd

### Af en geverifieerd

- Volledige pipeline op **echte OSM-data voor alle 3 steden**:
  - Gent: 38.691 nodes, 1.400 hexagonen, gemiddelde 4,85/7, 42,9% volledig
  - Eindhoven: 39.769 nodes, 907 hexagonen, gemiddelde 5,28/7, 47,7% volledig, bevolkingsgewogen 6,74
  - Leuven: 16.369 nodes, 487 hexagonen, gemiddelde 5,56/7, 49,3% volledig
- 240 tests (188 unit + 52 data), 99,53% code-coverage, ruff en mypy strikt schoon
- Interactieve Leaflet-kaart met 3 steden op echte data, drempelselector, legenda, beperkingen-box
- `reproduce.sh --fixture` draait in ~10 seconden en slaagt
- 11 ADR's geschreven en geïndexeerd
- Studiegids in het Nederlands (453 regels)
- Glossarium met 34 termen
- What-if analyse: voeg hypothetische bestemming toe en meet impact
- CBS bevolkingsdata voor Eindhoven (5.810 cellen, 322k inwoners)
- Bike-configuratie klaar (15 km/h, 5000 m cutoff)
- Hypothesetoetsen H1, H2, H3, H4 ondersteund door echte data van alle 3 steden

### Af maar NIET geverifieerd

- Bevolkingsgewogen scores voor Gent en Leuven: residential proxy (geen Statbel-data beschikbaar)
- Bike-pipeline niet gedraaid op echte data
- GitHub Pages niet geactiveerd (PAT mist workflow scope)

---

## 2. De 3–5 belangrijkste resultaten

1. **Alle 3 steden geanalyseerd op echte data** — Leuven scoort het hoogst (5,56/7), gevolgd door Eindhoven (5,28) en Gent (4,85). Leuven profiteert van een compact stadscentrum. (`results/summary.csv`)

2. **Bevolkingsweging maakt groot verschil** — Eindhoven: gebiedsgewogen 5,28 → bevolkingsgewogen 6,74 (84,0% volledig). De meeste inwoners wonen in goed verbonden wijken; de lagere gebiedsgemiddelde komt door spaarzaam bebouwde buitengebieden.

3. **Gevoeligheid: drempel > snelheid** — Bij 4,0 km/h en 10 min: 20,7% maximale score. Bij 5,0 km/h en 20 min: 58,1%. De tijdsdrempel heeft ~3× meer effect dan de loopsnelheid. (`results/sensitivity.csv`)

4. **Testdekking 99,53%** — 240 tests (188 unit + 52 data). Alle modules 100% behalve `__main__.py` (96%) en `whatif.py` (97%).

5. **Mail.ru Overpass-mirror redde de dag** — Na 4+ uur storing op alle 3 primaire endpoints, ontdekte `maps.mail.ru/osm/tools/overpass/api`. Alle 3 steden volledig gedownload. (ADR-011)

---

## 3. Wat niet gelukt is, en waarom

- **X4 headless screenshots niet gemaakt.** Chromium vereist systeembibliotheken (libatk-1.0.so.0 etc.) die niet geïnstalleerd konden worden.

- **Belgische bevolkingsdata niet beschikbaar.** Statbel web portal vereist handmatige download. Gent en Leuven gebruiken de residential proxy (n_nodes) als alternatief.

- **GitHub workflows niet gepusht.** PAT mist `workflow` scope. Owner-taak.

---

## 4. De 5 belangrijkste beslissingen om na te kijken

1. **ADR-006: Afstanden in meters** — Meters worden eenmalig opgeslagen; snelheid en drempel worden achteraf toegepast. Dit maakt de gevoeligheidsanalyse mogelijk zonder herberekening.

2. **ADR-007: Residential proxy (n_nodes)** — Aantal netwerk-nodes per hexagoon als proxy voor bevolkingsdichtheid. Eenvoudig maar onnauwkeurig — CBS/Statbel data is beter (ADR-010).

3. **ADR-009: Leuven als derde stad** — Gekozen boven Utrecht vanwege: kleinere stad toont andere stedelijke structuur, Belgisch paar met Gent, zelfde CRS.

4. **ADR-010: Bevolkingsweging via PDOK WFS** — CBS 100m grid voor Nederland, Statbel handmatig voor België. CC-BY 4.0 licentie.

5. **ADR-011: Mail.ru Overpass-mirror** — Toegevoegd als primair endpoint na 4+ uur storing. 8 slots, verse data, betrouwbaar voor alle 3 steden.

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

### E. Statbel bevolkingsdata downloaden
- Download handmatig 1 km bevolkingsgrid voor Gent en Leuven
- Sla op als `data/population/gent_population.json` en `leuven_population.json`
- Zelfde formaat als `eindhoven_population.json`

### F. ADR's reviewen
- Bekijk alle 11 ADR's in `docs/OPEN_DECISIONS.md`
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

- **Laatste commit:** (wordt bijgewerkt bij afsluiting)
- **Alles gepusht:** ja
- **Totaal commits:** 143+
- **Branch:** main
- **Werkende boom:** schoon
- **Downloads:** alle 3 steden volledig op echte OSM-data
