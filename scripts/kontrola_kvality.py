"""Kontrola kvality, vyčištění a propojení dat stavebního deníku.
Vstup: data/raw/  Výstup: data/clean/ + docs/protokol_kvality.md
Spuštění: python scripts/kontrola_kvality.py
"""
import json, re, unicodedata
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW, CLEAN, DOCS = ROOT / "data" / "raw", ROOT / "data" / "clean", ROOT / "docs"
CLEAN.mkdir(parents=True, exist_ok=True); DOCS.mkdir(exist_ok=True)
ZACATEK, KONEC = pd.Timestamp("2025-03-03"), pd.Timestamp("2025-08-29")
log = []
def zapis(soubor, radek, kontrola, puvodni, nova, akce):
    log.append({"soubor": soubor, "radek": radek, "kontrola": kontrola, "puvodni_hodnota": puvodni, "nova_hodnota": nova, "akce": akce})
def klic(text):
    t = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"\b(s\s*\.?\s*r\s*\.?\s*o\.?|sro|a\s*\.?\s*s\.?)\b", " ", t)
    t = re.sub(r"[^a-z ]", " ", t)
    return " ".join(t.split())
def parsuj(h):
    h = str(h).strip()
    for fmt in ("%Y-%m-%d", "%d.%m.%Y"):
        try: return pd.to_datetime(h, format=fmt)
        except ValueError: pass
    return pd.NaT

zaz = pd.read_csv(RAW / "denni_zaznamy.csv", sep=";", dtype=str, keep_default_na=False)
zap = pd.read_csv(RAW / "zapisy_kontroly_vady.csv", sep=";", dtype=str, keep_default_na=False)
uc = pd.read_csv(RAW / "ucastnici.csv", sep=";", dtype=str, keep_default_na=False)
harm = pd.read_excel(RAW / "harmonogram.xlsx", header=3)
stav_etap = pd.read_excel(RAW / "harmonogram.xlsx", sheet_name="Stav etap")
stavba_raw = pd.read_excel(RAW / "harmonogram.xlsx", sheet_name="Stavba")
poc_json = json.loads((RAW / "pocasi_praha_2025.json").read_text(encoding="utf-8"))
stats = {"denni_zaznamy.csv": len(zaz), "zapisy_kontroly_vady.csv": len(zap)}

PORADI = ["stavebník", "hlavní zhotovitel", "technický dozor stavebníka a koordinace BOZP", "projektant / autorský dozor"]
# zdrojovy_radek = číslo řádku v surovém souboru (řádek 1 je hlavička); víc řádků je odděleno čárkou
def radky_str(s): return ",".join(str(i + 2) for i in s)
uc["_r"] = uc.index
firmy = uc.groupby(["firma", "ico_firmy", "role_firmy"], sort=False)._r.agg(radky_str).rename("zdrojovy_radek").reset_index()
firmy = (firmy.assign(_p=firmy.role_firmy.map(lambda r: PORADI.index(r) if r in PORADI else 9))
         .sort_values(["_p", "firma"]).drop(columns="_p").reset_index(drop=True))
firmy.insert(0, "id_firmy", [f"F{i:02d}" for i in range(1, len(firmy) + 1)])
firma_podle_klice = {klic(f): fid for f, fid in zip(firmy.firma, firmy.id_firmy)}
osoby = uc.merge(firmy[["id_firmy", "firma"]], on="firma")[["id_osoby", "jmeno", "role", "id_firmy", "email", "telefon", "_r"]].sort_values("_r")
osoby["zdrojovy_radek"] = osoby.pop("_r") + 2
etapy = harm.rename(columns={"Kód": "kod_etapy", "Etapa": "nazev_etapy", "Zhotovitel": "zhotovitel",
                             "Plán zahájení": "plan_zahajeni", "Plán dokončení": "plan_dokonceni",
                             "Délka (prac. dny)": "delka_prac_dny", "Navazuje na": "navazuje_na"})
