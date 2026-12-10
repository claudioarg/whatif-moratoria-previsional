"""Checks on the downloaded bulletin. Skipped if data/ has not been downloaded."""
from pathlib import Path

import pytest

from moratoria.data import benefit_mass, benefits_by_year, coverage_by_age, url

DATA = Path(__file__).parents[1] / "data"
needs_data = pytest.mark.skipif(not (DATA / "indicadores.xlsx").exists(), reason="run run.py first")


def test_url():
    assert url("pnc", "09-2026").endswith("estadisticas_de_seguridad_social_pnc_09-2026.xlsx")


@needs_data
def test_history_adds_up():
    h = benefits_by_year(DATA)
    assert (abs(h["with_moratoria"] + h["without_moratoria"] - h["total"]) < 1).all()
    assert h.loc[h["year"] == 2001, "with_moratoria"].iloc[0] == 0


@needs_data
def test_coverage_table_consistent():
    c = coverage_by_age(DATA)
    assert c["age"].tolist() == list(range(60, 91))
    assert (c["ret_only_moratoria"] + c["ret_without_moratoria"] == c["ret_total"]).all()
    assert (c["pension_and_ret"] <= c["ret_total"]).all()


@needs_data
def test_moratoria_block_inside_total():
    m = benefit_mass(DATA)
    assert 0 < m["moratoria_mass"] < m["sipa_mass"]
    assert m["moratoria_retirement_benefits"] + m["moratoria_pension_benefits"] == m["moratoria_benefits"]
