"""Static what-if: remove every retirement granted through a moratoria.

All assumptions live in SCENARIOS. Each scenario sets two numbers:

- survivor_overlap: 1 means a moratoria retiree who also holds a survivor pension keeps that
  pension and stays covered. The data say how many retirees of each age also hold a pension, but
  not whether their retirement came from a moratoria, so the age-specific rate of all retirees is
  applied to moratoria retirees. 0 means nobody keeps any benefit.
- puam_takeup: share of people who lose all coverage and are 65 or older (the PUAM age) who take
  the Pension Universal para el Adulto Mayor instead. People aged 60-64 cannot.

Nothing else changes: the same people, the same benefit amounts, no change in how much anyone
contributed. That is what makes it a scenario and not a forecast.
"""
import pandas as pd

PUAM_AGE = 65
SCENARIOS = {
    "A. No moratoria, no fallback": {"survivor_overlap": 0.0, "puam_takeup": 0.0},
    "B. Keep survivor pensions": {"survivor_overlap": 1.0, "puam_takeup": 0.0},
    "C. B + half take PUAM": {"survivor_overlap": 1.0, "puam_takeup": 0.5},
    "D. B + all take PUAM": {"survivor_overlap": 1.0, "puam_takeup": 1.0},
}


def coverage_scenario(cov, survivor_overlap, puam_takeup):
    """People covered by any benefit, by age, if moratoria retirements did not exist."""
    out = cov[["age", "population", "covered", "ret_only_moratoria"]].copy()
    overlap_rate = survivor_overlap * cov["pension_and_ret"] / cov["ret_total"]
    out["lose_all"] = cov["ret_only_moratoria"] * (1 - overlap_rate)
    out["to_puam"] = out["lose_all"] * puam_takeup * (cov["age"] >= PUAM_AGE)
    out["covered_scenario"] = out["covered"] - out["lose_all"] + out["to_puam"]
    out["rate_actual"] = out["covered"] / out["population"]
    out["rate_scenario"] = out["covered_scenario"] / out["population"]
    return out


def rate(frame, column, lo=60, hi=90):
    f = frame[(frame["age"] >= lo) & (frame["age"] <= hi)]
    return f[column].sum() / f["population"].sum()


def fiscal_scenario(by_age, mass, puam, gdp):
    """Monthly saving from removing all moratoria benefits (retirement and derived survivor
    pensions) net of new PUAM payments, scaled to the benefit counts of the latest month.

    PUAM recipients in the latest month = moratoria retirement benefits x (people moved to PUAM /
    people with only a moratoria retirement) in the coverage table.
    """
    share_to_puam = by_age["to_puam"].sum() / by_age["ret_only_moratoria"].sum()
    new_puam = share_to_puam * mass["moratoria_retirement_benefits"]
    gross = mass["moratoria_mass"]
    puam_cost = new_puam * puam["puam_mean"]
    net = gross - puam_cost
    share_of_mass = net / mass["sipa_mass"]
    return {"new_puam_benefits": new_puam, "gross_saving_month": gross,
            "puam_cost_month": puam_cost, "net_saving_month": net,
            "net_share_of_sipa_mass": share_of_mass,
            "net_saving_gdp": share_of_mass * gdp["pension_spending_gdp"]}


def run_all(cov, mass, puam, gdp, scenarios=SCENARIOS):
    rows, ages = [], []
    rows.append({"scenario": "Actual (with moratoria)", "coverage_60_90": rate(cov, "covered"),
                 "coverage_65_90": rate(cov, "covered", 65),
                 "coverage_60_64": rate(cov, "covered", 60, 64)})
    for name, p in scenarios.items():
        s = coverage_scenario(cov, **p)
        row = {"scenario": name, **p,
               "coverage_60_90": rate(s, "covered_scenario"),
               "coverage_65_90": rate(s, "covered_scenario", 65),
               "coverage_60_64": rate(s, "covered_scenario", 60, 64),
               "people_losing_all_coverage": s["lose_all"].sum() - s["to_puam"].sum()}
        row.update(fiscal_scenario(s, mass, puam, gdp))
        rows.append(row)
        ages.append(s.assign(scenario=name))
    return pd.DataFrame(rows), pd.concat(ages, ignore_index=True)
