# Studiegids — Vijftienminutenstad: Gent, Eindhoven en Leuven

---

## 1. Pitch

### 30 seconden

"Ik heb een open analyse gebouwd die meet hoe goed je in Gent, Eindhoven en Leuven binnen 15 minuten
lopen bij je dagelijkse voorzieningen kunt komen — supermarkt, huisarts, school, park, openbaar
vervoer, cultuur en sport. Het gebruikt echte looproutes uit OpenStreetMap, niet hemelsbrede
afstanden, en toont alles op een interactieve kaart. De hele pipeline is reproduceerbaar met één
commando."

### 2 minuten

"De vijftienminutenstad is een stedenbouwkundig idee: alles wat je dagelijks nodig hebt moet binnen
15 minuten lopen bereikbaar zijn. Veel steden claimen dit, maar meten het zelden.

Mijn project meet het voor drie middelgrote Europese steden: Gent, waar ik gestudeerd heb,
Eindhoven, waar ik mijn master doe, en Leuven als derde Belgische stad om de generaliseerbaarheid
van de pipeline te tonen. Ik gebruik alleen open data van OpenStreetMap.

De pipeline werkt zo: download het loopnetwerk en alle bestemmingen per categorie, bereken met
Dijkstra's algoritme de kortste loopafstand van elk straatpunt naar de dichtstbijzijnde bestemming,
groepeer in zeshoeken (H3-hexagonen van circa 0,1 km²), en tel per zeshoek hoeveel van de 7
categorieën binnen de drempel bereikbaar zijn. Dat geeft een score van 0 tot 7.

Ik vergelijk de drie steden en doe een gevoeligheidsanalyse: wat verandert er als je de loopsnelheid
of de tijdsdrempel aanpast? De resultaten staan op een statische Leaflet-kaart op GitHub Pages, met
een zijbalk die de beperkingen altijd laat zien."

---

## 2. Eén hexagoon van OSM-tag tot score

We volgen node 2 in de fixture-graaf (coördinaten: lat 51.0500, lon 3.7211).

### Stap 1: Het loopnetwerk

Node 2 is verbonden met node 1 (80 m) en node 3 (160 m). In het echte project komt dit netwerk
uit OpenStreetMap — wegen met tag `highway=footway`, `highway=residential`, enzovoort.

### Stap 2: Bestemmingen zoeken

In de fixture staan bestemmingen op deze nodes:

| Categorie | Node | OSM-tags (echt project) |
|---|---|---|
| groceries | 2 | `shop=supermarket`, `shop=convenience` |
| healthcare | 4 | `amenity=pharmacy`, `amenity=doctors` |
| education | 6 | `amenity=school`, `amenity=kindergarten` |
| green_space | 1 | `leisure=park`, `leisure=garden` |
| public_transport | 3, 5 | `highway=bus_stop`, `railway=tram_stop` |
| culture | 8 | `amenity=library`, `amenity=theatre` |
| sport | 7 | `leisure=sports_centre`, `leisure=pitch` |

### Stap 3: Dijkstra — kortste afstand

Vanuit node 2, de kortste afstand naar elke bestemming:

| Categorie | Dichtsbijzijnde node | Afstand (m) | Minuten (4,8 km/h) |
|---|---|---|---|
| groceries | 2 (zelf) | 0 | 0,0 |
| healthcare | 4 (via 3) | 400 | 5,0 |
| education | 6 (via 1→5) | 360 | 4,5 |
| green_space | 1 | 80 | 1,0 |
| public_transport | 3 | 160 | 2,0 |
| culture | 8 (via 3→7) | 520 | 6,5 |
| sport | 7 (via 3) | 360 | 4,5 |

Berekening: `minuten = afstand_m / (4,8 × 1000 / 60) = afstand_m / 80`.

### Stap 4: H3-toewijzing

Node 2 krijgt een H3-cel op resolutie 9 via `h3.latlng_to_cell(51.0500, 3.7211, 9)`.
Meerdere nodes kunnen in dezelfde cel vallen; dan nemen we de mediaan van de afstanden.

### Stap 5: Score

