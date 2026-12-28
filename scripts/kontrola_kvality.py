"""Kontrola kvality, vyčištění a propojení dat stavebního deníku.

Vstup:  data/raw/  (surová data s chybami)
Výstup: data/clean/ (vyčištěné, normalizované tabulky + denik.json)
        docs/protokol_kvality.md (souhrn kontrol), data/clean/kvalita_log.csv (každá oprava)
Spuštění: python scripts/kontrola_kvality.py
"""
import json
import re
import unicodedata
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW, CLEAN, DOCS = ROOT / "data" / "raw", ROOT / "data" / "clean", ROOT / "docs"
CLEAN.mkdir(parents=True, exist_ok=True)
ZACATEK, KONEC = pd.Timestamp("2025-03-03"), pd.Timestamp("2025-08-29")

log = []  # každý nalezený problém: soubor, řádek, kontrola, původní hodnota, nová hodnota


def zapis(soubor, radek, kontrola, puvodni, nova, akce):
    log.append({"soubor": soubor, "radek": radek, "kontrola": kontrola,
                "puvodni_hodnota": puvodni, "nova_hodnota": nova, "akce": akce})


def klic(text):
    """Normalizovaný klíč pro porovnání názvů: bez diakritiky, malá písmena, bez právní formy."""
    t = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"\b(s\s*\.?\s*r\s*\.?\s*o\.?|sro|a\s*\.?\s*s\.?)\b", " ", t)
    t = re.sub(r"[^a-z ]", " ", t)
    return " ".join(t.split())


def parsuj_datum(hodnota):
    """Přijme 2025-03-03 i 3.3.2025, vrátí Timestamp nebo NaT."""
    hodnota = str(hodnota).strip()
    for fmt in ("%Y-%m-%d", "%d.%m.%Y"):
        try:
            return pd.to_datetime(hodnota, format=fmt)
        except ValueError:
            pass
    return pd.NaT


# ------------------------------------------------------------------ načtení
zaz = pd.read_csv(RAW / "denni_zaznamy.csv", sep=";", dtype=str, keep_default_na=False)
zap = pd.read_csv(RAW / "zapisy_kontroly_vady.csv", sep=";", dtype=str, keep_default_na=False)
uc = pd.read_csv(RAW / "ucastnici.csv", sep=";", dtype=str, keep_default_na=False)
harm = pd.read_excel(RAW / "harmonogram.xlsx", header=3)          # tabulka začíná až na 4. řádku
poc_json = json.loads((RAW / "pocasi_praha_2025.json").read_text(encoding="utf-8"))
stats = {"denni_zaznamy.csv": len(zaz), "zapisy_kontroly_vady.csv": len(zap)}

# ------------------------------------------------------------------ číselníky
PORADI_ROLI = ["stavebník", "hlavní zhotovitel", "technický dozor stavebníka", "projektant / autorský dozor"]
firmy = uc[["firma", "ico_firmy", "role_firmy"]].drop_duplicates()
firmy = (firmy.assign(_p=firmy.role_firmy.map(lambda r: PORADI_ROLI.index(r) if r in PORADI_ROLI else 9))
         .sort_values(["_p", "firma"]).drop(columns="_p").reset_index(drop=True))
firmy.insert(0, "id_firmy", [f"F{i:02d}" for i in range(1, len(firmy) + 1)])
firma_podle_klice = {klic(f): fid for f, fid in zip(firmy.firma, firmy.id_firmy)}
osoby = uc.merge(firmy[["id_firmy", "firma"]], on="firma")[["id_osoby", "jmeno", "role", "id_firmy", "email", "telefon"]]

etapy = harm.rename(columns={"Kód": "kod_etapy", "Etapa": "nazev_etapy", "Zhotovitel": "zhotovitel",
                             "Plán zahájení": "plan_zahajeni", "Plán dokončení": "plan_dokonceni",
                             "Délka (prac. dny)": "delka_prac_dny", "Navazuje na": "navazuje_na"})
etapy["id_firmy"] = etapy.zhotovitel.map(lambda f: firma_podle_klice[klic(f)])
etapa_podle_nazvu = dict(zip(etapy.nazev_etapy, etapy.kod_etapy))


def najdi_firmu(nazev):
    k = klic(nazev)
    if k in firma_podle_klice:
        return firma_podle_klice[k]
    for kk, fid in firma_podle_klice.items():      # "Kratochvíl – zemní práce" apod.
        if set(k.split()) == set(kk.split()) or set(k.split()) >= set(kk.split()):
            return fid
    return None


