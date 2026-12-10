# What if Argentina's pension moratoria had not existed?

A transparent scenario model. It takes today's stock of pensioners, removes every benefit granted
through a moratoria (the plans that let people retire without the full 30 years of contributions,
by paying the missing years in instalments deducted from the benefit), and asks two things:

1. How many people aged 60 to 90 would have no pension at all?
2. How much would the national pension system (SIPA) pay out less, net of the people who would fall
   back on the Pension Universal para el Adulto Mayor (PUAM)?

**This is a scenario, not a forecast and not a causal estimate.** It holds everything else fixed:
the same people, the same benefit amounts, and the same contribution histories. In a world without
moratoria, people would have behaved differently (some would have contributed more, some would have
worked longer, other programmes would have grown). The model does not try to capture that. It
describes the size of what the moratoria do today; it does not say whether they are good or bad
policy.

**Short answer.** In September 2026, 4.39 million of the 7.26 million SIPA benefits (60.4%) came
from a moratoria, and they were 40.2% of the gross monthly benefit mass.
Without them, coverage of people aged 60 to 90 falls from 84.6% to between 35.6% and 77.5%,
depending on how many keep a survivor pension and how many take the PUAM. The net saving ranges
from about 2.3% of GDP (nobody falls back on anything) to about 1.2% of GDP (everyone 65 or older
takes the PUAM).

## Data

