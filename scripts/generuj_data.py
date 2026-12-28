"""Vygeneruje imaginární digitální stavební deník fiktivní stavby Rezidence Lipová.

Postup stavby se řídí REÁLNÝM počasím (data/raw/pocasi_praha_2025.json):
silný déšť nebo mráz zastaví venkovní práce, takže vzniká realistické zpoždění.
Do surových dat se záměrně vkládají typické chyby ručního zápisu (kap. 5).

Výstup do data/raw/:
  denni_zaznamy.csv, zapisy_kontroly_vady.csv, ucastnici.csv,
  harmonogram.xlsx (listy Harmonogram, Stav etap, Stavba)
Spuštění: python scripts/generuj_data.py   (nejdřív stahni_pocasi.py)
"""
import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

import openpyxl
from openpyxl.styles import Font

random.seed(42)

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
ZACATEK, KONEC = date(2025, 3, 3), date(2025, 8, 29)
SVATKY = {date(2025, 4, 18), date(2025, 4, 21), date(2025, 5, 1), date(2025, 5, 8)}

# Verze 1 tady losovala osmimístná IČO, část z nich ale patřila skutečným subjektům.
# IČO jsou nově zástupné texty FIKT-001… (viz konec skriptu). Těchto 70 losování zůstává
# jen proto, aby se neposunula náhodná řada a ostatní data zůstala stejná jako ve verzi 1.
for _ in range(70):
    random.randint(0, 9)

FIRMY = {
    "F01": ("Lipová Development s.r.o.", "stavebník"),
    "F02": ("STAVOS Praha s.r.o.", "hlavní zhotovitel"),
    "F03": ("Zemní práce Kratochvíl s.r.o.", "subdodavatel – zemní práce"),
    "F04": ("Betonstav Dvořák s.r.o.", "subdodavatel – železobeton a zdění"),
    "F05": ("Střechy Horák s.r.o.", "subdodavatel – střecha"),
    "F06": ("Instalace Beneš s.r.o.", "subdodavatel – ZTI a ÚT"),
    "F07": ("Elektro Pokorný s.r.o.", "subdodavatel – elektro"),
    "F08": ("Fasády Malý s.r.o.", "subdodavatel – okna a fasáda"),
    "F09": ("Inženýring Veselá s.r.o.", "technický dozor stavebníka a koordinace BOZP"),
    "F10": ("Atelier Lipa s.r.o.", "projektant / autorský dozor"),
}

OSOBY = [
    ("O01", "Petr Novotný", "stavbyvedoucí", "F02"),
    ("O02", "Jan Svoboda", "mistr", "F02"),
    ("O03", "Ing. Eva Veselá", "technický dozor stavebníka (TDS)", "F09"),
    ("O04", "Ing. arch. Tomáš Lipa", "autorský dozor (AD)", "F10"),
    ("O05", "Martin Král", "koordinátor BOZP", "F09"),  # nesmí být zaměstnanec zhotovitele (§ 14 odst. 2 zák. 309/2006 Sb.)
    ("O06", "Karel Kratochvíl", "vedoucí party", "F03"),
    ("O07", "Josef Dvořák", "vedoucí party", "F04"),
    ("O08", "Lukáš Horák", "vedoucí party", "F05"),
    ("O09", "David Beneš", "vedoucí party", "F06"),
    ("O10", "Roman Pokorný", "vedoucí party", "F07"),
    ("O11", "Milan Malý", "vedoucí party", "F08"),
    ("O12", "Jana Marková", "zástupce stavebníka", "F01"),
]
JMENO = {o[0]: o[1] for o in OSOBY}