etapy["zdrojovy_radek"] = etapy.index + 5  # v Excelu začínají data na 5. řádku
zavislost = etapy.navazuje_na.fillna("").astype(str)
etapy["navazuje_na"] = zavislost.str.extract(r"(E\d{2})")[0]
procenta = zavislost.str.extract(r"(\d+) %")[0].astype("Int64")
etapy["od_procent"] = procenta.where(procenta.notna() | etapy.navazuje_na.isna(), 100)
etapy = etapy.merge(stav_etap.rename(columns={"Kód": "kod_etapy", "Stav": "stav", "Stav k datu": "stav_k_datu"}), on="kod_etapy")
etapy["id_firmy"] = etapy.zhotovitel.map(lambda f: firma_podle_klice.get(klic(f)))
etapa_podle_nazvu = dict(zip(etapy.nazev_etapy, etapy.kod_etapy))
def najdi_firmu(nazev):
    k = klic(nazev)
    if k in firma_podle_klice: return firma_podle_klice[k]
    for kk, fid in firma_podle_klice.items():
        if set(k.split()) >= set(kk.split()) or set(k.split()) == set(kk.split()): return fid
    return None

S = "denni_zaznamy.csv"
dup = zaz.duplicated(keep="first")
for i in zaz.index[dup]: zapis(S, i + 2, "K1 duplicitní řádek", f"list {zaz.at[i,'cislo_listu']}", "", "řádek odstraněn")
zaz = zaz[~dup].copy()
zaz["datum_p"] = zaz.datum.map(parsuj)
for i, r in zaz.iterrows():
    if "." in r.datum and pd.notna(r.datum_p): zapis(S, i + 2, "K2 jiný formát data", r.datum, r.datum_p.date().isoformat(), "převedeno na ISO 8601")
datum_listu = zaz[(zaz.datum_p >= ZACATEK) & (zaz.datum_p <= KONEC)].groupby("cislo_listu").datum_p.first()
for i, r in zaz.iterrows():
    if pd.isna(r.datum_p) or not (ZACATEK <= r.datum_p <= KONEC):
        oprava = datum_listu.get(r.cislo_listu)
        zapis(S, i + 2, "K3 datum mimo období stavby", r.datum, oprava.date().isoformat() if pd.notna(oprava) else "", "doplněno podle čísla listu")
        zaz.at[i, "datum_p"] = oprava
zaz["id_firmy"] = zaz.firma.map(najdi_firmu)
for i, r in zaz.iterrows():
    oficialni = firmy.set_index("id_firmy").firma.get(r.id_firmy) if r.id_firmy else None
    if r.id_firmy is None: zapis(S, i + 2, "K4 neznámá firma", r.firma, "", "ponecháno – nutná ruční kontrola")
    elif r.firma != oficialni: zapis(S, i + 2, "K4 nejednotný název firmy", r.firma, oficialni, "sjednoceno podle číselníku firem")
def kod_etapy(h): return h if re.fullmatch(r"E\d{2}", str(h)) else etapa_podle_nazvu.get(h)
zaz["kod_etapy"] = zaz.etapa.map(kod_etapy)
for i, r in zaz.iterrows():
    if r.etapa == r.kod_etapy:
        nazev = etapy.set_index("kod_etapy").nazev_etapy.get(r.kod_etapy, "")
        zapis(S, i + 2, "K5 etapa zapsaná kódem místo názvu", r.etapa, f"{r.kod_etapy} ({nazev})", "ověřeno proti harmonogramu, uloženo jako kód etapy")

def cislo_prac(i, hodnota):
    h = str(hodnota).strip()
    if h == "":
        zapis(S, i + 2, "K6 chybí počet pracovníků", "", "", "ponecháno prázdné (NULL)"); return None
    m = re.search(r"-?\d+", h); n = int(m.group()) if m else None
    if not re.fullmatch(r"-?\d+", h): zapis(S, i + 2, "K6 text v číselném poli", h, n, "extrahováno číslo")
    if n is not None and n < 0:
        zapis(S, i + 2, "K6 záporný počet pracovníků", h, "", "nastaveno na NULL – k ověření u stavbyvedoucího"); n = None
    if n is not None and n > 30:
        zapis(S, i + 2, "K6 odlehlá hodnota (> 30 osob)", h, "", "nastaveno na NULL – pravděpodobný překlep, k ověření"); n = None
    return n
