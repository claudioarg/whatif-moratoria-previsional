import pandas as pd
import pytest

from moratoria.model import coverage_scenario, fiscal_scenario, rate, run_all


def toy():
    # two ages: 62 (below PUAM age) and 70
    return pd.DataFrame({
        "age": [62, 70], "population": [100.0, 100.0], "covered": [60.0, 90.0],
        "ret_only_moratoria": [40.0, 50.0], "ret_total": [50.0, 80.0],
        "pension_and_ret": [10.0, 20.0],
    })


MASS = {"moratoria_mass": 1000.0, "sipa_mass": 4000.0, "moratoria_retirement_benefits": 90.0}
PUAM = {"puam_mean": 5.0}
GDP = {"pension_spending_gdp": 0.08}


def test_no_fallback_removes_all_moratoria_only_retirees():
    s = coverage_scenario(toy(), 0.0, 0.0)
    assert s["covered_scenario"].tolist() == [20.0, 40.0]
    assert rate(s, "covered_scenario") == pytest.approx(0.30)


def test_survivor_overlap_uses_age_rate():
    s = coverage_scenario(toy(), 1.0, 0.0)
    # age 62: 40 * (1 - 10/50) = 32 lose; age 70: 50 * (1 - 20/80) = 37.5 lose
    assert s["lose_all"].tolist() == pytest.approx([32.0, 37.5])


def test_puam_only_from_65():
    s = coverage_scenario(toy(), 1.0, 1.0)
    assert s.loc[0, "to_puam"] == 0
    assert s.loc[1, "covered_scenario"] == pytest.approx(90.0)  # full take-up restores coverage


def test_fiscal_net_of_puam():
    s = coverage_scenario(toy(), 1.0, 1.0)
    f = fiscal_scenario(s, MASS, PUAM, GDP)
    new = 37.5 / 90.0 * 90.0
    assert f["new_puam_benefits"] == pytest.approx(new)
    assert f["net_saving_month"] == pytest.approx(1000.0 - 5.0 * new)
    assert f["net_saving_gdp"] == pytest.approx((1000.0 - 5.0 * new) / 4000.0 * 0.08)


def test_more_fallback_means_more_coverage_and_less_saving():
    summary, _ = run_all(toy(), MASS, PUAM, GDP)
    scen = summary.iloc[1:]
    assert summary.loc[0, "coverage_60_90"] == pytest.approx(0.75)
    assert (scen["coverage_60_90"] <= 0.75 + 1e-12).all()
    d = scen.iloc[1:]  # B, C, D: same overlap, rising take-up
    assert d["coverage_60_90"].is_monotonic_increasing
    assert d["net_saving_month"].is_monotonic_decreasing
