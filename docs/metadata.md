# Metadata – Digitální stavební deník „Rezidence Lipová“

## Metadata datové sady (Dublin Core)

| Prvek (Dublin Core) | Hodnota |
|---|---|
| dc:title | Digitální stavební deník – Rezidence Lipová (fiktivní stavba) |
| dc:description | Strukturovaný stavební deník fiktivního bytového domu propojený s harmonogramem, evidencí účastníků a reálnými daty o počasí. |
| dc:identifier | https://github.com/martinahipopo-web/stavebni-denik (trvalý identifikátor DOI zatím není přidělen) |
| dc:creator | Martina Holcová |
| dc:publisher | Martina Holcová (prostřednictvím GitHubu) |
| dc:date | 2026-12-28 (vytvoření verze 2) |
| dc:type | Dataset |
| dc:format | text/csv; application/json; application/vnd.openxmlformats-officedocument.spreadsheetml.sheet (XLSX) |
| dc:language | cs |
| dc:coverage | místo: Praha, Česká republika; období: 2025-03-03/2025-08-29 |
| dc:source | Vygenerováno skriptem `generuj_data.py`; počasí: Open-Meteo Historical Weather API |
| dc:rights | CC BY 4.0 (data o počasí: Open-Meteo, CC BY 4.0) |
| dc:subject | stavební deník; stavebnictví; digitalizace; kontrola kvality dat |

Všechny osoby, firmy a kontakty jsou smyšlené, případná shoda jmen je náhodná. IČO jsou zástupné texty FIKT-001 až FIKT-010, ne skutečná identifikační čísla.

Konvence: UTF-8, oddělovač `;`, desetinná tečka, datum ISO 8601 (`RRRR-MM-DD`), prázdná hodnota = NULL.

## denni_zaznamy.csv – jeden řádek = jeden list deníku (den)

| Název pole | Význam | Formát/jednotka | Povinné |
|---|---|---|---|
| cislo_listu | pořadové číslo listu deníku (PK) | celé číslo | ANO |
| id_stavby | stavba (→ stavba) | S01 | ANO |
| datum | den zápisu | RRRR-MM-DD | ANO |
| pracovni_doba | pracovní doba na stavbě | text „HH:MM–HH:MM“ | ANO |
| pocasi_zapsane | počasí zapsané stavbyvedoucím | text (číselník) | ANO |
| teplota_zapsana_c | ranní teplota zapsaná v deníku | °C | NE |
| id_osoby_zapsal | kdo zápis provedl (→ osoby); u listu 9 chybí | O01–O12 | NE |
| zapsal_odvozeno | autor byl odvozen z jiného řádku stejného listu | TRUE/FALSE | ANO |
| teplota_min_c / teplota_max_c | naměřená denní teplota (Open-Meteo) | °C | NE |
| srazky_mm | naměřený denní úhrn srážek | mm | NE |
| vitr_max_kmh | maximální rychlost větru | km/h | NE |
| wmo_kod | kód počasí dle WMO | celé číslo | NE |
| pocasi_nesouhlasi | zapsané počasí neodpovídá naměřeným srážkám | TRUE/FALSE | ANO |
| zdrojovy_radek | řádek (řádky) v surovém souboru, odkud údaj pochází | číslo, více hodnot odděleno čárkou | ANO |
| priznak_opravy | kódy kontrol, které řádek zasáhly (např. K2,K8); prázdné = bez nálezu | text | NE |

## nasazeni.csv – jeden řádek = jedna firma na stavbě v jeden den

| Název pole | Význam | Formát/jednotka | Povinné |
|---|---|---|---|
| id_nasazeni | identifikátor řádku (PK) | N001… | ANO |
| cislo_listu | odkaz na list deníku (→ denni_zaznamy) | celé číslo | ANO |
| kod_etapy | etapa harmonogramu (→ etapy) | E01–E07 | ANO |
| id_firmy | firma (→ firmy) | F01–F10 | ANO |
| pocet_pracovniku | počet pracovníků firmy na stavbě | osoby | NE |
| mechanizace | nasazené stroje | text | NE |
| popis_praci | popis provedených prací | volný text | ANO |
| preruseno_pocasim | práce přerušeny nebo omezeny počasím | TRUE/FALSE | ANO |
| zdrojovy_radek | řádek (řádky) v surovém souboru, odkud údaj pochází | číslo, více hodnot odděleno čárkou | ANO |
| priznak_opravy | kódy kontrol, které řádek zasáhly (např. K2,K8); prázdné = bez nálezu | text | NE |

## zapisy.csv – kontroly, vady a pokyny