zaz["pocet_pracovniku_n"] = [cislo_prac(i, h) for i, h in zip(zaz.index, zaz.pocet_pracovniku)]
def teplota(i, hodnota):
    h = str(hodnota).replace("°C", "").replace(",", ".").strip()
    if "°C" in str(hodnota): zapis(S, i + 2, "K7 jednotka v číselném poli", hodnota, h, "odstraněna jednotka °C")
    return float(h) if h else None
zaz["teplota_n"] = [teplota(i, h) for i, h in zip(zaz.index, zaz.teplota_c)]
jmeno_na_id = dict(zip(osoby.jmeno, osoby.id_osoby))
zaz["zapsal_odvozeno"] = False
podpis_listu = zaz[zaz.zapsal != ""].groupby("cislo_listu").zapsal.first()
for i, r in zaz.iterrows():
    if r.zapsal == "":
        dopln = podpis_listu.get(r.cislo_listu, "")
        zapis(S, i + 2, "K8 chybí kdo zapsal", "", dopln, "odvozeno z jiného řádku stejného listu, označeno zapsal_odvozeno" if dopln else "ponecháno prázdné (NULL) – k ověření")
        zaz.at[i, "zapsal"] = dopln; zaz.at[i, "zapsal_odvozeno"] = bool(dopln)
# K9 (jednotka m³ v textu) byla zrušena: m³ je správný zápis, číslo K9 se už nepoužívá

def kody(soubor, radky, jen):
    """Kódy kontrol, které zasáhly dané řádky surového souboru (priznak_opravy)."""
    nalez = {z["kontrola"].split()[0] for z in log if z["soubor"] == soubor and set(str(z["radek"]).split(",")) & set(str(radky).split(","))}
    return ",".join(sorted(nalez & set(jen), key=lambda k: int(k[1:])))

d = poc_json["daily"]
pocasi = pd.DataFrame({"datum": pd.to_datetime(d["time"]), "wmo_kod": d["weather_code"], "teplota_max_c": d["temperature_2m_max"],
                       "teplota_min_c": d["temperature_2m_min"], "srazky_mm": d["precipitation_sum"], "vitr_max_kmh": d["wind_speed_10m_max"]})

denni = (zaz.groupby("cislo_listu", sort=False).agg(datum=("datum_p", "first"), pracovni_doba=("pracovni_doba", "first"),
         pocasi_zapsane=("pocasi", "first"), teplota_zapsana_c=("teplota_n", "first"), zapsal=("zapsal", "first"),
         zapsal_odvozeno=("zapsal_odvozeno", "any"), _r=("cislo_listu", lambda s: radky_str(s.index))).reset_index())
denni["cislo_listu"] = denni.cislo_listu.astype(int); denni = denni.sort_values("cislo_listu")
denni["id_osoby_zapsal"] = denni.zapsal.map(jmeno_na_id)
denni = denni.merge(pocasi, on="datum", how="left")
for _, r in denni.iterrows():
    if r.pocasi_zapsane in ("jasno", "polojasno") and r.srazky_mm >= 5:
        zapis(S, r._r, "K10 zapsané počasí neodpovídá naměřeným datům", r.pocasi_zapsane, f"srážky {r.srazky_mm} mm (Open-Meteo)", "označeno příznakem pocasi_nesouhlasi – zápis v deníku se nemění")
denni["pocasi_nesouhlasi"] = denni.pocasi_zapsane.isin(["jasno", "polojasno"]) & (denni.srazky_mm >= 5)
denni["datum"] = denni.datum.dt.date.astype(str)
denni["id_stavby"] = stavba_raw["ID stavby"].iloc[0]; denni["zdrojovy_radek"] = denni["_r"]
denni["priznak_opravy"] = [kody(S, r, ["K2", "K3", "K7", "K8", "K10"]) for r in denni._r]
denni = denni[["cislo_listu", "id_stavby", "datum", "pracovni_doba", "pocasi_zapsane", "teplota_zapsana_c", "id_osoby_zapsal", "zapsal_odvozeno", "teplota_min_c", "teplota_max_c", "srazky_mm", "vitr_max_kmh", "wmo_kod", "pocasi_nesouhlasi", "zdrojovy_radek", "priznak_opravy"]]