# ================================================================== DENNÍ ZÁZNAMY
S = "denni_zaznamy.csv"
# K1 duplicitní řádky
dup = zaz.duplicated(keep="first")
for i in zaz.index[dup]:
    zapis(S, i + 2, "K1 duplicitní řádek", f"list {zaz.at[i, 'cislo_listu']}", "", "řádek odstraněn")
zaz = zaz[~dup].copy()

# K2 formát data + K3 datum mimo období stavby
zaz["datum_p"] = zaz.datum.map(parsuj_datum)
for i, r in zaz.iterrows():
    if "." in r.datum and pd.notna(r.datum_p):
        zapis(S, i + 2, "K2 jiný formát data", r.datum, r.datum_p.date().isoformat(), "převedeno na ISO 8601")
datum_listu = (zaz[(zaz.datum_p >= ZACATEK) & (zaz.datum_p <= KONEC)]
               .groupby("cislo_listu").datum_p.first())
for i, r in zaz.iterrows():
    if pd.isna(r.datum_p) or not (ZACATEK <= r.datum_p <= KONEC):
        oprava = datum_listu.get(r.cislo_listu)
        zapis(S, i + 2, "K3 datum mimo období stavby", r.datum,
              oprava.date().isoformat() if pd.notna(oprava) else "", "doplněno podle čísla listu")
        zaz.at[i, "datum_p"] = oprava

# K4 nejednotné názvy firem
zaz["id_firmy"] = zaz.firma.map(najdi_firmu)
for i, r in zaz.iterrows():
    oficialni = firmy.set_index("id_firmy").firma.get(r.id_firmy)
    if r.id_firmy is None:
        zapis(S, i + 2, "K4 neznámá firma", r.firma, "", "ponecháno – nutná ruční kontrola")
    elif r.firma != oficialni:
        zapis(S, i + 2, "K4 nejednotný název firmy", r.firma, oficialni, "sjednoceno podle číselníku firem")

# K5 etapa zapsaná kódem / názvem
def kod_etapy(hodnota):
    return hodnota if re.fullmatch(r"E\d{2}", hodnota) else etapa_podle_nazvu.get(hodnota)
zaz["kod_etapy"] = zaz.etapa.map(kod_etapy)
for i, r in zaz.iterrows():
    if r.etapa == r.kod_etapy:
        nazev = etapy.set_index("kod_etapy").nazev_etapy[r.kod_etapy]
        zapis(S, i + 2, "K5 etapa zapsaná kódem místo názvu", r.etapa, f"{r.kod_etapy} ({nazev})",
              "ověřeno proti harmonogramu, uloženo jako kód etapy")
    elif r.kod_etapy is None:
        zapis(S, i + 2, "K5 neznámá etapa", r.etapa, "", "ponecháno – nutná ruční kontrola")

# K6 počet pracovníků – prázdný, text, záporný, odlehlý
def cislo_pracovniku(i, hodnota):
    h = hodnota.strip()
    if h == "":
        zapis(S, i + 2, "K6 chybí počet pracovníků", "", "", "ponecháno prázdné (NULL)")
        return None
    cislo = re.search(r"-?\d+", h)
    n = int(cislo.group()) if cislo else None
    if not re.fullmatch(r"-?\d+", h):
        zapis(S, i + 2, "K6 text v číselném poli", h, n, "extrahováno číslo")
    if n is not None and n < 0:
        zapis(S, i + 2, "K6 záporný počet pracovníků", h, abs(n), "převedeno na kladné číslo")
        n = abs(n)
    if n is not None and n > 30:
        zapis(S, i + 2, "K6 odlehlá hodnota (> 30 osob)", h, "", "nastaveno na NULL – pravděpodobný překlep")
        n = None
    return n
zaz["pocet_pracovniku_n"] = [cislo_pracovniku(i, h) for i, h in zip(zaz.index, zaz.pocet_pracovniku)]

# K7 teplota – desetinná čárka a jednotka v poli
def teplota(i, hodnota):
    h = hodnota.replace("°C", "").replace(",", ".").strip()
    if "°C" in hodnota:
        zapis(S, i + 2, "K7 jednotka v číselném poli", hodnota, h, "odstraněna jednotka °C")
    return float(h) if h else None