# kód, název, firma, počet prac. dní, venkovní?, betonáž?, závislost
ETAPY = [
    ("E01", "Zařízení staveniště a zemní práce", "F03", 14, True, False, None),
    ("E02", "Základy a spodní stavba", "F04", 22, True, True, "E01"),
    ("E03", "Hrubá stavba 1.–4. NP", "F04", 40, True, True, "E02"),
    ("E04", "Plochá střecha", "F05", 16, True, False, "E03"),
    ("E05", "Hrubé rozvody TZB", "F06", 35, False, False, "E03:50"),
    ("E06", "Okna a zateplení fasády", "F08", 30, True, False, "E04"),
    ("E07", "Vnitřní omítky a SDK", "F02", 30, False, False, "E05"),
]
NAZEV_ETAPY = {e[0]: e[1] for e in ETAPY}
DRUHA_FIRMA = {"E05": "F07"}
PRACOVNICI = {"E01": 5, "E02": 8, "E03": 12, "E04": 6, "E05": 4, "E06": 7, "E07": 6}
MECHANIZACE = {"E01": "rypadlo JCB 3CX, 2× nákladní auto Tatra", "E02": "autodomíchávač, čerpadlo betonu",
               "E03": "věžový jeřáb Liebherr", "E04": "věžový jeřáb Liebherr", "E05": "",
               "E06": "fasádní lešení, stavební výtah", "E07": "omítací stroj PFT G4"}
POPISY = {
    "E01": ["Vytyčení stavby, osazení buněk a oplocení staveniště", "Výkop stavební jámy, odvoz zeminy {q} m3",
            "Výkop rýh pro základové pasy {q} m3", "Hutnění pláně, zřízení dočasné příjezdové komunikace"],
    "E02": ["Podkladní beton pod základovou deskou {q} m3", "Ležatá kanalizace pod deskou {q} m",
            "Armování základové desky", "Betonáž základové desky {q} m3", "Hydroizolace spodní stavby {q} m2"],
    "E03": ["Zdění obvodových stěn {np}, {q} m2", "Bednění a armování stropní desky nad {np}",
            "Betonáž stropní desky nad {np}, {q} m3", "Betonáž věnců a sloupů {np}, {q} m3",
            "Zdění vnitřních příček {np}, {q} m2"],
    "E04": ["Spádové vrstvy ploché střechy {q} m2", "Parozábrana a tepelná izolace střechy {q} m2",
            "Pokládka hydroizolační fólie PVC {q} m2", "Osazení střešních vpustí, oplechování atik {q} m"],
    "E05": ["Rozvody kanalizace {np}, {q} m", "Rozvody vody PPR {np}, {q} m",
            "Rozvody ústředního topení {np}, {q} m", "Tlaková zkouška rozvodů vody {np}"],
    "E05b": ["Kabelové trasy elektroinstalace {np}, {q} m", "Osazení elektroinstalačních krabic {np}, {q} ks",
             "Montáž bytových rozvaděčů {np}"],
    "E06": ["Osazení oken {np}, {q} ks", "Lepení fasádního polystyrenu {q} m2",
            "Kotvení izolantu talířovými hmoždinkami {q} m2", "Armovací vrstva fasády {q} m2"],
    "E07": ["Strojní omítky {np}, {q} m2", "SDK podhledy {np}, {q} m2", "SDK předstěny v koupelnách {np}, {q} m2"],
}

poc = json.loads((RAW / "pocasi_praha_2025.json").read_text(encoding="utf-8"))["daily"]
POCASI = {date.fromisoformat(t): {"kod": k, "tmax": tx, "tmin": tn, "srazky": s, "vitr": v}
          for t, k, tx, tn, s, v in zip(poc["time"], poc["weather_code"], poc["temperature_2m_max"],
                                        poc["temperature_2m_min"], poc["precipitation_sum"], poc["wind_speed_10m_max"])}

def popis_pocasi(p):
    k = p["kod"]
    if k in (0, 1): return "jasno"
    if k == 2: return "polojasno"
    if k == 3: return "zataženo"
    if k in (45, 48): return "mlha"
    if 51 <= k <= 57: return "mrholení"
    if 71 <= k <= 77 or k in (85, 86): return "sněžení"
    if k >= 95: return "bouřka"
    return "déšť" if p["srazky"] >= 3 else "přeháňky"

