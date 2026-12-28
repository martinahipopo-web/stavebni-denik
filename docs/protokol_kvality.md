# Protokol kontroly kvality dat

Vygenerováno skriptem `scripts/kontrola_kvality.py`.

## Vstupní data

- `denni_zaznamy.csv`: 236 řádků
- `zapisy_kontroly_vady.csv`: 69 řádků

## Nalezené problémy

| Soubor | Kontrola | Počet |
|---|---|---|
| denni_zaznamy.csv | K1 duplicitní řádek | 4 |
| denni_zaznamy.csv | K10 zapsané počasí neodpovídá naměřeným datům | 6 |
| denni_zaznamy.csv | K2 jiný formát data | 25 |
| denni_zaznamy.csv | K3 datum mimo období stavby | 1 |
| denni_zaznamy.csv | K4 nejednotný název firmy | 23 |
| denni_zaznamy.csv | K5 etapa zapsaná kódem místo názvu | 12 |
| denni_zaznamy.csv | K6 chybí počet pracovníků | 6 |
| denni_zaznamy.csv | K6 odlehlá hodnota (> 30 osob) | 1 |
| denni_zaznamy.csv | K6 text v číselném poli | 4 |
| denni_zaznamy.csv | K6 záporný počet pracovníků | 1 |
| denni_zaznamy.csv | K7 jednotka v číselném poli | 10 |
| denni_zaznamy.csv | K8 chybí kdo zapsal | 5 |
| zapisy_kontroly_vady.csv | K11 chybí typ zápisu | 1 |
| zapisy_kontroly_vady.csv | K12 jiný zápis jména | 1 |
| zapisy_kontroly_vady.csv | K12 osoba není v seznamu účastníků | 1 |
| zapisy_kontroly_vady.csv | K13 stav 'odstraněno' bez data odstranění | 2 |
| zapisy_kontroly_vady.csv | K13 termín odstranění před datem zjištění | 1 |
| zapisy_kontroly_vady.csv | K2 jiný formát data | 8 |

**Celkem: 112 nálezů.** Každý nález je zapsaný v `data/clean/kvalita_log.csv` (řádek, původní a nová hodnota, provedená akce).

## Příklady oprav

| Kontrola | Původní | Nová | Akce |
|---|---|---|---|
| K1 duplicitní řádek | list 66 |  | řádek odstraněn |
| K2 jiný formát data | 11.4.2025 | 2025-04-11 | převedeno na ISO 8601 |
| K3 datum mimo období stavby | 2052-06-03 | 2025-06-03 | doplněno podle čísla listu |
| K4 nejednotný název firmy | Zemni prace Kratochvil | Zemní práce Kratochvíl s.r.o. | sjednoceno podle číselníku firem |
| K5 etapa zapsaná kódem místo názvu | E02 | E02 (Základy a spodní stavba) | ověřeno proti harmonogramu, uloženo jako kód etapy |
| K6 chybí počet pracovníků |  |  | ponecháno prázdné (NULL) |
| K6 text v číselném poli | cca 13 | 13 | extrahováno číslo |
| K6 záporný počet pracovníků | -6 |  | nastaveno na NULL – k ověření u stavbyvedoucího |
| K6 odlehlá hodnota (> 30 osob) | 140 |  | nastaveno na NULL – pravděpodobný překlep, k ověření |
| K7 jednotka v číselném poli | 6,0 °C | 6.0 | odstraněna jednotka °C |
| K8 chybí kdo zapsal |  |  | ponecháno prázdné (NULL) – k ověření |
| K10 zapsané počasí neodpovídá naměřeným datům | jasno | srážky 9.4 mm (Open-Meteo) | označeno příznakem pocasi_nesouhlasi – zápis v deníku se nemění |
| K11 chybí typ zápisu |  | Kontrolní den | odvozeno z textu popisu |
| K12 osoba není v seznamu účastníků | Pavel Černý |  | ponecháno – nutné ověřit u stavbyvedoucího |
| K12 jiný zápis jména | Ing. E. Veselá | Ing. Eva Veselá | přiřazeno podle příjmení a iniciály |
| K13 termín odstranění před datem zjištění | 2025-03-19 |  | ponecháno a označeno – nelze opravit automaticky |
| K13 stav 'odstraněno' bez data odstranění | odstraněno | nepotvrzeno | stav změněn na 'nepotvrzeno' |

## Výstupní data

- `denni_zaznamy.csv`: 132 dní (listů deníku), propojeno s naměřeným počasím
- `nasazeni.csv`: 232 řádků (firma × den)
- `zapisy.csv`: 69 zápisů kontrol, vad a pokynů
- `firmy.csv`: 10, `osoby.csv`: 12, `etapy.csv`: 7, `stavba.csv`: 1, `pocasi.csv`: 184 dní
- `denik.json`: sjednocený deník, jeden objekt = jeden den

## Zásady

- Surová data v `data/raw/` se nikdy nemění, všechny opravy dělá skript (opakovatelnost).
- Co nejde opravit jednoznačně, se neopravuje, jen označí (NULL nebo příznak).
- Každý řádek vyčištěných dat má `zdrojovy_radek` (řádek v surovém souboru) a `priznak_opravy` (kódy kontrol, které ho zasáhly). Smazané duplicity (K1) jsou jen v logu.
- Kontrola K9 (m³) byla zrušena, protože m³ je správný zápis. Číslo se znovu nepoužívá.
- Nesoulad s naměřeným počasím se jen označí, text se nemění.