Alle 7 categorieën zijn binnen 15 minuten bereikbaar → **score = 7/7**.

Bron: `results/summary.csv`. In het echte project: Gent 4,85, Eindhoven 5,28, Leuven 5,56.

---

## 3. ADR-tabel

| # | Probleem | Gekozen | Afgewezen | Zou ik anders kiezen als... |
|---|---|---|---|---|
| 1 | Taal en stack | Python 3.12, exacte pins | Python 3.9 | ...het project op oudere servers moest draaien |
| 2 | Teststrategie | 4 lagen (unit, fixture, interface, data) | Alleen unittests | ...het project kleiner was, dan waren 2 lagen genoeg |
| 3 | CRS en studiegebied | UTM 31N (EPSG:32631), WGS84 voor I/O | LAEA Europa (EPSG:3035) | ...de steden in verschillende UTM-zones lagen |
| 4 | Rapportagegebied | Hele gemeente + residentieel gewicht | Alleen woonhexagonen | ...ik betrouwbare bevolkingsdata had |
| 5 | Categorieën en geometrie | 7 categorieën, grote polygonen → randpunten | Minder categorieën, alles centroïden | ...de OSM-data vollediger was |
| 6 | Afstanden in meters | Meters opslaan, snelheid later toepassen | Minuten opslaan bij één snelheid | ...er maar één scenario was (geen gevoeligheidsanalyse) |
| 7 | Residentiële proxy | n_nodes per hexagoon | Bevolkingsrasters downloaden | ...er een open, gratis, uniforme bron voor BE en NL was |
| 8 | Statische site | Vendored Leaflet, geen framework | React + Mapbox GL | ...de kaart interactieve filtering nodig had |
| 9 | Derde stad: Leuven | Config-only toevoeging | Utrecht (tweede NL-stad) | ...ik meer diversiteit in landentypes wilde |
| 10 | Bevolkingsdata | CBS 100 m via PDOK WFS (NL); Statbel handmatig (BE) | Eurostat GEOSTAT 1 km | ...Statbel programmatisch bereikbaar was |

Bron: `docs/decisions/ADR-001` t/m `ADR-010`.

---

## 4. 20 interviewvragen met antwoorden

### Methode

**1. Wat is een vijftienminutenstad?**
"Een stad waar je binnen 15 minuten lopen bij je dagelijkse voorzieningen kunt komen: supermarkt,
huisarts, school, park, OV, cultuur en sport. Mijn project meet dit voor Gent, Eindhoven en Leuven."

**2. Waarom netwerkafstand en niet hemelsbrede afstand?**
"Hemelsbreed negeert gebouwen, water en snelwegen. Netwerkafstand volgt de echte straten. In de
praktijk kan het verschil groot zijn — een rivier kan een bestemming op 200 m hemelsbreed
onbereikbaar maken via het loopnetwerk."

**3. Hoe werkt multi-source Dijkstra?**
"Je start Dijkstra's algoritme niet vanuit één punt, maar vanuit alle bestemmingen van een
categorie tegelijk. Het algoritme geeft dan voor elk knooppunt de afstand tot de dichtstbijzijnde
bestemming. Zie `src/fifteen/access.py`, de functie `nearest_distance_m()`."

**4. Waarom sla je afstanden op in meters en niet in minuten?**
"Omdat ik dan de gevoeligheidsanalyse kan doen zonder opnieuw te routeren. Meters zijn vast;
loopsnelheid en drempel pas ik later toe. Zie ADR-006."

**5. Wat is de cutoff van 2000 m?**
"Dijkstra stopt met zoeken na 2000 meter. Dat is 25 minuten bij 4,8 km/h — ruim boven de
15-minutendrempel. Alles daarbuiten krijgt afstand oneindig."

### Data

**6. Waar komt de data vandaan?**
"OpenStreetMap, via de Overpass API en de osmnx-library. Licentie: ODbL 1.0, attributie vereist."

**7. Hoe betrouwbaar is OSM-data?**
"OSM is crowd-sourced. De volledigheid verschilt per land en per categorie. Als een supermarkt
niet in OSM staat, lijkt het alsof er geen supermarkt is. Dat is een belangrijke beperking."