| Název pole | Význam | Formát/jednotka | Povinné |
|---|---|---|---|
| id_zapisu | identifikátor zápisu (PK) | Z001… | ANO |
| cislo_listu | odkaz na list deníku | celé číslo | ANO |
| datum | datum zápisu | RRRR-MM-DD | ANO |
| typ_zapisu | Kontrolní den / Kontrola TDS / Kontrola BOZP / Zápis AD / Vada | text (číselník) | ANO |
| popis | obsah zápisu | volný text | ANO |
| misto | místo na stavbě | text | NE |
| id_osoby_zapsal | autor zápisu (→ osoby); u zápisu Z006 chybí | O01–O12 | NE |
| termin_odstraneni | požadovaný termín odstranění vady | RRRR-MM-DD | jen u vad |
| datum_odstraneni | skutečné odstranění vady | RRRR-MM-DD | NE |
| stav | uzavřeno / odstraněno / otevřeno / nepotvrzeno | text (číselník) | ANO |
| zdrojovy_radek | řádek (řádky) v surovém souboru, odkud údaj pochází | číslo, více hodnot odděleno čárkou | ANO |
| priznak_opravy | kódy kontrol, které řádek zasáhly (např. K2,K8); prázdné = bez nálezu | text | NE |

## etapy.csv – harmonogram

| Název pole | Význam | Formát/jednotka | Povinné |
|---|---|---|---|
| kod_etapy | kód etapy (PK) | E01–E07 | ANO |
| nazev_etapy | název etapy | text | ANO |
| id_firmy | zhotovitel etapy (→ firmy) | F01–F10 | ANO |
| plan_zahajeni / plan_dokonceni | plánované termíny | RRRR-MM-DD | ANO |
| delka_prac_dny | plánovaná délka | pracovní dny | ANO |
| id_stavby | stavba (→ stavba) | S01 | ANO |
| navazuje_na | předchozí etapa (→ etapy) | E01–E07 | NE |
| od_procent | od kolika % hotové předchozí etapy může tato začít | % (celé číslo) | NE |
| prvni_den_praci / posledni_den_praci | první a poslední den nasazení firmy v deníku | RRRR-MM-DD | NE |
| stav | dokončeno / probíhá / nezahájeno (list „Stav etap“ v harmonogramu) | text (číselník) | ANO |
| stav_k_datu | datum, ke kterému stav platí | RRRR-MM-DD | ANO |
| zdrojovy_radek | řádek (řádky) v surovém souboru, odkud údaj pochází | číslo, více hodnot odděleno čárkou | ANO |
| priznak_opravy | kódy kontrol, které řádek zasáhly (např. K2,K8); prázdné = bez nálezu | text | NE |

## stavba.csv – identifikace stavby

| Název pole | Význam | Formát/jednotka | Povinné |
|---|---|---|---|
| id_stavby | identifikátor stavby (PK) | S01 | ANO |
| nazev, misto, druh | název, místo a druh stavby | text | ANO |
| id_stavebnika, id_zhotovitele | stavebník a hlavní zhotovitel (→ firmy) | F01–F10 | ANO |
| zdrojovy_radek | řádek (řádky) v surovém souboru, odkud údaj pochází | číslo, více hodnot odděleno čárkou | ANO |
| priznak_opravy | kódy kontrol, které řádek zasáhly (např. K2,K8); prázdné = bez nálezu | text | NE |

## firmy.csv a osoby.csv – účastníci výstavby

| Název pole | Význam | Formát/jednotka | Povinné |
|---|---|---|---|
| id_firmy | identifikátor firmy (PK) | F01–F10 | ANO |
| firma | oficiální název | text | ANO |
| ico_firmy | zástupný text místo IČO | FIKT-001 až FIKT-010 | ANO |
| role_firmy | role na stavbě | text | ANO |
| id_osoby | identifikátor osoby (PK) | O01–O12 | ANO |
| jmeno | jméno (fiktivní) – **osobní údaj** | text | ANO |
| role | funkce osoby | text | ANO |
| email, telefon | kontakt (fiktivní) – **osobní údaj** | text | NE |
| zdrojovy_radek | řádek (řádky) v surovém souboru, odkud údaj pochází | číslo, více hodnot odděleno čárkou | ANO |
| priznak_opravy | kódy kontrol, které řádek zasáhly (např. K2,K8); prázdné = bez nálezu | text | NE |

## pocasi.csv – reálná data Open-Meteo (Praha, 50.08 N, 14.42 E)

| Název pole | Význam | Formát/jednotka | Povinné |
|---|---|---|---|
| datum | den (PK) | RRRR-MM-DD | ANO |
| wmo_kod | kód počasí WMO | celé číslo | ANO |
| teplota_max_c / teplota_min_c | denní maximum / minimum | °C | ANO |
| srazky_mm | úhrn srážek | mm | ANO |
| vitr_max_kmh | maximální vítr v 10 m | km/h | ANO |
| zdrojovy_radek | pořadí dne v poli `daily` v JSON (od 1) | celé číslo | ANO |
| priznak_opravy | kódy kontrol (u počasí vždy prázdné) | text | NE |
