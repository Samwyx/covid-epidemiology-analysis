"""Epidemiological measures computed from country-day COVID-19 series.

Every function accepts array-like input (lists, NumPy arrays, or pandas Series)
and returns a NumPy array, or a pandas Series when the primary input is a Series.
Missing values and invalid denominators yield NaN rather than raising, which
matches how surveillance tables usually arrive: incomplete, revised, and
sometimes zero in the early days of an outbreak.
"""

from __future__ import annotations

from typing import Union

import numpy as np
import pandas as pd

ArrayLike = Union[pd.Series, np.ndarray, list, tuple]


def _as_series(values: ArrayLike, name: str | None = None) -> pd.Series:
    if isinstance(values, pd.Series):
        series = values.astype(float)
        if name is not None and series.name is None:
            series = series.rename(name)
        return series
    array = np.asarray(values, dtype=float)
    return pd.Series(array, name=name)


def _restore(result: pd.Series, original: ArrayLike) -> pd.Series | np.ndarray:
    if isinstance(original, pd.Series):
        restored = result.copy()
        restored.index = original.index
        restored.name = original.name
        return restored
    return result.to_numpy()


def _aligned_pair(
    left: ArrayLike, right: ArrayLike
) -> tuple[pd.Series, pd.Series, ArrayLike]:
    """Align two inputs. Prefer the left index when either side is a Series."""
    primary = left if isinstance(left, pd.Series) else right
    left_s = _as_series(left)
    right_s = _as_series(right)
    if isinstance(left, pd.Series) and isinstance(right, pd.Series):
        left_s, right_s = left_s.align(right_s, join="outer")
        primary = left_s
    elif isinstance(left, pd.Series):
        right_s.index = left_s.index
    elif isinstance(right, pd.Series):
        left_s.index = right_s.index
    return left_s, right_s, primary


def safe_divide(numerator: ArrayLike, denominator: ArrayLike) -> pd.Series | np.ndarray:
    """Divide, returning NaN wherever the denominator is missing, non-finite, or zero."""
    num, den, primary = _aligned_pair(numerator, denominator)
    result = pd.Series(np.nan, index=num.index, dtype=float)
    valid = np.isfinite(num) & np.isfinite(den) & (den != 0)
    result.loc[valid] = num.loc[valid] / den.loc[valid]
    return _restore(result, primary)


def rolling_mean(values: ArrayLike, window: int = 7, min_periods: int | None = None) -> pd.Series | np.ndarray:
    """Trailing rolling mean, used when a pre-smoothed OWID series is unavailable.

    Parameters
    ----------
    values:
        Daily counts or rates.
    window:
        Window length in observations (days, if the series is daily).
    min_periods:
        Minimum non-missing observations required. Defaults to ``window``.
    """
    if window < 1:
        raise ValueError("window must be >= 1")
    series = _as_series(values)
    required = window if min_periods is None else min_periods
    smoothed = series.rolling(window=window, min_periods=required).mean()
    return _restore(smoothed, values)


def crude_cfr(total_deaths: ArrayLike, total_cases: ArrayLike) -> pd.Series | np.ndarray:
    """Crude case fatality rate: cumulative deaths divided by cumulative cases.

    ``CFR_t = D_t / C_t``

    This is a ratio of reported counts, not a probability of death given
    infection. It is biased by testing intensity, delayed death reporting, and
    the lag between infection and death. Early in an outbreak it often looks
    high because deaths from earlier infections are counted against a still-small
    case total. Prefer :func:`lagged_cfr` when comparing severity over time.
    """
    deaths, cases, primary = _aligned_pair(total_deaths, total_cases)
    result = pd.Series(np.nan, index=deaths.index, dtype=float)
    valid = np.isfinite(deaths) & np.isfinite(cases) & (cases > 0) & (deaths >= 0)
    result.loc[valid] = deaths.loc[valid] / cases.loc[valid]
    return _restore(result, primary)


