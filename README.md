# COVID-19 epidemiological analysis

Historical analysis of the Our World in Data (OWID) COVID-19 dataset. The project computes standard surveillance measures from country-day records: incidence and mortality, case fatality, growth and doubling time, reported-case attack rates, hospital and ICU burden, and excess mortality relative to reported COVID-19 deaths.

OWID stopped updating the GitHub extract on **19 August 2024**. This repository treats that file as a closed historical snapshot, not a live feed.

## Data source and citation

| Item | Detail |
| --- | --- |
| Dataset | [`owid-covid-data.csv`](https://github.com/owid/covid-19-data/blob/master/public/data/owid-covid-data.csv) |
| Codebook | [`owid-covid-codebook.csv`](https://github.com/owid/covid-19-data/blob/master/public/data/owid-covid-codebook.csv) |
| Rows | One location per day |
| Columns | 67 |
| Snapshot commit | [`dc00e7296b17ab5548092c9e388b6fac6751f095`](https://github.com/owid/covid-19-data/commit/dc00e7296b17ab5548092c9e388b6fac6751f095) |
| Last data update | 19 August 2024 |
| Series end | 14 August 2024 |
| Coverage in this snapshot | 429,435 rows, 255 locations (including OWID aggregates) |

Please cite the dataset as:

> Edouard Mathieu, Hannah Ritchie, Lucas Rodés-Guirao, Cameron Appel, Charlie Giattino, Joe Hasell, Bobbie Macdonald, Saloni Dattani, Diana Beltekian, Esteban Ortiz-Ospina and Max Roser (2020) — "Coronavirus Pandemic (COVID-19)". Published online at OurWorldInData.org. Retrieved from https://ourworldindata.org/coronavirus

If you use vaccination fields, also cite Mathieu et al., *Nature Human Behaviour* (2021), https://doi.org/10.1038/s41562-021-01122-8. If you use testing fields, also cite Hasell et al., *Scientific Data* (2020), https://doi.org/10.1038/s41597-020-00688-8.

OWID data are released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Third-party series inside the file keep their original licenses; the codebook lists the source of each column.

Confirmed cases and deaths in this snapshot come from the WHO COVID-19 dashboard. Hospital and ICU series cover a subset of countries. Testing updates stopped on 23 June 2022.

## Measures

### Direct from the file

These columns are used as published (definitions in the codebook):

- Confirmed cases and deaths: `total_cases`, `new_cases`, `new_cases_smoothed`, `total_deaths`, `new_deaths`, `new_deaths_smoothed`, and the per-million versions
- Reproduction rate: `reproduction_rate`
- Hospital and ICU occupancy and weekly admissions
- Testing volume, `positive_rate`, `tests_per_case`
- Vaccination coverage
- Policy stringency: `stringency_index`
- Population and contextual covariates (`median_age`, `aged_65_older`, `hospital_beds_per_thousand`, and others)
- Excess mortality: `excess_mortality`, `excess_mortality_cumulative`, `excess_mortality_cumulative_absolute`, `excess_mortality_cumulative_per_million`

OWID aggregates (World, continents, income groups) use `iso_code` values that start with `OWID_`. Country comparisons should drop those rows; `covid_epi.country_rows` does that.

### Derived in this repository

Implemented in `src/covid_epi/metrics.py`:

| Measure | Definition | Notes |
| --- | --- | --- |
| Crude CFR | `total_deaths / total_cases` | Sensitive to testing and to the delay from infection to death |
| Lagged CFR | `total_deaths_t / total_cases_{t-lag}` | Default lag 14 days |
| Growth rate | `ln(I_t / I_{t-1})` on smoothed incidence | Uses `new_cases_smoothed` or a 7-day mean |
| Doubling time | `ln(2) / r` when `r > 0` | Undefined while incidence is flat or falling |
| Attack rate | `total_cases / population` | Reported cases, not infections |
| Hospitalization ratio | `weekly_hosp_admissions / 7-day sum of new_cases` | Limited country coverage |
| ICU ratio | `icu_patients / hosp_patients` | Occupancy stocks, same day |
| Excess vs reported deaths | `excess_mortality_cumulative_absolute / total_deaths` | All-cause excess vs COVID-attributed deaths |
| Hospital pressure | `hosp_patients / estimated total beds` | COVID patients as a share of *all* hospital beds |

## Limitations

This is an ecological, country-day analysis of reported surveillance data.

- **No age-specific rates.** `median_age` and `aged_65_older` are country covariates. They can be used for stratification or regression, not for age-standardized incidence, mortality, or CFR.
- **No individual-level data.** There are no line lists, onset dates, or survival times. Lags are population-level approximations.
- **No seroprevalence.** Infection prevalence and the infection fatality rate (IFR) cannot be estimated from this file. Reported-case attack rates and CFR are not substitutes.
- **Uneven ascertainment.** Testing intensity, case definitions, and death coding differ by country and over time. Cross-country ranking of crude rates is fragile.
- **Incomplete hospital, testing, and excess-mortality coverage.** Many locations never reported these series.
- **Hospital pressure uses a static bed covariate.** `hospital_beds_per_thousand` is not a daily count of staffed beds.
- **OWID revisions and smoothing.** Negative daily changes from source corrections are stored as missing; 7-day smoothed series inherit those gaps.
- **WHO weekly reporting.** In March 2023 OWID replaced the full case and death history with WHO data. Many locations report weekly, so `new_cases` can be 0 on intervening days and jump on the reporting day. Prefer `new_cases_smoothed` or 7-day windows for growth rates and hospitalization ratios.

## Repository structure

```
.
├── data/
│   ├── download_owid.py      # fetch the pinned CSV and codebook
│   ├── raw/                  # downloaded files (gitignored)
│   └── processed/            # analysis tables (gitignored)
├── src/covid_epi/            # loaders and metric functions
├── notebooks/
│   └── 01_exploratory.ipynb  # load the snapshot and demo metrics
├── reports/figures/          # charts written by notebooks
├── tests/                    # unit tests (no network, no large CSV)
├── pyproject.toml
├── requirements.txt
├── LICENSE
└── README.md
```

## Reproduce

Python 3.10 or newer.

```bash
git clone https://github.com/Samwyx/covid-epidemiology-analysis.git
cd covid-epidemiology-analysis

python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .

python data/download_owid.py
pytest
jupyter notebook notebooks/01_exploratory.ipynb
```

`python data/download_owid.py` downloads from the pinned GitHub commit and checks SHA-256 hashes:

- `owid-covid-data.csv`: `8473d0f0fdf962e1ffbd5b85b18726fc96a49bab109e271186c339725a12b10c`
- `owid-covid-codebook.csv`: `d7e681ccf6694c0020b3936ef9d28004e0eeb904909fde07494ed9adf756067c`

The raw CSV is about 94 MB and is not committed. Re-running the download is a no-op when the local hashes already match. Use `--force` to fetch again.

## License

Code in this repository is released under the MIT License. See [LICENSE](LICENSE). The OWID dataset remains under CC BY 4.0 and the terms of its upstream sources.