def pracovni_dny():
    den = ZACATEK
    while den <= KONEC:
        if den.weekday() < 5 and den not in SVATKY:
            yield den
        elif den.weekday() == 5 and den.month >= 6 and random.random() < 0.35:
            yield den
        den += timedelta(days=1)

def podlazi(podil): return f"{min(4, 1 + int(podil * 4))}.NP"
def mnozstvi(text):
    if "m3" in text: return random.choice([6, 8, 12, 18, 24, 36, 48])
    if "ks" in text: return random.randint(6, 30)
    return random.choice([15, 20, 30, 40, 60, 80, 120, 150])

hotovo = {e[0]: 0.0 for e in ETAPY}
zahajeno, dokonceno = {}, {}
zaznamy, zapisy = [], []
cislo_listu = 0; zapis_id = 0

def muze_zacit(zav):
    if zav is None: return True
    if ":" in zav:
        kod, proc = zav.split(":")
        return hotovo[kod] >= next(e[3] for e in ETAPY if e[0] == kod) * int(proc) / 100
    return zav in dokonceno

def novy_zapis(den, lc, typ, popis, misto, kdo, termin=None, odstr=None, stav=""):
    global zapis_id; zapis_id += 1
    zapisy.append({"id_zapisu": f"Z{zapis_id:03d}", "cislo_listu": lc, "datum": den.isoformat(),
                   "typ_zapisu": typ, "popis": popis, "misto": misto, "zapsal": JMENO[kdo],
                   "termin_odstraneni": termin.isoformat() if termin else "",
                   "datum_odstraneni": odstr.isoformat() if odstr else "", "stav": stav})

VADY = [
    ("E02", "Nedostatečné krytí výztuže základové desky v ose B", "základová deska"),
    ("E03", "Odchylka svislosti obvodové stěny v ose 3 větší než 10 mm", "{np}"),
    ("E03", "Štěrkové hnízdo ve stropní desce", "strop nad {np}"),
    ("E03", "Chybějící prostup pro VZT dle projektu", "{np}"),
    ("E03", "Chybějící zábradlí na okraji stropní desky (BOZP)", "{np}"),
    ("E04", "Nedotažený spoj hydroizolační fólie u atiky", "střecha"),
    ("E04", "Netěsnost oplechování atiky – severní strana", "střecha"),
    ("E05", "Netěsný spoj rozvodu vody při tlakové zkoušce", "{np}, byt 2"),
    ("E05", "Kabelová trasa vedena mimo instalační zónu", "{np}, byt 5"),
    ("E06", "Poškozený rám okna při montáži", "{np}, byt 3"),
    ("E06", "Nedodržen přesah fasádních desek u nároží", "jižní fasáda"),
    ("E07", "Trhliny v omítce u rohu okna", "{np}, byt 4"),
]
pouzite_vady = set()