**8. Wat is de 1500 m buffer rond de stadsgrens?**
"Bestemmingen net buiten de gemeente kunnen dichterbij zijn dan de dichtstbijzijnde binnen de
grens. De buffer vangt dit randeffect op. Zonder buffer daalt de score langs de stadsrand. Zie
ADR-003."

### Hexagonen

**9. Waarom zeshoeken en geen vierkanten of wijken?**
"Zeshoeken (H3) hebben gelijkmatige buren — elke cel heeft 6 buren op dezelfde afstand. Bij
vierkanten hebben hoekburen een andere afstand. Wijken zijn ongelijk van grootte. Op resolutie 9
is elke hexagoon circa 0,1 km², fijn genoeg voor stadsanalyse."

**10. Waarom de mediaan en niet het gemiddelde per hexagoon?**
"De mediaan is robuust tegen uitschieters. Als één knooppunt aan de rand van een hexagoon ver
van een bestemming ligt, trekt dat het gemiddelde omhoog maar de mediaan nauwelijks."

**11. Wat betekent een score van 5?**
"Dat je vanuit die hexagoon bij 5 van de 7 categorieën binnen 15 minuten kunt komen. Twee
categorieën zijn niet bereikbaar binnen de drempel."

### Resultaten

**12. Wat is het hoofdresultaat?**
"Gent: gemiddelde score 4,85/7, 42,9% van 1.400 hexagonen bereikt alle 7 categorieën.
Eindhoven: gemiddelde 5,28/7, 47,7% van 907 hexagonen. Met bevolkingsweging (CBS) stijgt
Eindhoven naar 6,74 (84% bereikt alles). Leuven: gemiddelde 5,56/7, 49,3% van 487 hexagonen —
het compactst en het best scorend van de drie. Bron: `results/summary.csv`."

**13. Welke categorie is het moeilijkst bereikbaar?**
"In Gent is cultuur het moeilijkst (50,9% bereikbaar, mediaan 10,8 min). In Eindhoven
is gezondheidszorg het knelpunt (57,4% bereikbaar, mediaan 10,6 min). In Leuven is
boodschappen het knelpunt (67,4% bereikbaar, mediaan 9,6 min), gevolgd door cultuur (70,4%).
Alle drie de steden scoren het best op OV (≥87%) en sport (≥85%). Bron: `results/category_access.csv`."

**14. Wat toont de gevoeligheidsanalyse?**
"Bij 4,0 km/h en 10 minuten bereikt slechts 20,7% van de hexagonen alle categorieën. Bij
5,0 km/h en 20 minuten is dat 58,1%. De tijdsdrempel heeft meer effect dan de loopsnelheid.
Bron: `results/sensitivity.csv`."

**15. Welke vergelijking zou je niet vertrouwen?**
"Een directe vergelijking van een specifieke categorie tussen Gent en Eindhoven, als de
OSM-volledigheid verschilt. Bijvoorbeeld: als Nederland meer sportfaciliteiten mapt dan België,
lijkt Eindhoven beter voor sport, terwijl het verschil in de data zit."

### Technisch

**16. Hoe zorg je voor reproduceerbaarheid?**
"Eén commando: `bash scripts/reproduce.sh --fixture`. Dat maakt de venv, installeert pinned
dependencies, draait tests, pipeline, analyse en site-export. Exact dezelfde output."

**17. Waarom is Leaflet vendored?**
"Geen CDN-afhankelijkheid. De kaart werkt zonder internet na de eerste keer laden. Geen risico
op een CDN die offline gaat of een versie verwijdert. Zie ADR-008."

**18. Hoe zou je een derde stad toevoegen?**
"Voeg een entry toe in `config/cities.yaml` met de OSM-query en CRS. Draai `download`, `run`,
`analyse`, `export-site`. De code hoeft niet te veranderen."

### Reflectie

**19. Wat is de belangrijkste beperking?**
"We meten alleen de afstand tot de dichtstbijzijnde bestemming, niet de kwaliteit, capaciteit
of openingstijden. Een hexagoon met score 7 kan een slechte buurt zijn als de voorzieningen
er slecht zijn."