All from the [Boletin Estadistico de la Seguridad Social](https://www.argentina.gob.ar/trabajo/seguridadsocial/bess)
(Direccion Nacional de Politicas de la Seguridad Social, based on ANSES data), edition with data to
September 2026, downloaded by `run.py` on 10 Dec 2026:

| File | Table | Used for |
|---|---|---|
| [pasivos](https://www.argentina.gob.ar/sites/default/files/estadisticas_de_seguridad_social_pasivos_09-2026.xlsx) | 2.3.1 | SIPA benefits with and without moratoria, 2001 to September 2026 |
| pasivos | 2.3.8 | benefits and gross monthly benefit mass by regime, September 2026 |
| [indicadores](https://www.argentina.gob.ar/sites/default/files/estadisticas_de_seguridad_social_indicadores_09-2026.xlsx) | 4.3.5 | people aged 60 to 90 by single age and type of benefit, with INDEC population estimates, June 2025 |
| indicadores | 4.4.3, 4.4.4 | ANSES contributory pension spending in pesos and as a share of GDP, 2025 |
| [pnc](https://www.argentina.gob.ar/sites/default/files/estadisticas_de_seguridad_social_pnc_09-2026.xlsx) | 3.7 | mean PUAM payment, September 2026 |

Raw files go to `data/` (gitignored, about 9 MB).

## Assumptions (all in [`moratoria/model.py`](moratoria/model.py))

- **Who loses coverage.** Table 4.3.5 counts people whose only retirement benefit comes from a
  moratoria (3,725,211 people aged 60 to 90 in June 2025). Without moratoria they lose that
  retirement.
- **Survivor pensions** (`survivor_overlap`). Some of them also hold a survivor pension and would
  still be covered. The table says, for each age, how many retirees also hold a pension, but not
  whether their retirement came from a moratoria. With `survivor_overlap = 1`, the age-specific
  share of all retirees who also hold a pension is applied to moratoria retirees. With 0, nobody
  keeps anything.
- **PUAM fallback** (`puam_takeup`). The PUAM is paid from age 65 to people with no other benefit.
  The take-up share applies only to people 65 or older who lost all coverage. People aged 60 to 64
  (mostly women, who can retire at 60) cannot get it.
- **Fiscal saving.** The whole moratoria block of the benefit mass in September 2026 (retirements
  and the survivor pensions derived from them) is removed. New PUAM payments are subtracted: the
  number of new PUAM recipients is the share moved to PUAM in the coverage table times the 3,835,613
  moratoria retirement benefits of September 2026, each paid the mean PUAM of ARS 420,295.
- **Share of GDP.** The net saving as a share of the SIPA benefit mass is multiplied by ANSES
  contributory pension spending as a share of GDP in 2025 (5.68%, own resources plus Treasury
  transfers, table 4.4.4). This assumes the moratoria share of the mass was the same in 2025 as in
  September 2026.

| Scenario | survivor_overlap | puam_takeup |
|---|---:|---:|
| A. No moratoria, no fallback | 0 | 0 |
| B. Keep survivor pensions | 1 | 0 |
| C. B + half take PUAM | 1 | 0.5 |
| D. B + all take PUAM | 1 | 1 |

## Results

From `results/scenarios.csv`. Coverage is people with any pension (SIPA, non-contributory, PUAM or
provincial and other non-SIPA schemes, each person counted once) divided by INDEC's population
estimate.

| Scenario | Coverage 60-90 | Coverage 65-90 | Coverage 60-64 | People with no benefit added | New PUAM recipients | Net saving, % of SIPA mass | Net saving, % of GDP |
|---|---:|---:|---:|---:|---:|---:|---:|
| Actual (with moratoria) | 84.6% | 95.4% | 54.4% | - | - | - | - |
| A. No moratoria, no fallback | 35.6% | 39.1% | 25.9% | 3,725,211 | 0 | 40.2% | 2.28% |
| B. Keep survivor pensions | 44.9% | 51.2% | 27.7% | 3,015,083 | 0 | 40.2% | 2.28% |
| C. B + half take PUAM | 61.2% | 73.3% | 27.7% | 1,777,160 | 1,274,611 | 30.5% | 1.73% |
| D. B + all take PUAM | 77.5% | 95.4% | 27.7% | 539,237 | 2,549,222 | 20.8% | 1.18% |

![Moratoria share and coverage by age](results/scenarios.png)

What the numbers say:

- **The moratoria are most of the system.** The share of SIPA benefits from a moratoria went from
  0.2% in 2005 to 31.1% in 2007, 51.1% in 2015 and 60.3% in September 2026 (left panel).
- **Coverage after 65 is mostly a moratoria result.** Without them and without any fallback,
  coverage of people aged 65 to 90 drops from 95.4% to 39.1%.
- **The PUAM can replace coverage after 65, but not the money.** If everyone 65 or older who lost
  everything took the PUAM (scenario D), coverage from 65 is back to 95.4% (in the right panel the
  blue line covers the black one after 65). But the 60-64 group, where coverage falls from 54.4% to
  27.7%, has no fallback at that age.
- **The saving shrinks with the fallback.** The gross moratoria mass is ARS 2.22 trillion a month;
  paying the PUAM to everyone eligible costs ARS 1.07 trillion a month, so the net saving falls from
  2.28% to 1.18% of GDP.

Inputs used are in [`results/inputs.json`](results/inputs.json), coverage by single age and
scenario in [`results/coverage_by_age.csv`](results/coverage_by_age.csv) and the benefit history in
[`results/benefits_by_year.csv`](results/benefits_by_year.csv).

## Limits and what the results do not show

- **No behaviour.** Without moratoria, people would have contributed, worked or saved differently,
  and Congress might have created other programmes. The model shows the size of the current stock,
  not what would have happened.
- **Different dates.** The coverage table is June 2025; the benefit mass and PUAM payment are
  September 2026; the GDP ratio is 2025. The fiscal result scales the coverage shares to September
  2026 counts.
- **Survivor-pension overlap is assumed, not observed.** The age-specific overlap of all retirees is
  applied to moratoria retirees. Scenario A (no overlap) is the bound on the other side.
- **Survivor pensions derived from moratoria retirements** are removed from spending, but their
  holders (people with only a pension) are not removed from coverage, because the data do not say
  which pensions come from a moratoria. This understates the coverage loss slightly.
- **Ages 60 to 90 only** for coverage. Coverage above 100% at some ages comes from the population
  estimates used in the bulletin; it is left as published.
- **PUAM is 80% of the minimum benefit** and the mean moratoria benefit is net of the instalment
  deduction, so the saving per person is the gap between two low payments, not a full pension.
- **GDP share is approximate.** It uses the bulletin's own spending-over-GDP ratio for 2025, which
  includes transfers to PAMI (INSSJyP) for pensioners. The nominal GDP implied by the bulletin is
  ARS 850 trillion for 2025.
- Not modelled: income tax, health insurance (PAMI) contributions withheld from benefits, provincial
  schemes, the timing of the moratoria laws (24.476, 26.970 and 27.705), or any long-run actuarial balance.

## How to run it

```bash
pip install -r requirements.txt
python run.py --download   # downloads the three bulletin files and rebuilds results/
pytest
```

To try other assumptions, edit `SCENARIOS` in `moratoria/model.py` and run `python run.py` again.
To use a newer bulletin, change `EDITION` in `moratoria/data.py` (for example `"12-2026"`).

Built with AI assistance.