for den in pracovni_dny():
    p = POCASI[den]; aktivni = []
    for kod, nazev, firma, delka, venku, beton, zav in ETAPY:
        if kod in dokonceno: continue
        if kod not in zahajeno and muze_zacit(zav): zahajeno[kod] = den
        if kod in zahajeno: aktivni.append((kod, firma, delka, venku, beton))
    if not aktivni: continue
    cislo_listu += 1
    leto = den.month in (6, 7, 8)
    doba = random.choice(["6:30–17:00", "7:00–17:00"]) if leto else "7:00–15:30"
    zapsal = "O02" if random.random() < 0.25 else "O01"
    teplota = round(p["tmin"] + (p["tmax"] - p["tmin"]) * 0.3, 1)
    for kod, firma, delka, venku, beton in aktivni:
        np_ = podlazi(hotovo[kod] / delka)
        firmy_etapy = [(firma, kod)] + ([(DRUHA_FIRMA[kod], kod + "b")] if kod in DRUHA_FIRMA else [])
        if venku and p["srazky"] >= 8:
            prirustek, text, koef = 0.0, "Práce přerušeny z důvodu silného deště, úklid staveniště a údržba strojů", 0.3
        elif beton and p["tmin"] < -1:
            prirustek, text, koef = 0.5, "Betonáž odložena kvůli nízkým teplotám, pokračuje bednění a armování", 0.8
        else:
            prirustek, text = (0.5 if (venku and p["srazky"] >= 3) else 1.0), None
            koef = 0.7 if prirustek < 1 else 1.0
        for f, klic in firmy_etapy:
            if text is None:
                vzor = random.choice(POPISY[klic]); popis = vzor.format(np=np_, q=mnozstvi(vzor))
                if prirustek < 1: popis += " – omezeno deštěm"
            else: popis = text
            lidi = max(1, round(PRACOVNICI[kod] * koef + random.randint(-1, 2)))
            mech = MECHANIZACE[kod]
            if kod in ("E02", "E03") and "Betonáž" in popis and "autodomíchávač" not in mech:
                mech = (mech + ", " if mech else "") + "autodomíchávač, čerpadlo betonu"
            zaznamy.append({"cislo_listu": cislo_listu, "datum": den.isoformat(), "pracovni_doba": doba,
                            "pocasi": popis_pocasi(p), "teplota_c": str(teplota).replace(".", ","),
                            "etapa": NAZEV_ETAPY[kod], "firma": FIRMY[f][0], "pocet_pracovniku": str(lidi),
                            "mechanizace": mech, "popis_praci": popis, "zapsal": JMENO[zapsal]})
            if "Betonáž" in popis and "odložena" not in popis:
                novy_zapis(den, cislo_listu, "Kontrola TDS", "Převzata výztuž před betonáží, bez připomínek",
                           np_ if kod == "E03" else "základová deska", "O03", stav="uzavřeno")
        hotovo[kod] += prirustek
        if hotovo[kod] >= delka: dokonceno[kod] = den
    if den.weekday() == 2:
        zpoz = any(k not in dokonceno and k in zahajeno for k in ("E03", "E04")) and den.month >= 6
        novy_zapis(den, cislo_listu, "Kontrolní den",
                   "Kontrolní den – postup prací " + ("za harmonogramem, zhotovitel předloží opatření ke zrychlení" if zpoz else "odpovídá harmonogramu"),
                   "celá stavba", "O03", stav="uzavřeno")
    if random.random() < 0.07:
        novy_zapis(den, cislo_listu, "Kontrola BOZP",
                   random.choice(["Kontrola OOPP a lešení bez závad", "Upozornění na používání přileb v pracovním prostoru jeřábu",
                                  "Kontrola zajištění otvorů ve stropech bez závad"]), "staveniště", "O05", stav="uzavřeno")
    if random.random() < 0.04:
        novy_zapis(den, cislo_listu, "Zápis AD",
                   random.choice(["AD souhlasí se záměnou výrobce tepelné izolace za ekvivalent",
                                  "AD upřesňuje kotvení zábradlí lodžií dle detailu D12",
                                  "AD požaduje vzorek barvy fasády před realizací"]), "celá stavba", "O04", stav="uzavřeno")
    if random.random() < 0.13:
        moznosti = [v for v in VADY if v[0] in [a[0] for a in aktivni] and v[1] not in pouzite_vady]
        if moznosti:
            kod, popis, misto = random.choice(moznosti); pouzite_vady.add(popis)
            np_ = podlazi(hotovo[kod] / next(e[3] for e in ETAPY if e[0] == kod))
            termin = den + timedelta(days=random.choice([7, 10, 14]))
            odstr = den + timedelta(days=random.randint(3, 20))
            stav = "odstraněno"
            if odstr > KONEC: odstr, stav = None, "otevřeno"
            novy_zapis(den, cislo_listu, "Vada", popis, misto.format(np=np_), random.choice(["O03", "O03", "O01"]), termin, odstr, stav)