**20. Wat zegt de Gini-coëfficiënt over de steden?**
"De Gini meet ongelijkheid van scores (0 = gelijk, 1 = maximaal ongelijk).
Leuven is het meest gelijk (0,168), Eindhoven zit in het midden (0,214) en Gent
is het minst gelijk (0,262). Dit volgt de grootte: hoe groter de gemeente, hoe
meer perifere hexagonen met lage scores. Dit bewijst dat de keuze van het
rapportagegebied (ADR-004) net zo belangrijk is als de infrastructuur."

**21. Wat is de "desert share" en wat zegt het?**
"De desert share is het percentage hexagonen met een score van 2 of lager — gebieden waar
inwoners hooguit 2 van de 7 categorieën te voet kunnen bereiken. Leuven heeft het kleinste
woestijnaandeel (8,8%), Eindhoven zit op 15,0% en Gent op 19,7%. In Gent en Eindhoven
kan de slechtst bediende 10% (P10) slechts 1 categorie bereiken. Dit is een
beleidsrelevante maat: het identificeert waar prioritair geïnvesteerd moet worden."

**22. Wat zegt de gap-analyse? Welke beleidsaanbeveling zou je doen?**
"De gap-analyse telt per stad hoeveel hexagonen een categorie missen. In Gent is cultuur
het grootste gat (687 hexagonen), in Eindhoven gezondheidszorg (386), in Leuven
boodschappen (159). Dit is beleidsrelevant: als je één faciliteit wilt toevoegen met
maximaal effect, begin dan met de categorie met de hoogste gap-telling. Cultuur is een
top-3-gat in alle drie de steden."

**23. Wat is het centrum-periferie-verschil en wat zegt het?**
"Ik gebruik knooppuntdichtheid als proxy voor centraliteit. De 'inner' hexagonen
(dichtste helft) scoren gemiddeld 6,09 in Gent en 6,46 in Leuven. De 'outer'
hexagonen scoren 3,61 in Gent en 4,65 in Leuven. Gent heeft het steilste verloop
(2,48 punten verschil), Leuven het kleinste (1,81) — consistent met de Gini-coëfficiënt.
Dit bevestigt dat de ongelijkheid komt door de rand van de stad, niet door het centrum."

**24. Hoe werkt het scorefilter op de kaart?**
"De kaart heeft twee schuifbalken waarmee je hexagonen kunt filteren op score. Zo kun je
alleen de 'woestijn'-hexagonen tonen (score 0–2) of juist de volledig bediende gebieden
(score 7). De export-knop download alleen de zichtbare hexagonen als CSV."

**25. Hoe identificeer je de prioriteitsgebieden voor nieuwe voorzieningen?**
"Het commando `python -m fifteen priorities --city gent` rangschikt hexagonen op stijgende score
en dalend aantal ontbrekende categorieën. Zo zie je welke buurten het slechtst bediend zijn en
welke categorieën daar ontbreken — handig voor beleidsmakers die willen investeren waar het het
hardst nodig is."

**26. Wat betekent Moran's I en waarom is het relevant?**
"Moran's I meet ruimtelijke autocorrelatie: of nabijgelegen hexagonen vergelijkbare
scores hebben. Een waarde boven 0,7 (alle drie de steden) betekent dat lage scores
bij elkaar clusteren — de slechtst bereikbare buurten vormen aaneengesloten zones.
Dat is relevant voor beleid: gerichte investeringen in specifieke wijken zijn
effectiever dan stedsbrede maatregelen."

**27. Wat zijn woestijnclusters en wat zeggen ze over beleid?**
"Woestijnclusters zijn aaneengesloten groepen hexagonen met een score ≤ 2, gevonden via H3-buurrelaties.
Eindhoven heeft het grootste cluster (78 hex), een geconcentreerde zone in de buitenwijken. Daar heeft
één nieuw zorgpunt de meeste impact. Gent heeft 50 kleinere clusters — daar moet je op meerdere plekken
investeren. Leuven heeft maar 10 kleine clusters."