def lagged_cfr(
    total_deaths: ArrayLike,
    total_cases: ArrayLike,
    lag_days: int = 14,
) -> pd.Series | np.ndarray:
    """Lagged case fatality rate using cumulative counts.

    ``CFR_t = D_t / C_{t - lag}``

    Shifting the case series back by a typical infection-to-death delay
    (default 14 days) reduces the downward bias in crude CFR while incidence
    is still rising. The lag is a population-level approximation; it is not
    estimated from individual survival times, which this dataset does not
    contain.

    Parameters
    ----------
    lag_days:
        Number of observations to shift the case series. Must be >= 0.
        Assumes a daily series with one row per day.
    """
    if lag_days < 0:
        raise ValueError("lag_days must be >= 0")
    deaths, cases, primary = _aligned_pair(total_deaths, total_cases)
    lagged_cases = cases.shift(lag_days)
    result = pd.Series(np.nan, index=deaths.index, dtype=float)
    valid = (
        np.isfinite(deaths)
        & np.isfinite(lagged_cases)
        & (lagged_cases > 0)
        & (deaths >= 0)
    )
    result.loc[valid] = deaths.loc[valid] / lagged_cases.loc[valid]
    return _restore(result, primary)


def growth_rate(
    smoothed_incidence: ArrayLike,
    periods: int = 1,
) -> pd.Series | np.ndarray:
    """Exponential growth rate of a smoothed incidence series.

    ``r_t = ln(I_t / I_{t - periods}) / periods``

    ``I`` should already be smoothed (OWID ``new_cases_smoothed`` or
    :func:`rolling_mean`). Raw daily counts are too noisy, and zeros make the
    logarithm undefined. The result is a per-observation rate: for a daily
    series with ``periods=1``, ``r_t = 0.1`` means about 10% growth per day.

    In this OWID snapshot many case series follow WHO weekly reporting, so
    smoothed incidence is stepwise. ``periods=7`` is usually more stable than
    a one-day lag.

    Non-positive incidence yields NaN.
    """
    if periods < 1:
        raise ValueError("periods must be >= 1")
    incidence = _as_series(smoothed_incidence)
    previous = incidence.shift(periods)
    result = pd.Series(np.nan, index=incidence.index, dtype=float)
    valid = (
        np.isfinite(incidence)
        & np.isfinite(previous)
        & (incidence > 0)
        & (previous > 0)
    )
    result.loc[valid] = np.log(incidence.loc[valid] / previous.loc[valid]) / periods
    return _restore(result, smoothed_incidence)


def doubling_time(growth: ArrayLike) -> pd.Series | np.ndarray:
    """Days for incidence to double, given an exponential growth rate.

    ``T_d = ln(2) / r`` for ``r > 0``

    Undefined (NaN) when growth is missing, zero, or negative. During decline
    the analogous quantity is a halving time, ``ln(2) / |r|``, which this
    function does not return.
    """
    rate = _as_series(growth)
    result = pd.Series(np.nan, index=rate.index, dtype=float)
    valid = np.isfinite(rate) & (rate > 0)
    result.loc[valid] = np.log(2.0) / rate.loc[valid]
    return _restore(result, growth)


def attack_rate(
    cases: ArrayLike,
    population: ArrayLike,
    per: float = 1.0,
) -> pd.Series | np.ndarray:
    """Reported cumulative cases divided by population.

    ``AR = C / N * per``

    With ``per=1`` this is a proportion. Use ``per=100_000`` for cases per
    100,000 people. This is a reported-case attack rate, not infection
    prevalence: many infections were never tested, and this dataset has no
    seroprevalence measurements.
    """
    if per <= 0:
        raise ValueError("per must be > 0")
    cases_s, pop_s, primary = _aligned_pair(cases, population)
    result = pd.Series(np.nan, index=cases_s.index, dtype=float)
    valid = np.isfinite(cases_s) & np.isfinite(pop_s) & (pop_s > 0) & (cases_s >= 0)
    result.loc[valid] = cases_s.loc[valid] / pop_s.loc[valid] * per
    return _restore(result, primary)


