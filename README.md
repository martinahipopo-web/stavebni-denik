# Digitální stavební deník – Rezidence Lipová

Semestrální projekt – Digitalizace dat. Fiktivní stavba bytového domu v Praze
(3. 3. – 29. 8. 2025). Data deníku jsou vygenerovaná, data o počasí jsou reálná (Open-Meteo).

## Struktura

```
stavebni-denik/
├── data/raw/      surová data (nikdy se ručně nemění)
│   ├── denni_zaznamy.csv          deník tak, jak by ho exportovala aplikace (s chybami)
│   ├── zapisy_kontroly_vady.csv   kontroly TDS, BOZP, AD a vady
│   ├── ucastnici.csv              firmy a osoby na stavbě
│   ├── harmonogram.xlsx           plán etap, stav etap, identifikace stavby
│   └── pocasi_praha_2025.json     odpověď Open-Meteo API
├── data/clean/    vyčištěná a propojená data + denik.json + kvalita_log.csv
├── scripts/       stahni_pocasi.py → generuj_data.py → kontrola_kvality.py → vizualizace.py
└── docs/          metadata.md, protokol_kvality.md, er_diagram.png, vizualizace.png
```

## Spuštění (ověřeno v Pythonu 3.12)

```
pip install -r requirements.txt
python scripts/stahni_pocasi.py
python scripts/generuj_data.py
python scripts/kontrola_kvality.py
python scripts/vizualizace.py
```

Generátor používá pevné nastavení náhody (`random.seed(42)`), každé spuštění tedy vytvoří stejná data.
Počasí je v repozitáři uložené, `stahni_pocasi.py` je potřeba jen pro nové stažení.
ER diagram se kreslí programem Graphviz: `dot -Tpng -Gdpi=200 docs/er_diagram.dot -o docs/er_diagram.png`.

## Licence

Data: CC BY 4.0 (soubor LICENSE). Počasí: Open-Meteo.com, CC BY 4.0.
Všechny osoby, firmy a kontakty jsou smyšlené, IČO jsou zástupné texty FIKT-001 až FIKT-010.

## Využití AI

Data, skripty i dokumentace vznikly s pomocí nástroje umělé inteligence.
