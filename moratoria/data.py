"""Download and parse the Boletin Estadistico de la Seguridad Social (BESS).

Publisher: Direccion Nacional de Politicas de la Seguridad Social, on the basis of ANSES data.
Page: https://www.argentina.gob.ar/trabajo/seguridadsocial/bess
"""
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests

EDITION = "09-2026"  # bulletin edition used (data to September 2026)
BASE = "https://www.argentina.gob.ar/sites/default/files/estadisticas_de_seguridad_social_{}_{}.xlsx"
FILES = ("pasivos", "pnc", "indicadores")


def url(name, edition=EDITION):
    return BASE.format(name, edition)


def download(folder, edition=EDITION):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        r = requests.get(url(name, edition), timeout=30)
        r.raise_for_status()
        (folder / f"{name}.xlsx").write_bytes(r.content)


def _sheet(folder, name, sheet):
    return pd.read_excel(Path(folder) / f"{name}.xlsx", sheet_name=sheet, header=None)


def _label(x):
    return str(x).strip().lower()


def benefits_by_year(folder):
    """Table 2.3.1: SIPA benefits paid (monthly average), with and without moratoria."""
    t = _sheet(folder, "pasivos", "2.3.1")
    assert "con moratoria" in _label(t.iloc[4, 2]) and "sin moratoria" in _label(t.iloc[4, 3])
    rows = []
    for _, r in t.iterrows():
        y = r[0]
        if isinstance(y, datetime):
            label, year = f"{y:%b %Y}", y.year
        elif isinstance(y, (int, float)) and 1990 < y < 2100:
            label, year = str(int(y)), int(y)
        else:
            continue
        rows.append({"period": label, "year": year, "total": r[1], "with_moratoria": r[2],
                     "without_moratoria": r[3]})
        if isinstance(y, datetime):
            break  # the last row of the first block is the latest month
    out = pd.DataFrame(rows)
    out["share_moratoria"] = out["with_moratoria"] / out["total"]
    return out


def benefit_mass(folder):
    """Table 2.3.8: benefits and gross monthly benefit mass (pesos), latest month.

    Returns totals for all SIPA and for the moratoria block of Law 24.241 (moratoria laws
    24.476, 26.970 and 27.705), split into retirement (jubilaciones) and survivor pensions.
    """
    t = _sheet(folder, "pasivos", "2.3.8")
    assert _label(t.iloc[3, 4]) == "beneficios" and "masa" in _label(t.iloc[3, 5])
    total = t.index[t[0].map(_label) == "total"][0]
    mor = t.index[t[1].map(_label).str.startswith("con moratoria")][0]
    out = {}
    for key, row in (("sipa", total), ("moratoria", mor)):
        out[f"{key}_benefits"] = float(t.iloc[row, 4])
        out[f"{key}_mass"] = float(t.iloc[row, 5])
        out[f"{key}_mean"] = float(t.iloc[row, 6])
        out[f"{key}_retirement_benefits"] = float(t.iloc[row, 7])
        out[f"{key}_pension_benefits"] = float(t.iloc[row, 10])
    return out


COVERAGE_COLS = ["age", "population", "ret_without_moratoria", "ret_only_moratoria",
                 "ret_total", "pension_and_ret", "pension_only", "pension_total",
                 "anses_total", "pnc", "puam", "noncontrib_total", "non_sipa", "covered"]


def coverage_by_age(folder):
    """Table 4.3.5: persons aged 60 to 90 by single age and type of benefit (June 2025).

    `covered` counts each person once even if they hold several benefits.
    """
    t = _sheet(folder, "indicadores", "4.3.5").dropna(how="all", axis=1)
    t.columns = range(t.shape[1])
    head = t.index[t[0].map(_label) == "edad"][0]
    labels = " | ".join(_label(x) for x in t.iloc[head:head + 3].to_numpy().ravel())
    for word in ("sólo con moratoria", "que también tienen jubilación", "puam", "total de"):
        assert word in labels, word
    body = t[t[0].map(lambda x: isinstance(x, (int, float)) and 60 <= x <= 90)]
    body = body.iloc[:, :len(COVERAGE_COLS)].astype(float)
    body.columns = COVERAGE_COLS
    body["age"] = body["age"].astype(int)
    return body.reset_index(drop=True)


def puam_mean(folder):
    """Table 3.7: mean PUAM payment (non-suspended benefits), latest month, pesos."""
    t = _sheet(folder, "pnc", "3.7")
    assert "haber medio" in _label(t.iloc[3, 5])
    rows = t[t[1].map(lambda x: isinstance(x, datetime))]
    last = rows.iloc[-1]
    return {"month": f"{last[1]:%b %Y}", "puam_mean": float(last[5]), "puam_benefits": float(last[4])}


def pension_spending_gdp(folder, year=2025):
    """Tables 4.4.3 and 4.4.4: ANSES contributory pension spending as share of GDP, and the
    nominal GDP the bulletin uses (implied by spending in pesos divided by spending over GDP)."""
    pesos = _sheet(folder, "indicadores", "4.4.3")
    ratio = _sheet(folder, "indicadores", "4.4.4")

    def year_col(t):
        r = t.index[t[0].map(_label) == "año"][0]
        return [c for c in t.columns if t.iloc[r, c] == year][0]

    cp, cr = year_col(pesos), year_col(ratio)
    totals = pesos.index[pesos[0].map(_label) == "total"]
    spending_pesos = (pesos.iloc[totals[0], cp] + pesos.iloc[totals[1], cp]) * 1e6
    total_ratio = ratio.iloc[ratio.index[ratio[0].map(_label) == "total"][0], cr]
    r = ratio.index[ratio[0].map(_label).str.startswith("previsional contributivo")][0]
    assert _label(ratio.iloc[r + 1, 1]) == "tesoro"
    return {"year": year, "gdp_pesos": spending_pesos / total_ratio,
            "pension_spending_gdp": float(ratio.iloc[r, cr] + ratio.iloc[r + 1, cr])}