nasazeni = zaz[["cislo_listu", "kod_etapy", "id_firmy", "pocet_pracovniku_n", "mechanizace", "popis_praci"]].rename(columns={"pocet_pracovniku_n": "pocet_pracovniku"}).copy()
nasazeni["cislo_listu"] = nasazeni.cislo_listu.astype(int); nasazeni["pocet_pracovniku"] = nasazeni.pocet_pracovniku.astype("Int64")
nasazeni["preruseno_pocasim"] = nasazeni.popis_praci.str.contains("přerušeny|odložena|omezeno deštěm")
nasazeni["zdrojovy_radek"] = nasazeni.index + 2
nasazeni["priznak_opravy"] = [kody(S, r, ["K4", "K5", "K6"]) for r in nasazeni.zdrojovy_radek]
nasazeni.insert(0, "id_nasazeni", [f"N{i:03d}" for i in range(1, len(nasazeni) + 1)])

S = "zapisy_kontroly_vady.csv"
TYPY = ["Kontrolní den", "Kontrola TDS", "Kontrola BOZP", "Zápis AD", "Vada"]
zap["datum_p"] = zap.datum.map(parsuj)
for i, r in zap.iterrows():
    if "." in r.datum: zapis(S, i + 2, "K2 jiný formát data", r.datum, r.datum_p.date().isoformat(), "převedeno na ISO 8601")
zap["termin_p"] = pd.to_datetime(zap.termin_odstraneni.replace("", None)); zap["odstr_p"] = pd.to_datetime(zap.datum_odstraneni.replace("", None))
for i, r in zap.iterrows():
    if r.typ_zapisu == "":
        # 1) popis přímo začíná názvem typu („Kontrolní den – …“), 2) převzetí výztuže dělá TDS
        novy = next((t for t in TYPY if r.popis.startswith(t)), "Kontrola TDS" if "výztuž" in r.popis.lower() else "neurčeno")
        zapis(S, i + 2, "K11 chybí typ zápisu", "", novy, "odvozeno z textu popisu" if novy != "neurčeno" else "označeno jako neurčeno"); zap.at[i, "typ_zapisu"] = novy
def najdi_osobu(i, jm):
    if jm in jmeno_na_id: return jmeno_na_id[jm]
    prijm = str(jm).split()[-1]; inic = re.findall(r"\b([A-ZÁ-Ž])\.", str(jm))
    # musí sedět příjmení a u zkratky i první písmeno křestního jména
    kandidati = [o for j, o in jmeno_na_id.items() if j.split()[-1] == prijm and (not inic or j.split()[-2][0] == inic[-1])]
    if len(kandidati) == 1:
        zapis(S, i + 2, "K12 jiný zápis jména", jm, osoby.set_index("id_osoby").jmeno[kandidati[0]], "přiřazeno podle příjmení a iniciály"); return kandidati[0]
    zapis(S, i + 2, "K12 osoba není v seznamu účastníků", jm, "", "ponecháno – nutné ověřit u stavbyvedoucího"); return None
zap["id_osoby_zapsal"] = [najdi_osobu(i, j) for i, j in zip(zap.index, zap.zapsal)]
for i, r in zap.iterrows():
    if pd.notna(r.termin_p) and r.termin_p < r.datum_p: zapis(S, i + 2, "K13 termín odstranění před datem zjištění", r.termin_odstraneni, "", "ponecháno a označeno – nelze opravit automaticky")
    if r.stav == "odstraněno" and pd.isna(r.odstr_p):
        zapis(S, i + 2, "K13 stav 'odstraněno' bez data odstranění", r.stav, "nepotvrzeno", "stav změněn na 'nepotvrzeno'"); zap.at[i, "stav"] = "nepotvrzeno"
zapisy = pd.DataFrame({"id_zapisu": zap.id_zapisu, "cislo_listu": zap.cislo_listu.astype(int), "datum": zap.datum_p.dt.date.astype(str),
                       "typ_zapisu": zap.typ_zapisu, "popis": zap.popis, "misto": zap.misto, "id_osoby_zapsal": zap.id_osoby_zapsal,
                       "termin_odstraneni": zap.termin_p.dt.date.astype(str).replace("NaT", ""), "datum_odstraneni": zap.odstr_p.dt.date.astype(str).replace("NaT", ""), "stav": zap.stav,
                       "zdrojovy_radek": zap.index + 2, "priznak_opravy": [kody(S, i + 2, ["K2", "K11", "K12", "K13"]) for i in zap.index]})