zaz["teplota_n"] = [teplota(i, h) for i, h in zip(zaz.index, zaz.teplota_c)]

# K8 chybějící podpis (zapsal)
jmeno_na_id = dict(zip(osoby.jmeno, osoby.id_osoby))
podpis_listu = zaz[zaz.zapsal != ""].groupby("cislo_listu").zapsal.first()
for i, r in zaz.iterrows():
    if r.zapsal == "":
        dopln = podpis_listu.get(r.cislo_listu, "")
        zapis(S, i + 2, "K8 chybí kdo zapsal", "", dopln,
              "doplněno ze stejného listu" if dopln else "ponecháno prázdné")
        zaz.at[i, "zapsal"] = dopln

# K9 jednotky v textu
for i, r in zaz.iterrows():
    if "m³" in r.popis_praci:
        zaz.at[i, "popis_praci"] = r.popis_praci.replace("m³", "m3")
        zapis(S, i + 2, "K9 nejednotná jednotka v textu", "m³", "m3", "sjednoceno")

# ================================================================== POČASÍ (reálná data)
d = poc_json["daily"]
pocasi = pd.DataFrame({
    "datum": pd.to_datetime(d["time"]), "wmo_kod": d["weather_code"],
    "teplota_max_c": d["temperature_2m_max"], "teplota_min_c": d["temperature_2m_min"],
    "srazky_mm": d["precipitation_sum"], "vitr_max_kmh": d["wind_speed_10m_max"],
})

# ================================================================== NORMALIZACE záznamů
denni = (zaz.groupby("cislo_listu", sort=False)
         .agg(datum=("datum_p", "first"), pracovni_doba=("pracovni_doba", "first"),
              pocasi_zapsane=("pocasi", "first"), teplota_zapsana_c=("teplota_n", "first"),
              zapsal=("zapsal", "first"))
         .reset_index())
denni["cislo_listu"] = denni.cislo_listu.astype(int)
denni = denni.sort_values("cislo_listu")
denni["id_osoby_zapsal"] = denni.zapsal.map(jmeno_na_id)
denni = denni.merge(pocasi, on="datum", how="left")

# K10 propojení: zapsané počasí vs. naměřené srážky
for _, r in denni.iterrows():
    if r.pocasi_zapsane in ("jasno", "polojasno") and r.srazky_mm >= 5:
        zapis(S, f"list {r.cislo_listu}", "K10 zapsané počasí neodpovídá naměřeným datům",
              f"{r.pocasi_zapsane}", f"srážky {r.srazky_mm} mm (Open-Meteo)",
              "označeno příznakem pocasi_nesouhlasi – zápis v deníku se nemění")
denni["pocasi_nesouhlasi"] = denni.pocasi_zapsane.isin(["jasno", "polojasno"]) & (denni.srazky_mm >= 5)
denni["datum"] = denni.datum.dt.date.astype(str)
denni = denni[["cislo_listu", "datum", "pracovni_doba", "pocasi_zapsane", "teplota_zapsana_c",
               "id_osoby_zapsal", "teplota_min_c", "teplota_max_c", "srazky_mm", "vitr_max_kmh",
               "wmo_kod", "pocasi_nesouhlasi"]]

nasazeni = zaz[["cislo_listu", "kod_etapy", "id_firmy", "pocet_pracovniku_n", "mechanizace", "popis_praci"]].copy()
nasazeni = nasazeni.rename(columns={"pocet_pracovniku_n": "pocet_pracovniku"})
nasazeni["cislo_listu"] = nasazeni.cislo_listu.astype(int)
nasazeni["pocet_pracovniku"] = nasazeni.pocet_pracovniku.astype("Int64")
nasazeni["preruseno_pocasim"] = nasazeni.popis_praci.str.contains("přerušeny|odložena|omezeno deštěm")
nasazeni.insert(0, "id_nasazeni", [f"N{i:03d}" for i in range(1, len(nasazeni) + 1)])

# ================================================================== ZÁPISY KONTROL A VAD
S = "zapisy_kontroly_vady.csv"
zap["datum_p"] = zap.datum.map(parsuj_datum)
for i, r in zap.iterrows():
    if "." in r.datum:
        zapis(S, i + 2, "K2 jiný formát data", r.datum, r.datum_p.date().isoformat(), "převedeno na ISO 8601")
zap["termin_p"] = pd.to_datetime(zap.termin_odstraneni.replace("", None))
zap["odstr_p"] = pd.to_datetime(zap.datum_odstraneni.replace("", None))

