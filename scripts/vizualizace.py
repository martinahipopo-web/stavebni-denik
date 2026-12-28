"""Vytvoří vizualizaci pro kap. 9: srážky + počet pracovníků (nahoře) a plán vs. skutečnost (dole).
Vstup: data/clean/denni_zaznamy.csv, nasazeni.csv, etapy.csv
Výstup: docs/vizualizace.png · Spuštění: python scripts/vizualizace.py
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "clean"
den = pd.read_csv(CLEAN / "denni_zaznamy.csv", sep=";", parse_dates=["datum"])
nas = pd.read_csv(CLEAN / "nasazeni.csv", sep=";")
etapy = pd.read_csv(CLEAN / "etapy.csv", sep=";", parse_dates=["plan_zahajeni", "plan_dokonceni", "prvni_den_praci", "posledni_den_praci", "stav_k_datu"])

# součet za den; když chybí všechny údaje, je výsledek prázdný (min_count=1), ne nula
skupiny = nas.groupby("cislo_listu")
den = den.merge(pd.DataFrame({
    "pracovnici": skupiny.pocet_pracovniku.sum(min_count=1),
    "neuplne": skupiny.pocet_pracovniku.apply(lambda s: s.isna().any()),
    "preruseno": skupiny.popis_praci.apply(lambda s: s.str.contains("přerušeny").any()),
    "omezeno": skupiny.popis_praci.apply(lambda s: s.str.contains("omezeno deštěm|odložena").any()),
}), left_on="cislo_listu", right_index=True)

CERVENA, ORANZOVA, SVETLA, MODRA, SEDA = "#c0392b", "#e59866", "#7fb3d5", "#1F4E79", "#95a5a6"
MESICE = {3: "březen", 4: "duben", 5: "květen", 6: "červen", 7: "červenec", 8: "srpen", 9: "září"}
plt.rcParams.update({"font.size": 11, "font.family": "DejaVu Sans"})
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.6, 9.6), gridspec_kw={"height_ratios": [1.1, 1]})

def osa_mesicu(ax):
    ax.set_xlim(pd.Timestamp("2025-02-27"), pd.Timestamp("2025-09-03"))
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: MESICE.get(mdates.num2date(x).month, "") if mdates.num2date(x).month < 9 else ""))
    for t in ax.get_xticklabels(): t.set_ha("left")

# ----- nahoře: srážky a pracovníci
barvy = [CERVENA if p else ORANZOVA if o else SVETLA for p, o in zip(den.preruseno, den.omezeno)]
ax1.bar(den.datum, den.srazky_mm, width=1.2, color=barvy)
ax1.axhline(8, color=CERVENA, ls="--", lw=1)
ax1.set_ylabel("srážky (mm)"); ax1.set_ylim(0, 25); ax1.grid(axis="y", alpha=0.3)
twin = ax1.twinx()
twin.plot(den.datum, den.pracovnici.where(~den.neuplne), color=MODRA, lw=1.5)  # neúplný den křivku přeruší
castecne = den[den.neuplne & den.pracovnici.notna()]
twin.plot(castecne.datum, castecne.pracovnici, "o", mfc="white", mec=MODRA, ms=5)
twin.set_ylabel("počet pracovníků"); twin.set_ylim(0, 25)
ax1.set_title("Srážky a počet pracovníků na stavbě", fontweight="bold")
osa_mesicu(ax1)
ax1.legend(handles=[Patch(color=CERVENA, label=f"srážky, práce přerušeny ({den.preruseno.sum()} dní)"),
                    Patch(color=ORANZOVA, label=f"srážky, práce omezeny ({den.omezeno.sum()} dní)"),
                    Patch(color=SVETLA, label="srážky bez vlivu na práce"),
                    Line2D([], [], color=CERVENA, ls="--", lw=1, label="8 mm = přerušení venkovních prací"),
                    Line2D([], [], color=MODRA, lw=1.5, label="počet pracovníků (pravá osa)"),
                    Line2D([], [], color=MODRA, marker="o", mfc="white", ls="", label="neúplný údaj (součet známých)")],
           loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=2, fontsize=9.5, frameon=False)

# ----- dole: plán a skutečnost, stav etapy se čte z dat
nazvy = {"E01": "E01 Zemní práce", "E02": "E02 Základy", "E03": "E03 Hrubá stavba", "E04": "E04 Střecha",
         "E05": "E05 Rozvody TZB", "E06": "E06 Okna, fasáda", "E07": "E07 Omítky, SDK"}
den1 = pd.Timedelta(days=1)  # pruh zahrnuje i poslední den
for i, e in enumerate(etapy.itertuples()):
    hotovo = e.stav == "dokončeno"
    ax2.barh(i - 0.19, e.plan_dokonceni - e.plan_zahajeni + den1, left=e.plan_zahajeni, height=0.34, color=SEDA)
    ax2.barh(i + 0.19, e.posledni_den_praci - e.prvni_den_praci + den1, left=e.prvni_den_praci, height=0.34,
             color=MODRA if hotovo else "#a9c4dd", hatch=None if hotovo else "///", edgecolor=MODRA, lw=0.5)
ax2.set_yticks(range(len(etapy))); ax2.set_yticklabels([nazvy[k] for k in etapy.kod_etapy]); ax2.invert_yaxis()
ax2.grid(axis="x", alpha=0.3); ax2.set_axisbelow(True); osa_mesicu(ax2)
ax2.set_title("Harmonogram: plán a skutečnost", fontweight="bold")
k_datu = etapy.stav_k_datu.iloc[0]
ax2.legend(handles=[Patch(color=SEDA, label="plán"), Patch(color=MODRA, label="skutečnost, dokončeno"),
                    Patch(fc="#a9c4dd", ec=MODRA, hatch="///", label=f"skutečnost, probíhá k {k_datu.day}. {k_datu.month}.")],
           loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=3, fontsize=9.5, frameon=False)
fig.tight_layout(h_pad=1.5)
out = ROOT / "docs" / "vizualizace.png"; fig.savefig(out, dpi=200)
print(f"Uloženo {out}")