def uloz(df, nazev): df.to_csv(CLEAN / nazev, sep=";", index=False, encoding="utf-8-sig")
# skutečné termíny etapy = první a poslední den, kdy je u ní v deníku nasazená firma
dny_etap = nasazeni.merge(denni[["cislo_listu", "datum"]], on="cislo_listu").groupby("kod_etapy").datum.agg(["min", "max"])
etapy["prvni_den_praci"] = etapy.kod_etapy.map(dny_etap["min"]); etapy["posledni_den_praci"] = etapy.kod_etapy.map(dny_etap["max"])
etapy["id_stavby"] = stavba_raw["ID stavby"].iloc[0]; etapy["priznak_opravy"] = ""
etapy_out = etapy[["kod_etapy", "id_stavby", "nazev_etapy", "id_firmy", "plan_zahajeni", "plan_dokonceni", "delka_prac_dny", "navazuje_na", "od_procent",
                   "prvni_den_praci", "posledni_den_praci", "stav", "stav_k_datu", "zdrojovy_radek", "priznak_opravy"]].copy()
for c in ("plan_zahajeni", "plan_dokonceni", "stav_k_datu"): etapy_out[c] = pd.to_datetime(etapy_out[c]).dt.date.astype(str)
firmy["priznak_opravy"] = ""; osoby["priznak_opravy"] = ""
pocasi["zdrojovy_radek"] = range(1, len(pocasi) + 1); pocasi["priznak_opravy"] = ""  # u JSON je to pořadí dne v poli daily
st = stavba_raw.iloc[0]
stavba_df = pd.DataFrame([{"id_stavby": st["ID stavby"], "nazev": st["Název"], "misto": st["Místo"], "druh": st["Druh"],
                           "id_stavebnika": najdi_firmu(st["Stavebník"]), "id_zhotovitele": najdi_firmu(st["Zhotovitel"]),
                           "zdrojovy_radek": 2, "priznak_opravy": ""}])
uloz(stavba_df, "stavba.csv")
uloz(firmy, "firmy.csv"); uloz(osoby, "osoby.csv"); uloz(etapy_out, "etapy.csv"); uloz(denni, "denni_zaznamy.csv")
uloz(nasazeni, "nasazeni.csv"); uloz(zapisy, "zapisy.csv"); uloz(pocasi.assign(datum=pocasi.datum.dt.date.astype(str)), "pocasi.csv")
log_df = pd.DataFrame(log); uloz(log_df, "kvalita_log.csv")

def bez_nan(x): return None if pd.isna(x) or x == "" else x
def zaznamy_json(df): return [{k: bez_nan(v) for k, v in r.items()} for r in df.astype(object).to_dict("records")]
stavba = {**zaznamy_json(stavba_df)[0], "fiktivni_data": True}
dny = []
for _, r in denni.iterrows():
    dny.append({"cislo_listu": int(r.cislo_listu), "datum": r.datum, "pracovni_doba": r.pracovni_doba, "zapsal": bez_nan(r.id_osoby_zapsal), "zapsal_odvozeno": bool(r.zapsal_odvozeno),
                "zdrojovy_radek": r.zdrojovy_radek, "priznak_opravy": r.priznak_opravy,
                "pocasi": {"zapsane": r.pocasi_zapsane, "teplota_zapsana_c": bez_nan(r.teplota_zapsana_c),
                           "namerene": {"teplota_min_c": r.teplota_min_c, "teplota_max_c": r.teplota_max_c, "srazky_mm": r.srazky_mm, "vitr_max_kmh": r.vitr_max_kmh, "zdroj": "Open-Meteo"},
                           "nesouhlasi": bool(r.pocasi_nesouhlasi)},
                "nasazeni": [{"etapa": n.kod_etapy, "firma": n.id_firmy, "pocet_pracovniku": None if pd.isna(n.pocet_pracovniku) else int(n.pocet_pracovniku), "mechanizace": n.mechanizace, "popis_praci": n.popis_praci, "preruseno_pocasim": bool(n.preruseno_pocasim), "zdrojovy_radek": int(n.zdrojovy_radek), "priznak_opravy": n.priznak_opravy} for n in nasazeni[nasazeni.cislo_listu == r.cislo_listu].itertuples()],
                "zapisy": [{"id": z.id_zapisu, "typ": z.typ_zapisu, "popis": z.popis, "misto": z.misto, "zapsal": bez_nan(z.id_osoby_zapsal), "termin_odstraneni": bez_nan(z.termin_odstraneni), "datum_odstraneni": bez_nan(z.datum_odstraneni), "stav": z.stav, "zdrojovy_radek": int(z.zdrojovy_radek), "priznak_opravy": z.priznak_opravy} for z in zapisy[zapisy.cislo_listu == r.cislo_listu].itertuples()]})