# ----- záměrné chyby
datum_listu = {r["cislo_listu"]: date.fromisoformat(r["datum"]) for r in zaznamy}
n = len(zaznamy); idx = list(range(n)); random.shuffle(idx); pouzite = iter(idx)
for _ in range(25):
    r = zaznamy[next(pouzite)]; dt = date.fromisoformat(r["datum"]); r["datum"] = f"{dt.day}.{dt.month}.{dt.year}"
r = zaznamy[next(pouzite)]; r["datum"] = r["datum"].replace("2025", "2052")
varianty = {"Betonstav Dvořák s.r.o.": ["BETONSTAV DVORAK sro", "Betonstav Dvořák", "Betonstav Dvořák, s. r. o."],
            "Zemní práce Kratochvíl s.r.o.": ["Zemni prace Kratochvil", "Kratochvíl – zemní práce"],
            "Instalace Beneš s.r.o.": ["Instalace Benes s.r.o.", "INSTALACE BENEŠ"],
            "Fasády Malý s.r.o.": ["Fasady Maly sro"], "Elektro Pokorný s.r.o.": ["Elektro Pokorny"]}
for _ in range(35):
    r = zaznamy[next(pouzite)]
    if r["firma"] in varianty: r["firma"] = random.choice(varianty[r["firma"]])
kody = {v: k for k, v in NAZEV_ETAPY.items()}
for _ in range(12):
    r = zaznamy[next(pouzite)]; r["etapa"] = kody[r["etapa"]]
for _ in range(6): zaznamy[next(pouzite)]["pocet_pracovniku"] = ""
for _ in range(4):
    r = zaznamy[next(pouzite)]; r["pocet_pracovniku"] = "cca " + r["pocet_pracovniku"]
zaznamy[next(pouzite)]["pocet_pracovniku"] = "-6"
r = zaznamy[next(pouzite)]; r["pocet_pracovniku"] = r["pocet_pracovniku"] + "0"
for _ in range(10):
    r = zaznamy[next(pouzite)]; r["teplota_c"] = r["teplota_c"] + " °C"
for _ in range(5): zaznamy[next(pouzite)]["zapsal"] = ""
for r in zaznamy:
    if "m3" in r["popis_praci"]: random.random()  # jen drží náhodnou řadu shodnou s verzí 1
    r["popis_praci"] = r["popis_praci"].replace("m3", "m³").replace("m2", "m²")
destive = sorted(c for c, dt in datum_listu.items() if POCASI[dt]["srazky"] >= 5)
for lc in random.sample(destive, min(6, len(destive))):
    for r in zaznamy:
        if r["cislo_listu"] == lc: r["pocasi"] = "jasno"
for i in random.sample(range(n), 4): zaznamy.insert(i + 1, dict(zaznamy[i]))
vady = [z for z in zapisy if z["typ_zapisu"] == "Vada"]
if len(vady) >= 4:
    v = vady[0]; v["termin_odstraneni"] = (date.fromisoformat(v["datum"]) - timedelta(days=5)).isoformat()
    for v in vady[1:3]: v["stav"], v["datum_odstraneni"] = "odstraněno", ""
    vady[3]["zapsal"] = "Ing. E. Veselá"
if len(zapisy) > 8:
    zapisy[5]["zapsal"] = "Pavel Černý"; zapisy[8]["typ_zapisu"] = ""
for z in random.sample(zapisy, 8):
    dt = date.fromisoformat(z["datum"]); z["datum"] = f"{dt.day}.{dt.month}.{dt.year}"

def uloz(nazev, radky):
    with open(RAW / nazev, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(radky[0].keys()), delimiter=";"); w.writeheader(); w.writerows(radky)