**28. Hoe robuust zijn de resultaten?**
"Drie kwart van de hexagonen houdt dezelfde score als de drempel ±1 minuut verandert (14–16 min).
De gevoeligheidsanalyse laat zien dat de tijdsdrempel ~3× meer effect heeft dan loopsnelheid.
Dat bevestigt dat de keuze van 15 minuten redelijk is, maar niet arbitrair — bij 10 of 20 min
verschuiven de woestijngebieden aanzienlijk."

**29. Wat zou je anders doen met meer tijd?**
"De CBS-bevolkingsdata is er voor Eindhoven, maar voor de Belgische steden ontbreekt het nog (Statbel vereist handmatige download). Een fietsnetwerk toevoegen
(optionele fase X2). En de buffer-analyse uitvoeren met echte stadsgrenzen."

---

## 5. Zwakke punten — eerlijk benoemen

| Zwak punt | Hoe het te zeggen |
|---|---|
| Geen bevolkingsdata voor BE | "Voor Gent en Leuven ontbreekt bevolkingsdata. We gebruiken het aantal knooppunten als proxy. Voor Eindhoven is er CBS-data (100 m-raster, 236.000 inwoners)." |
| Beperkte bevolkingsdata | "Voor Eindhoven heb ik CBS-data (100 m-raster, 236.000 inwoners in de analyse-hexagonen). Voor Gent en Leuven gebruik ik het aantal knooppunten als proxy omdat Statbel handmatig gedownload moet worden." |
| OSM-volledigheid | "OpenStreetMap is niet compleet. Een missende bestemming ziet eruit als een echt gat. Ik benoem dit expliciet op de kaart en in de analyse." |
| Eén loopsnelheid | "4,8 km/h is een gemiddelde. Ouderen, kinderen en mensen met een beperking lopen langzamer. De gevoeligheidsanalyse test 4,0 en 5,0 km/h." |
| Geen hoogteverschil | "Het model neemt vlak terrein aan. In Gent en Leuven zijn er heuvels; in Eindhoven is het vlak. Dat beïnvloedt de werkelijke looptijd." |

---

## 6. Cijfers om te kennen

| Wat | Waarde | Bron |
|---|---|---|
| Categorieën | 7 | `config/categories.yaml` |
| Loopsnelheid | 4,8 km/h (80 m/min) | `config/parameters.yaml` |
| Tijdsdrempel | 15 minuten | `config/parameters.yaml` |
| H3-resolutie | 9 (~0,1 km²) | `config/parameters.yaml` |
| Dijkstra-cutoff | 2000 m | `config/parameters.yaml` |
| Buffer | 1500 m | `config/cities.yaml` |
| Hexagonen Gent | 1.400 | `results/summary.csv` |
| Hexagonen Eindhoven | 907 | `results/summary.csv` |
| Hexagonen Leuven | 487 | `results/summary.csv` |
| Nodes Gent | 38.691 | `results/snapshot.json` |
| Nodes Eindhoven | 39.769 | `results/snapshot.json` |
| Nodes Leuven | 16.369 | `results/snapshot.json` |
| Mean score Gent | 4,85 | `results/summary.csv` |
| Mean score Eindhoven | 5,28 (bevolkingsgewogen 6,74) | `results/summary.csv` |
| Mean score Leuven | 5,56 | `results/summary.csv` |
| Share full score Gent | 42,9% | `results/summary.csv` |
| Share full score Eindhoven | 47,7% (bevolkingsgewogen 84,0%) | `results/summary.csv` |
| Share full score Leuven | 49,3% | `results/summary.csv` |
| Gevoeligheid: 4,0 km/h × 10 min | mean 3,57, full 20,7% | `results/sensitivity.csv` |
| Mediaan cultuur Gent | 10,8 min | `results/category_access.csv` |
| Mediaan OV Leuven | 4,0 min | `results/category_access.csv` |
| Correlatie dichtheid-bereikbaarheid | r = 0,86 | `docs/ANALYSIS.md` §4.3 |
| Gini-coëfficiënt Gent / Eindhoven / Leuven | 0,262 / 0,214 / 0,168 | `results/summary.csv` |
| Desert share Gent / Eindhoven / Leuven | 19,7% / 15,0% / 8,8% | `results/summary.csv` |
| Centrum-periferie Gent | 6,09 vs 3,61 (verschil 2,48) | `results/summary.csv` |
| Centrum-periferie Eindhoven | 6,48 vs 4,04 (verschil 2,44) | `results/summary.csv` |
| Centrum-periferie Leuven | 6,46 vs 4,65 (verschil 1,81) | `results/summary.csv` |
| Walkability index Gent / Eindhoven / Leuven | 72,9 / 78,3 / 82,9 | `results/summary.csv` |
| Moran's I Gent / Eindhoven / Leuven | 0,740 / 0,703 / 0,720 | `results/summary.csv` |
| Desert clusters Gent / Eindhoven / Leuven | 50 / 24 / 10 | `python -m fifteen stats` |
| Grootste cluster Eindhoven | 78 hexagons | `python -m fifteen stats` |
| Score stability (±1 min) | 75,7% / 76,0% / 72,1% | `python -m fifteen stats` |
| Tests | 313 (225 unit + 75 data + 13 JS, 99% coverage) | `pytest -q` |