# K11 chybějící typ zápisu
for i, r in zap.iterrows():
    if r.typ_zapisu == "":
        novy = "Kontrola TDS" if "výztuž" in r.popis.lower() else "neurčeno"
        zapis(S, i + 2, "K11 chybí typ zápisu", "", novy,
              "odvozeno z textu popisu" if novy != "neurčeno" else "označeno jako neurčeno")
        zap.at[i, "typ_zapisu"] = novy

# K12 jména osob – varianty a neznámé osoby
def najdi_osobu(i, jm):
    if jm in jmeno_na_id:
        return jmeno_na_id[jm]
    prijmeni = jm.split()[-1]
    kandidati = [o for j, o in jmeno_na_id.items() if j.split()[-1] == prijmeni]
    if len(kandidati) == 1:
        zapis(S, i + 2, "K12 jiný zápis jména", jm, osoby.set_index("id_osoby").jmeno[kandidati[0]],
              "přiřazeno podle příjmení")
        return kandidati[0]
    zapis(S, i + 2, "K12 osoba není v seznamu účastníků", jm, "", "ponecháno – nutné ověřit u stavbyvedoucího")
    return None
zap["id_osoby_zapsal"] = [najdi_osobu(i, j) for i, j in zip(zap.index, zap.zapsal)]

# K13 logika vad: termín před zjištěním, stav bez data
for i, r in zap.iterrows():
    if pd.notna(r.termin_p) and r.termin_p < r.datum_p:
        zapis(S, i + 2, "K13 termín odstranění před datem zjištění",
              r.termin_odstraneni, "", "označeno – nelze opravit automaticky")
    if r.stav == "odstraněno" and pd.isna(r.odstr_p):
        zapis(S, i + 2, "K13 stav 'odstraněno' bez data odstranění", r.stav, "nepotvrzeno",
              "stav změněn na 'nepotvrzeno'")
        zap.at[i, "stav"] = "nepotvrzeno"

zapisy = pd.DataFrame({
    "id_zapisu": zap.id_zapisu, "cislo_listu": zap.cislo_listu.astype(int),
    "datum": zap.datum_p.dt.date.astype(str), "typ_zapisu": zap.typ_zapisu, "popis": zap.popis,
    "misto": zap.misto, "id_osoby_zapsal": zap.id_osoby_zapsal,
    "termin_odstraneni": zap.termin_p.dt.date.astype(str).replace("NaT", ""),
    "datum_odstraneni": zap.odstr_p.dt.date.astype(str).replace("NaT", ""), "stav": zap.stav,
})

# ================================================================== ULOŽENÍ
def uloz(df, nazev):
    df.to_csv(CLEAN / nazev, sep=";", index=False, encoding="utf-8-sig")

etapy_out = etapy[["kod_etapy", "nazev_etapy", "id_firmy", "plan_zahajeni", "plan_dokonceni",
                   "delka_prac_dny", "navazuje_na"]].copy()
for c in ("plan_zahajeni", "plan_dokonceni"):
    etapy_out[c] = pd.to_datetime(etapy_out[c]).dt.date.astype(str)
etapy_out["navazuje_na"] = etapy_out.navazuje_na.fillna("")
uloz(firmy, "firmy.csv")
uloz(osoby, "osoby.csv")
uloz(etapy_out, "etapy.csv")
uloz(denni, "denni_zaznamy.csv")
uloz(nasazeni, "nasazeni.csv")
uloz(zapisy, "zapisy.csv")
uloz(pocasi.assign(datum=pocasi.datum.dt.date.astype(str)), "pocasi.csv")
log_df = pd.DataFrame(log)
uloz(log_df, "kvalita_log.csv")

# sjednocený strojově čitelný deník (JSON) – jeden objekt = jeden den
def bez_nan(x):
    return None if pd.isna(x) else x