def hospitalization_ratio(
    weekly_hosp_admissions: ArrayLike,
    new_cases: ArrayLike,
    window: int = 7,
) -> pd.Series | np.ndarray:
    """Weekly hospital admissions divided by new cases over the same window.

    OWID ``weekly_hosp_admissions`` is the count over the reporting date and
    the preceding 6 days. The denominator is therefore the trailing ``window``-day
    sum of ``new_cases``, not a single day's cases.

    Coverage is limited (about 46 countries) and admission criteria differ.
    """
    if window < 1:
        raise ValueError("window must be >= 1")
    admissions, cases, primary = _aligned_pair(weekly_hosp_admissions, new_cases)
    weekly_cases = cases.rolling(window=window, min_periods=window).sum()
    result = pd.Series(np.nan, index=admissions.index, dtype=float)
    valid = (
        np.isfinite(admissions)
        & np.isfinite(weekly_cases)
        & (weekly_cases > 0)
        & (admissions >= 0)
    )
    result.loc[valid] = admissions.loc[valid] / weekly_cases.loc[valid]
    return _restore(result, primary)


def icu_ratio(icu_patients: ArrayLike, hosp_patients: ArrayLike) -> pd.Series | np.ndarray:
    """Share of currently hospitalized COVID-19 patients who are in ICU.

    ``icu_patients / hosp_patients`` on the same day.

    Both series are occupancy stocks, not admissions. A rising ratio can mean
    more severe disease, tighter admission criteria for general wards, or both.
    """
    icu, hosp, primary = _aligned_pair(icu_patients, hosp_patients)
    result = pd.Series(np.nan, index=icu.index, dtype=float)
    valid = np.isfinite(icu) & np.isfinite(hosp) & (hosp > 0) & (icu >= 0)
    result.loc[valid] = icu.loc[valid] / hosp.loc[valid]
    return _restore(result, primary)


def excess_vs_reported_deaths(
    excess_deaths: ArrayLike,
    reported_covid_deaths: ArrayLike,
) -> pd.Series | np.ndarray:
    """Cumulative excess deaths divided by cumulative reported COVID-19 deaths.

    ``excess_mortality_cumulative_absolute / total_deaths``

    A ratio above 1 means all-cause excess mortality exceeded reported COVID-19
    deaths, which can reflect under-ascertainment, deaths from disrupted care,
    or both. A ratio below 1 can occur when reported COVID-19 deaths include
    people who would have died of other causes, or when excess-mortality
    baselines differ. Excess mortality is available for a subset of locations
    and periods.
    """
    excess, reported, primary = _aligned_pair(excess_deaths, reported_covid_deaths)
    result = pd.Series(np.nan, index=excess.index, dtype=float)
    valid = np.isfinite(excess) & np.isfinite(reported) & (reported > 0)
    result.loc[valid] = excess.loc[valid] / reported.loc[valid]
    return _restore(result, primary)


def hospital_pressure(
    hosp_patients: ArrayLike,
    hospital_beds_per_thousand: ArrayLike,
    population: ArrayLike,
) -> pd.Series | np.ndarray:
    """COVID-19 hospital occupancy relative to estimated total hospital beds.

    ``hosp_patients / (hospital_beds_per_thousand * population / 1000)``

    ``hospital_beds_per_thousand`` is a slow-moving country covariate, not a
    daily count of staffed beds. The ratio is a pressure proxy: COVID-19
    patients as a share of the *entire* hospital-bed stock, including beds
    used for other conditions. It is not COVID-ward occupancy.
    """
    if isinstance(hosp_patients, pd.Series):
        primary: ArrayLike = hosp_patients
        index = hosp_patients.index
    elif isinstance(hospital_beds_per_thousand, pd.Series):
        primary = hospital_beds_per_thousand
        index = hospital_beds_per_thousand.index
    elif isinstance(population, pd.Series):
        primary = population
        index = population.index
    else:
        primary = hosp_patients
        index = pd.RangeIndex(len(np.asarray(hosp_patients)))

    hosp = _as_series(hosp_patients)
    beds_per_k = _as_series(hospital_beds_per_thousand)
    pop = _as_series(population)
    hosp.index = index
    beds_per_k.index = index
    pop.index = index

    beds = beds_per_k * pop / 1000.0
    result = pd.Series(np.nan, index=index, dtype=float)
    valid = (
        np.isfinite(hosp)
        & np.isfinite(beds)
        & (beds > 0)
        & (hosp >= 0)
    )
    result.loc[valid] = hosp.loc[valid] / beds.loc[valid]
    return _restore(result, primary)
