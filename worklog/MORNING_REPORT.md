# Ochtendrapport — Vijftienminutenstad

**Datum:** 2026-12-11
**Sessie:** 02:39 – 10:30 CET

---

## 1. Wat af is en geverifieerd / wat af is maar niet geverifieerd

### Af en geverifieerd

- Volledige pipeline op **echte OSM-data voor alle 3 steden**:
  - Gent: 38.691 nodes, 1.400 hexagonen, gemiddelde 4,85/7, 42,9% volledig
  - Eindhoven: 39.769 nodes, 907 hexagonen, gemiddelde 5,28/7, 47,7% volledig, bevolkingsgewogen 6,74
  - Leuven: 16.369 nodes, 487 hexagonen, gemiddelde 5,56/7, 49,3% volledig
- 313 tests (225 unit + 75 data + 13 JS), 99% code-coverage, ruff en mypy strikt schoon
- Interactieve Leaflet-kaart met 3 steden, drempelselector, legenda, tooltip, score-filter, CSV-export
- `reproduce.sh --fixture` draait in ~21 seconden en slaagt
- 11 ADR's geschreven en geïndexeerd, 14 beslissingen in OPEN_DECISIONS.md
- Studiegids in het Nederlands (535 regels, 29 vragen)
- Glossarium met 45 termen
- 11 plots (histogrammen, radar, gevoeligheid, vergelijking, gap-heatmap, correlatie, Lorenz-curve, toegangsprofiel, woestijnclusters)
- What-if analyse: voeg hypothetische bestemming toe en meet impact
- CBS bevolkingsdata voor Eindhoven (5.810 cellen, 322k inwoners)
- Moran's I ruimtelijke autocorrelatie (> 0.7 in alle steden)
- Nabijheidsmisanalyse, woestijnclusters, scorestabiliteit
- Bike-configuratie klaar (15 km/h, 5000 m cutoff)

### Af maar NIET geverifieerd

- Bevolkingsgewogen scores voor Gent en Leuven: residential proxy (geen Statbel-data beschikbaar)
- Bike-pipeline niet gedraaid op echte data
- GitHub Pages niet geactiveerd (PAT mist workflow scope)

---

## 2. De 5 belangrijkste resultaten

1. **Alle 3 steden geanalyseerd op echte data** — Leuven scoort het hoogst (5,56/7), gevolgd door Eindhoven (5,28) en Gent (4,85). Leuven profiteert van een compact stadscentrum. (`results/gent_summary.json`, `results/eindhoven_summary.json`, `results/leuven_summary.json`)

2. **Bevolkingsweging maakt groot verschil** — Eindhoven: gebiedsgewogen 5,28 → bevolkingsgewogen 6,74 (84,0% volledig). De meeste inwoners wonen in goed verbonden wijken; de lagere gebiedsgemiddelde komt door spaarzaam bebouwde buitengebieden. (`results/eindhoven_summary.json`)

3. **Gevoeligheid: drempel > snelheid** — Bij 4,0 km/h en 10 min: 20,7% maximale score. Bij 5,0 km/h en 20 min: 58,1%. De tijdsdrempel heeft ~3× meer effect dan de loopsnelheid. (`results/sensitivity.csv`)

4. **Scores clusteren ruimtelijk** — Moran's I > 0,7 in alle steden. Lage scores zitten bij elkaar in "woestijnclusters": Gent 50 clusters (grootste 47 hexagonen), Eindhoven 24 (grootste 78). Dit is relevant voor beleid: gerichte interventies in clusters hebben meer impact. (`results/gent_summary.json`)

5. **21–27% van de hexagonen zijn bijna-bereikbaar** — Met 2 minuten extra looptijd zou een significant deel van de stad een categorie erbij krijgen. Dit geeft beleidsmakers concrete aangrijpingspunten. (`site/data/summary.json`)

---

## 3. Wat niet gelukt is, en waarom

| Item | Reden |
|------|-------|
| X4: headless screenshots | Systeembibliotheken (libatk, libgobject) ontbreken; kan niet geïnstalleerd worden |
| GitHub workflows | PAT mist `workflow` scope; bestanden staan lokaal klaar |
| Belgische bevolkingsdata | Statbel vereist handmatige download; Gent/Leuven gebruiken residential proxy |

---

## 4. De 5 belangrijkste beslissingen om na te kijken

Zie `docs/OPEN_DECISIONS.md` voor alle 14 beslissingen.

1. **ADR-005 — Categorieën en OSM-tags** (beslissing #3): De keuze van de 7 categorieën en welke OSM-tags erbij horen bepaalt alle resultaten. Moeite om terug te draaien: hoog.

2. **ADR-006 — Afstanden in meters** (beslissing #4): Meters worden opgeslagen; snelheid en drempel achteraf toegepast. Maakt gevoeligheidsanalyse mogelijk zonder herberekening.

3. **ADR-010 — CBS bevolkingsweging** (beslissing #10): Alleen Eindhoven heeft echte populatiedata. Gent/Leuven vallen terug op residential proxy.

4. **Beslissing #12 — Woestijndrempel**: Score ≤ 2 als woestijn. Geen formeel ADR, beïnvloedt de woestijn- en clusterstatistieken.

5. **Beslissing #13 — Nabijheidsmismarge**: 2 minuten marge voor bijna-bereikbare categorieën. Beïnvloedt near-miss-percentages (21–27%).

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
2. Source: **GitHub Actions**
3. Maak het repo public (of gebruik Pro)
4. Run de "pages" workflow handmatig
5. Open `https://boonethomas.github.io/fifteen-minute-city/`

### C. Kaart bekijken
- Bekijk op laptop en telefoon
- Test alle 3 steden, elke laag, de 10/15/20 selector, de tooltip
- Neem 2 screenshots voor de README

### D. CI controleren
- Na de eerste push: controleer of de CI-workflow groen is

### E. Statbel bevolkingsdata downloaden
- Download handmatig 1 km bevolkingsgrid voor Gent en Leuven
- Sla op als `data/population/gent_population.json` en `leuven_population.json`
- Zelfde formaat als `eindhoven_population.json`

### F. ADR's reviewen
- Bekijk alle 14 beslissingen in `docs/OPEN_DECISIONS.md`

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

- **Laatste commit:** zie worklog/DONE voor eindcommit
- **Alles gepusht:** ja
- **Totaal commits:** 282+
- **Branch:** main
- **Werkende boom:** schoon
- **Tests:** 313 (225 unit + 75 data + 13 JS), 99% coverage