---

## 7. Demo-script voor de kaart

| Stap | Actie | Verwacht resultaat | Wat je zegt |
|---|---|---|---|
| 1 | Open de kaart (localhost:8000 of GitHub Pages) | Zeshoeken over Gent, gekleurd op score | "Dit zijn de H3-hexagonen. Groen is score 7 — alle categorieën bereikbaar." |
| 2 | Klik op een hexagoon | Pop-up met score en per-categorie minuten | "Hier zie je per categorie hoeveel minuten het kost. Het vinkje betekent: binnen de drempel." |
| 3 | Verander Layer naar "Minutes to Groceries" | Kleuren veranderen van score naar minuten | "Nu zie je de looptijd tot de dichtstbijzijnde supermarkt. Groen is kort, rood is ver." |
| 4 | Verander Threshold van 15 naar 10 min | Hexagonen worden opnieuw gekleurd | "De kaart herberekent in de browser: minuten staan al in de data, we tellen alleen opnieuw hoeveel categorieën onder de nieuwe drempel vallen." |
| 5 | Klik op Eindhoven | Kaart verschuift naar Eindhoven | "Hier is dezelfde analyse voor Eindhoven. Je ziet meer groen dan in Gent: gemiddelde 5,28 versus 4,85. Met bevolkingsweging wordt het 6,74 — de meeste inwoners wonen centraal." |
| 6 | Klik op Leuven | Kaart verschuift naar Leuven | "Leuven is de derde stad — toegevoegd puur via config (6 regels YAML). Dat laat zien dat de pipeline generaliseert." |
| 7 | Versleep de Opacity-schuif | Zeshoeken worden transparanter | "Je kunt de kaartlaag doorzichtig maken om de straten eronder te zien." |
| 8 | Scroll naar Limitations | Tekst over beperkingen | "De beperkingen staan altijd zichtbaar. Dat is een bewuste keuze — eerlijkheid hoort bij de analyse." |

---

## 8. Basiskennis: geospatiale data, Dijkstra en H3

### 8.1 Coördinatensystemen

Een coördinatensysteem (CRS) vertaalt punten op de aarde naar getallen.

- **WGS84 (EPSG:4326)**: graden breedte/lengte. Goed voor opslag en uitwisseling, maar
  1 graad is niet overal even veel meter.
- **UTM 31N (EPSG:32631)**: meters. Goed voor afstandsberekeningen in West-Europa.

In dit project:
- I/O: WGS84 (GeoJSON, Overpass API, H3)
- Berekeningen: UTM 31N (Dijkstra, buffer, snapping)
- Code: `gdf.to_crs(city.crs)` in `src/fifteen/network.py`

### 8.2 Dijkstra's algoritme

Dijkstra vindt het kortste pad in een gewogen graaf. Het werkt zo:

