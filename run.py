"""Rebuild every table and figure.  Usage: python run.py [--download]"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from moratoria.data import (EDITION, benefit_mass, benefits_by_year, coverage_by_age, download,
                            pension_spending_gdp, puam_mean)
from moratoria.model import SCENARIOS, run_all

ROOT = Path(__file__).parent
DATA, RESULTS = ROOT / "data", ROOT / "results"


def main():
    if "--download" in sys.argv or not (DATA / "indicadores.xlsx").exists():
        download(DATA)
    RESULTS.mkdir(exist_ok=True)

    history = benefits_by_year(DATA)
    cov = coverage_by_age(DATA)
    mass, puam, gdp = benefit_mass(DATA), puam_mean(DATA), pension_spending_gdp(DATA)
    summary, by_age = run_all(cov, mass, puam, gdp)

    history.to_csv(RESULTS / "benefits_by_year.csv", index=False)
    summary.to_csv(RESULTS / "scenarios.csv", index=False, float_format="%.4f")
    by_age.to_csv(RESULTS / "coverage_by_age.csv", index=False, float_format="%.4f")
    inputs = {"bulletin_edition": EDITION, **mass, **puam, **gdp,
              "moratoria_share_of_sipa_mass": mass["moratoria_mass"] / mass["sipa_mass"],
              "coverage_table": "June 2025, ages 60-90", "scenarios": SCENARIOS}
    (RESULTS / "inputs.json").write_text(json.dumps(inputs, indent=2, default=float))

    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    ax[0].plot(history["year"], 100 * history["share_moratoria"], marker="o", color="#3b6ea5")
    ax[0].set(title="SIPA benefits granted through a moratoria (% of all)", ylabel="%",
              xlabel="year (2026 = September)")
    ax[0].grid(alpha=0.3)
    first = by_age[by_age["scenario"] == next(iter(SCENARIOS))]
    ax[1].plot(first["age"], 100 * first["rate_actual"], color="black", lw=2, label="Actual")
    for name, color in zip(SCENARIOS, ["#c0392b", "#e67e22", "#27ae60", "#3b6ea5"]):
        s = by_age[by_age["scenario"] == name]
        ax[1].plot(s["age"], 100 * s["rate_scenario"], color=color, label=name)
    ax[1].axvline(65, color="grey", ls=":", lw=1)
    ax[1].set(title="Share of people with any pension, by age (June 2025)", xlabel="age",
              ylabel="%", ylim=(0, 105))
    ax[1].legend(fontsize=8, loc="lower right")
    ax[1].grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(RESULTS / "scenarios.png", dpi=130)

    print(history.tail(3).to_string(index=False))
    print(json.dumps({k: v for k, v in inputs.items() if k != "scenarios"}, indent=1, default=float))
    print(summary.T.to_string())


if __name__ == "__main__":
    main()
