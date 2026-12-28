# Metadata – Digitální stavební deník „Rezidence Lipová“

## Metadata datové sady (Dublin Core)

| Prvek (Dublin Core) | Hodnota |
|---|---|
| dc:title | Digitální stavební deník – Rezidence Lipová (fiktivní stavba) |
| dc:description | Strukturovaný stavební deník fiktivního bytového domu propojený s harmonogramem, evidencí účastníků a reálnými daty o počasí. |
| dc:creator | Martina Holcová |
| dc:date | 2025-03-03 / 2025-08-29 (období stavby) |
| dc:type | Dataset |
| dc:format | text/csv; application/json |
| dc:language | cs |
| dc:coverage | Praha, Česká republika |
| dc:source | Vygenerováno skriptem `generuj_data.py`; počasí: Open-Meteo Historical Weather API |
| dc:rights | CC BY 4.0 (data o počasí: Open-Meteo, CC BY 4.0) |
| dc:subject | stavební deník; stavebnictví; digitalizace; kontrola kvality dat |

## Společné konvence

- Kódování UTF-8, oddělovač `;`, desetinná tečka.
- Datum ve formátu ISO 8601 (`RRRR-MM-DD`).
- Prázdná hodnota = údaj chybí (NULL).

## denni_zaznamy.csv – jeden řádek = jeden list deníku (den)

| Název pole | Význam | Formát / jednotka | Povinné |
|---|---|---|---|
| cislo_listu | pořadové číslo listu deníku (primární klíč) | celé číslo | ANO |
| datum | den zápisu | RRRR-MM-DD | ANO |
| pracovni_doba | pracovní doba na stavbě | text „HH:MM–HH:MM“ | ANO |
| pocasi_zapsane | počasí, jak ho zapsal stavbyvedoucí | text (jasno, polojasno, zataženo, déšť…) | ANO |
| teplota_zapsana_c | teplota zapsaná ráno | °C | NE |
| id_osoby_zapsal | kdo zápis provedl (→ osoby) | O01–O12 | ANO |
| teplota_min_c, teplota_max_c | naměřená denní teplota (Open-Meteo) | °C | NE |
| srazky_mm | naměřený denní úhrn srážek | mm | NE |
| vitr_max_kmh | maximální rychlost větru | km/h | NE |
| wmo_kod | kód počasí dle WMO | celé číslo | NE |
| pocasi_nesouhlasi | zapsané počasí neodpovídá naměřeným srážkám | TRUE/FALSE | ANO |

## nasazeni.csv – jeden řádek = jedna firma na stavbě v jeden den

| Název pole | Význam | Formát / jednotka | Povinné |
|---|---|---|---|
| id_nasazeni | identifikátor řádku | N001… | ANO |
| cislo_listu | odkaz na list deníku (→ denni_zaznamy) | celé číslo | ANO |
| kod_etapy | etapa harmonogramu (→ etapy) | E01–E07 | ANO |
| id_firmy | firma (→ firmy) | F01–F10 | ANO |
| pocet_pracovniku | počet pracovníků firmy na stavbě | osoby | NE |
| mechanizace | nasazené stroje | text | NE |
| popis_praci | popis provedených prací | volný text | ANO |
| preruseno_pocasim | práce přerušeny nebo omezeny počasím | TRUE/FALSE | ANO |

## zapisy.csv – kontroly, vady a pokyny

| Název pole | Význam | Formát / jednotka | Povinné |
|---|---|---|---|
| id_zapisu | identifikátor zápisu | Z001… | ANO |
| cislo_listu | odkaz na list deníku | celé číslo | ANO |
| datum | datum zápisu | RRRR-MM-DD | ANO |
| typ_zapisu | Kontrolní den / Kontrola TDS / Kontrola BOZP / Zápis AD / Vada | text (číselník) | ANO |
| popis | obsah zápisu | volný text | ANO |
| misto | místo na stavbě (podlaží, byt, fasáda…) | text | NE |
| id_osoby_zapsal | autor zápisu (→ osoby) | O01–O12 | ANO |
| termin_odstraneni | požadovaný termín odstranění vady | RRRR-MM-DD | jen u vad |
| datum_odstraneni | skutečné odstranění vady | RRRR-MM-DD | NE |
| stav | uzavřeno / odstraněno / otevřeno / nepotvrzeno | text (číselník) | ANO |

## etapy.csv – harmonogram

| Název pole | Význam | Formát / jednotka | Povinné |
|---|---|---|---|
| kod_etapy | kód etapy (primární klíč) | E01–E07 | ANO |
| nazev_etapy | název etapy | text | ANO |
| id_firmy | zhotovitel etapy (→ firmy) | F01–F10 | ANO |
| plan_zahajeni, plan_dokonceni | plánované termíny | RRRR-MM-DD | ANO |
| delka_prac_dny | plánovaná délka | pracovní dny | ANO |
| navazuje_na | předchozí etapa | kód etapy | NE |

## firmy.csv a osoby.csv – účastníci výstavby

| Název pole | Význam | Formát / jednotka | Povinné |
|---|---|---|---|
| id_firmy | identifikátor firmy | F01–F10 | ANO |
| firma | oficiální název | text | ANO |
| ico_firmy | IČO (**fiktivní**, s platným kontrolním součtem) | 8 číslic | ANO |
| role_firmy | role na stavbě | text | ANO |
| id_osoby | identifikátor osoby | O01–O12 | ANO |
| jmeno | jméno (fiktivní) – **osobní údaj** | text | ANO |
| role | funkce osoby | text | ANO |
| email, telefon | kontakt (fiktivní) – **osobní údaj** | text | NE |

## pocasi.csv – reálná data Open-Meteo (Praha, 50.08 N, 14.42 E)

| Název pole | Význam | Formát / jednotka | Povinné |
|---|---|---|---|
| datum | den | RRRR-MM-DD | ANO |
| wmo_kod | kód počasí WMO | celé číslo | ANO |
| teplota_max_c / teplota_min_c | denní maximum / minimum | °C | ANO |
| srazky_mm | úhrn srážek | mm | ANO |
| vitr_max_kmh | maximální vítr v 10 m | km/h | ANO |