1. Begin met afstand 0 voor de startnode, oneindig voor alle andere.
2. Bezoek de node met de kleinste afstand.
3. Update de afstanden van zijn buren: `nieuwe_afstand = huidige + rand_gewicht`.
4. Herhaal tot alle nodes bezocht zijn (of de cutoff bereikt is).

**Multi-source**: start met afstand 0 voor *alle* bestemmingen tegelijk. Dan krijg je meteen
voor elk punt de afstand tot de *dichtstbijzijnde* bestemming.

Code: `nx.multi_source_dijkstra_path_length(graph, sources, weight="length", cutoff=2000)`
in `src/fifteen/access.py`.

### 8.3 H3-hexagonen

H3 is Uber's hexagonaal rastersysteem. Op elke resolutie bedekt het de hele wereld.

- Resolutie 9: elke cel ≈ 0,1 km², randlengte ≈ 174 m.
- Elke cel heeft precies 6 buren (behalve bij de 12 pentagonen).
- Een cel-ID is een 64-bit getal, weergegeven als hexadecimale string.

Code: `h3.latlng_to_cell(lat, lng, 9)` in `src/fifteen/hexes.py`.

### Oefeningen

**Oefening 1: Afstand naar minuten**

Een knooppunt ligt op 600 meter van de dichtstbijzijnde supermarkt. De loopsnelheid is 4,8 km/h.
Hoeveel minuten is dat?

<details>
<summary>Antwoord</summary>

`4,8 km/h = 4800 m / 60 min = 80 m/min`
`600 m / 80 m/min = 7,5 minuten`

Bij een drempel van 15 minuten: bereikbaar (7,5 < 15). ✓
Bij een drempel van 5 minuten: niet bereikbaar (7,5 > 5). ✗
</details>

**Oefening 2: Score berekenen**

Een hexagoon heeft deze looptijden (in minuten) tot de 7 categorieën:

| Categorie | Minuten |
|---|---|
| groceries | 4 |
| healthcare | 12 |
| education | 18 |
| green_space | 3 |
| public_transport | 2 |
| culture | 16 |
| sport | 8 |

Wat is de score bij een drempel van 15 minuten? En bij 10 minuten?

<details>
<summary>Antwoord</summary>

Bij 15 minuten: groceries (4 ✓), healthcare (12 ✓), education (18 ✗), green_space (3 ✓),
public_transport (2 ✓), culture (16 ✗), sport (8 ✓) → **score = 5/7**

Bij 10 minuten: groceries (4 ✓), healthcare (12 ✗), education (18 ✗), green_space (3 ✓),
public_transport (2 ✓), culture (16 ✗), sport (8 ✓) → **score = 4/7**
</details>

**Oefening 3: Waarom multi-source?**

Je hebt 200 supermarkten en 30.000 knooppunten. Je wilt voor elk knooppunt de afstand tot de
dichtstbijzijnde supermarkt.

Optie A: draai Dijkstra 200 keer (één keer per supermarkt) en neem per knooppunt het minimum.
Optie B: draai multi-source Dijkstra één keer met alle 200 supermarkten als bronnen.

Welke is sneller, en waarom?

<details>
<summary>Antwoord</summary>

Optie B is sneller. Multi-source Dijkstra doet in feite hetzelfde als optie A, maar in één run:
het houdt per knooppunt de kortste afstand bij, ongeacht welke supermarkt die levert. Je bespaart
de overhead van 199 extra Dijkstra-runs. In de code: één aanroep van
`nx.multi_source_dijkstra_path_length()` per categorie.
</details>

---

## 9. Cheat sheet (één pagina)