(CLEAN / "denik.json").write_text(json.dumps({"stavba": stavba, "firmy": zaznamy_json(firmy), "etapy": zaznamy_json(etapy_out), "denni_zaznamy": dny}, ensure_ascii=False, indent=2, default=str, allow_nan=False), encoding="utf-8")

souhrn = log_df.groupby(["soubor", "kontrola"]).size().reset_index(name="pocet")
radky = ["# Protokol kontroly kvality dat", "", f"Vygenerováno skriptem `scripts/kontrola_kvality.py`.", "",
         "## Vstupní data", "", f"- `denni_zaznamy.csv`: {stats['denni_zaznamy.csv']} řádků", f"- `zapisy_kontroly_vady.csv`: {stats['zapisy_kontroly_vady.csv']} řádků", "",
         "## Nalezené problémy", "", "| Soubor | Kontrola | Počet |", "|---|---|---|"]
radky += [f"| {r.soubor} | {r.kontrola} | {r.pocet} |" for r in souhrn.itertuples()]
radky += ["", f"**Celkem: {len(log_df)} nálezů.** Každý nález je zapsaný v `data/clean/kvalita_log.csv` (řádek, původní a nová hodnota, provedená akce).", "",
          "## Příklady oprav", "", "| Kontrola | Původní | Nová | Akce |", "|---|---|---|---|"]
for k in log_df.kontrola.unique():
    r = log_df[log_df.kontrola == k].iloc[0]
    radky.append(f"| {k} | {r.puvodni_hodnota} | {r.nova_hodnota} | {r.akce} |")
radky += ["", "## Výstupní data", "", f"- `denni_zaznamy.csv`: {len(denni)} dní (listů deníku), propojeno s naměřeným počasím",
          f"- `nasazeni.csv`: {len(nasazeni)} řádků (firma × den)", f"- `zapisy.csv`: {len(zapisy)} zápisů kontrol, vad a pokynů",
          f"- `firmy.csv`: {len(firmy)}, `osoby.csv`: {len(osoby)}, `etapy.csv`: {len(etapy_out)}, `stavba.csv`: {len(stavba_df)}, `pocasi.csv`: {len(pocasi)} dní",
          "- `denik.json`: sjednocený deník, jeden objekt = jeden den", "", "## Zásady", "",
          "- Surová data v `data/raw/` se nikdy nemění, všechny opravy dělá skript (opakovatelnost).",
          "- Co nejde opravit jednoznačně, se neopravuje, jen označí (NULL nebo příznak).",
          "- Každý řádek vyčištěných dat má `zdrojovy_radek` (řádek v surovém souboru) a `priznak_opravy` (kódy kontrol, které ho zasáhly). Smazané duplicity (K1) jsou jen v logu.",
          "- Kontrola K9 (m³) byla zrušena, protože m³ je správný zápis. Číslo se znovu nepoužívá.",
          "- Nesoulad s naměřeným počasím se jen označí, text se nemění."]
(DOCS / "protokol_kvality.md").write_text("\n".join(radky), encoding="utf-8")
print(souhrn.to_string(index=False)); print(f"Celkem nálezů: {len(log_df)}"); print(f"Výstup: {len(denni)} dní, {len(nasazeni)} nasazení, {len(zapisy)} zápisů")
