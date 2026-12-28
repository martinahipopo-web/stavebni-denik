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
│   ├── harmonogram.xlsx           plán etap
│   └── pocasi_praha_2025.json     odpověď Open-Meteo API
├── data/clean/    vyčištěná a propojená data + denik.json + kvalita_log.csv
├── scripts/       stahni_pocasi.py → generuj_data.py → kontrola_kvality.py
└── docs/          metadata.md, protokol_kvality.md
```

## Spuštění (Python 3.10+, knihovny pandas a openpyxl)

```
pip install pandas openpyxl
python scripts/stahni_pocasi.py
python scripts/generuj_data.py
python scripts/kontrola_kvality.py
```

Generátor používá pevné nastavení náhody (`random.seed(42)`), každé spuštění tedy vytvoří stejná data.

## Licence

Data: CC BY 4.0. Počasí: Open-Meteo.com, CC BY 4.0. Všechny osoby, firmy a IČO jsou smyšlené.