```
VIJFTIENMINUTENSTAD — CHEAT SHEET

Doel:   Meet hoe goed 7 categorieën bereikbaar zijn binnen 15 min lopen
Data:   OpenStreetMap (ODbL 1.0) via Overpass API
Steden: Gent (BE), Eindhoven (NL), Leuven (BE)

PIPELINE
  download → network prep → Dijkstra per categorie → H3 aggregatie → score → vergelijk

PARAMETERS
  Loopsnelheid:   4,8 km/h (80 m/min)      Gevoeligheid: 4,0 en 5,0 km/h
  Drempel:        15 min                     Gevoeligheid: 10 en 20 min
  H3-resolutie:   9 (~0,1 km²)
  Cutoff:         2000 m
  Buffer:         1500 m rond stadsgrens

CATEGORIEËN (7)
  groceries · healthcare · education · green_space
  public_transport · culture · sport

SCORE
  Per hexagoon: 0–7 = aantal categorieën bereikbaar binnen de drempel
  Mean score: Gent 4,85 · Eindhoven 5,28 · Leuven 5,56
  Share full: Gent 42,9% · Eindhoven 47,7% · Leuven 49,3%
  Gini:       Gent 0,262 · Eindhoven 0,214 · Leuven 0,168
  Desert:     Gent 19,7% · Eindhoven 15,0% · Leuven 8,8%

COMMANDO'S
  python -m fifteen download --city all
  python -m fifteen run --city all [--offline] [--fixture]
  python -m fifteen analyse
  python -m fifteen export-site
  python -m fifteen stats           # snel overzicht in terminal
  bash scripts/reproduce.sh [--fixture]

BEPERKINGEN
  ✗ Alleen dichtstbijzijnde, niet kwaliteit/capaciteit
  ✗ Eén loopsnelheid, geen hoogteverschil
  ✗ OSM kan onvolledig zijn
  ✗ Snapshot, geen realtime
  ✗ Bevolkingsdata alleen voor Eindhoven (CBS), BE = proxy

BESLISSINGEN (ADR 1–11)
  1 Stack: Python 3.12          7 Proxy: n_nodes per hexagoon
  2 Tests: 4 lagen              8 Site: vendored Leaflet, geen CDN
  3 CRS: UTM 31N + WGS84       9 Derde stad: Leuven
  4 Gebied: hele gemeente      10 Bevolking: CBS 100m (NL) via WFS
  5 Categorieën: 7 + regels   11 Mail.ru Overpass endpoint
  6 Afstanden: meters, later minuten
```

---

## 10. Link met Eindhoven en Brainport

### Waarom Eindhoven?

Eindhoven is de kern van Brainport, het technologie-ecosysteem rond high-tech, design en kennis.
De stad groeit snel — er zijn plannen voor tienduizenden nieuwe woningen. De vraag "kunnen
bewoners bij hun voorzieningen komen?" wordt urgenter.

### Smart City en Applied IT

Dit project raakt meerdere thema's van de master Applied IT aan Fontys:

- **Data engineering**: een reproduceerbare pipeline van ruwe data naar inzichten.
- **Geospatiale analyse**: coördinatensystemen, projecties, netwerkroutering.
- **Open data**: werken met OSM, licenties respecteren, attributie correct toepassen.
- **Visualisatie**: een interactieve kaart die niet alleen resultaten toont, maar ook de
  beperkingen.
- **Smart city**: meten in plaats van aannemen; kwantificeren wat "bereikbaar" betekent.

### Brainport-context

De Brainport-regio werkt aan slimme mobiliteit en leefbare steden. Dit project zou uitgebreid
kunnen worden naar:

- **Fietsanalyse** (optionele fase X2): Eindhoven is een fietsstad. Dezelfde pipeline met het
  fietsnetwerk en 15 km/h geeft een completer beeld.
- **Groei-scenario's**: als er nieuwe wijken komen, waar moeten voorzieningen staan?
  (optionele fase X5: what-if analyse)
- **Vergelijking met andere Brainport-steden**: Helmond, Tilburg, Veldhoven — via
  `config/cities.yaml` zonder code te veranderen. (Leuven is al toegevoegd als derde stad
  met alleen 6 regels YAML — zie ADR-009.)

### Wat dit project laat zien aan een werkgever

1. Je kunt een pipeline ontwerpen van begin tot eind, inclusief tests en documentatie.
2. Je begrijpt geospatiale data en kunt ermee werken.
3. Je maakt eerlijke analyses: beperkingen benoemen, gevoeligheid testen, geen overclaiming.
4. Je kunt resultaten communiceren via een interactieve kaart en een heldere rapportage.
5. Je werkt met open standaarden en open data.