stavba = {
    "nazev": "Rezidence Lipová", "misto": "Praha", "druh": "bytový dům, 4 NP, 24 bytů",
    "stavebnik": firmy.loc[firmy.role_firmy == "stavebník", "id_firmy"].iloc[0],
    "zhotovitel": firmy.loc[firmy.role_firmy == "hlavní zhotovitel", "id_firmy"].iloc[0],
    "fiktivni_data": True,
}
dny = []
for _, r in denni.iterrows():
    dny.append({
        "cislo_listu": int(r.cislo_listu), "datum": r.datum, "pracovni_doba": r.pracovni_doba,
        "zapsal": bez_nan(r.id_osoby_zapsal),
        "pocasi": {"zapsane": r.pocasi_zapsane, "teplota_zapsana_c": bez_nan(r.teplota_zapsana_c),
                   "namerene": {"teplota_min_c": r.teplota_min_c, "teplota_max_c": r.teplota_max_c,
                                "srazky_mm": r.srazky_mm, "vitr_max_kmh": r.vitr_max_kmh,
                                "zdroj": "Open-Meteo"},
                   "nesouhlasi": bool(r.pocasi_nesouhlasi)},
        "nasazeni": [{"etapa": n.kod_etapy, "firma": n.id_firmy,
                      "pocet_pracovniku": None if pd.isna(n.pocet_pracovniku) else int(n.pocet_pracovniku),
                      "mechanizace": n.mechanizace,
                      "popis_praci": n.popis_praci, "preruseno_pocasim": bool(n.preruseno_pocasim)}
                     for n in nasazeni[nasazeni.cislo_listu == r.cislo_listu].itertuples()],
        "zapisy": [{"id": z.id_zapisu, "typ": z.typ_zapisu, "popis": z.popis, "misto": z.misto,
                    "zapsal": bez_nan(z.id_osoby_zapsal), "stav": z.stav}
                   for z in zapisy[zapisy.cislo_listu == r.cislo_listu].itertuples()],
    })
(CLEAN / "denik.json").write_text(json.dumps(
    {"stavba": stavba, "firmy": firmy.to_dict("records"), "etapy": etapy_out.to_dict("records"),
     "denni_zaznamy": dny}, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

# ================================================================== PROTOKOL
souhrn = log_df.groupby(["soubor", "kontrola"]).size().reset_index(name="pocet")
radky = ["# Protokol kontroly kvality dat", "",
         f"Vygenerováno skriptem `scripts/kontrola_kvality.py` dne {date.today().isoformat()}.", "",
         "## Vstupní data", "",
         f"- `denni_zaznamy.csv`: {stats['denni_zaznamy.csv']} řádků",
         f"- `zapisy_kontroly_vady.csv`: {stats['zapisy_kontroly_vady.csv']} řádků", "",
         "## Nalezené problémy", "", "| Soubor | Kontrola | Počet |", "|---|---|---|"]
radky += [f"| {r.soubor} | {r.kontrola} | {r.pocet} |" for r in souhrn.itertuples()]
radky += ["", f"**Celkem: {len(log_df)} nálezů.** Každý nález je zapsaný v `data/clean/kvalita_log.csv` "
          "(řádek, původní a nová hodnota, provedená akce).", "",
          "## Příklady oprav", "", "| Kontrola | Původní | Nová | Akce |", "|---|---|---|---|"]
for k in log_df.kontrola.unique():
    r = log_df[log_df.kontrola == k].iloc[0]
    radky.append(f"| {k} | {r.puvodni_hodnota} | {r.nova_hodnota} | {r.akce} |")
radky += ["", "## Výstupní data", "",
          f"- `denni_zaznamy.csv`: {len(denni)} dní (listů deníku), propojeno s naměřeným počasím",
          f"- `nasazeni.csv`: {len(nasazeni)} řádků (firma × den)",
          f"- `zapisy.csv`: {len(zapisy)} zápisů kontrol, vad a pokynů",
          f"- `firmy.csv`: {len(firmy)}, `osoby.csv`: {len(osoby)}, `etapy.csv`: {len(etapy_out)}, "
          f"`pocasi.csv`: {len(pocasi)} dní",
          "- `denik.json`: sjednocený deník, jeden objekt = jeden den", "",
          "## Zásady", "",
          "- Surová data v `data/raw/` se nikdy nemění, všechny opravy dělá skript (opakovatelnost).",
          "- Co nejde opravit jednoznačně, se neopravuje, jen označí (NULL nebo příznak).",
          "- Zápis v deníku je právní dokument: nesoulad s naměřeným počasím se jen označí, text se nemění."]
(DOCS / "protokol_kvality.md").write_text("\n".join(radky), encoding="utf-8")

print(souhrn.to_string(index=False))
print(f"Celkem nálezů: {len(log_df)}")
print(f"Výstup: {len(denni)} dní, {len(nasazeni)} nasazení, {len(zapisy)} zápisů")