# od tohoto místa už se nic nelosuje
ICO = {fid: f"FIKT-{i:03d}" for i, fid in enumerate(FIRMY, start=1)}
uloz("denni_zaznamy.csv", zaznamy); uloz("zapisy_kontroly_vady.csv", zapisy)
preklad = str.maketrans("áčďéěíňóřšťúůýž", "acdeeinorstuuyz")
uloz("ucastnici.csv", [{"id_osoby": oid, "jmeno": jm, "role": role, "firma": FIRMY[f][0], "ico_firmy": ICO[f],
                       "role_firmy": FIRMY[f][1], "email": f"{jm.split()[-1].lower().translate(preklad)}@example.com",
                       "telefon": f"+420 000 000 {i:03d}"} for i, (oid, jm, role, f) in enumerate(OSOBY, start=101)])

def pridej(start, pocet):
    den, cnt = start, 0
    while True:
        if den.weekday() < 5 and den not in SVATKY:
            cnt += 1
            if cnt >= pocet: return den
        den += timedelta(days=1)
def dalsi(den):
    den += timedelta(days=1)
    while den.weekday() >= 5 or den in SVATKY: den += timedelta(days=1)
    return den
plan, konec_planu = {}, {}
for kod, nazev, firma, delka, *_, zav in ETAPY:
    if zav is None: start = ZACATEK
    elif ":" in zav:
        k, proc = zav.split(":"); start = pridej(plan[k], round(next(e[3] for e in ETAPY if e[0] == k) * int(proc) / 100) + 1)
    else: start = dalsi(konec_planu[zav])
    plan[kod] = start; konec_planu[kod] = pridej(start, delka)

wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Harmonogram"
ws["A1"] = "Harmonogram stavby – Rezidence Lipová, Praha (fiktivní stavba)"; ws["A1"].font = Font(bold=True, size=13)
ws["A2"] = "Verze 1.0 ze dne 20. 2. 2025"; ws.append([]); ws.append(["Kód", "Etapa", "Zhotovitel", "Plán zahájení", "Plán dokončení", "Délka (prac. dny)", "Navazuje na"])
for c in ws[4]: c.font = Font(bold=True)
for kod, nazev, firma, delka, *_, zav in ETAPY:
    ws.append([kod, nazev, FIRMY[firma][0], plan[kod], konec_planu[kod], delka, zav.replace(":50", " (od 50 %)") if zav else ""])
for row in ws.iter_rows(min_row=5, min_col=4, max_col=5):
    for c in row: c.number_format = "DD.MM.YYYY"
for col, w in zip("ABCDEFG", [6, 36, 32, 14, 15, 17, 14]): ws.column_dimensions[col].width = w
# druhý list: stav etap, jak ho ke konci období potvrdil stavbyvedoucí
ws2 = wb.create_sheet("Stav etap"); ws2.append(["Kód", "Stav", "Stav k datu"])
for kod in NAZEV_ETAPY:
    ws2.append([kod, "dokončeno" if kod in dokonceno else "probíhá" if kod in zahajeno else "nezahájeno", KONEC])
# třetí list: identifikace stavby
ws3 = wb.create_sheet("Stavba"); ws3.append(["ID stavby", "Název", "Místo", "Druh", "Stavebník", "Zhotovitel"])
ws3.append(["S01", "Rezidence Lipová", "Praha", "bytový dům, 4 NP, 24 bytů", FIRMY["F01"][0], FIRMY["F02"][0]])
for w in (ws2, ws3):
    for c in w[1]: c.font = Font(bold=True)
    for col in "ABCDEF": w.column_dimensions[col].width = 26
for c in ws2["C"][1:]: c.number_format = "DD.MM.YYYY"
wb.save(RAW / "harmonogram.xlsx")
skut = {k: {"plan_zahajeni": plan[k].isoformat(), "plan_dokonceni": konec_planu[k].isoformat(),
            "skut_zahajeni": zahajeno.get(k).isoformat() if k in zahajeno else None,
            "skut_dokonceni": dokonceno.get(k).isoformat() if k in dokonceno else None} for k in NAZEV_ETAPY}
print(f"Denní záznamy: {len(zaznamy)} řádků, {cislo_listu} listů; zápisy: {len(zapisy)}")
for k, v in skut.items(): print(k, v)
