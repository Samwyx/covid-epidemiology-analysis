"""Unit tests for epidemiological metric functions."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from covid_epi.metrics import (
    attack_rate,
    crude_cfr,
    doubling_time,
    excess_vs_reported_deaths,
    growth_rate,
    hospital_pressure,
    hospitalization_ratio,
    icu_ratio,
    lagged_cfr,
    rolling_mean,
    safe_divide,
)


def test_safe_divide_returns_nan_for_zero_and_missing():
    result = safe_divide([10, 5, 1, np.nan], [2, 0, np.nan, 4])
    np.testing.assert_allclose(result[0], 5.0)
    assert np.isnan(result[1])
    assert np.isnan(result[2])
    assert np.isnan(result[3])


def test_crude_cfr_matches_manual_ratio():
    cfr = crude_cfr([10, 0, 5], [100, 50, 0])
    np.testing.assert_allclose(cfr[0], 0.10)
    np.testing.assert_allclose(cfr[1], 0.0)
    assert np.isnan(cfr[2])


def test_crude_cfr_preserves_series_index():
    deaths = pd.Series([2.0, 4.0], index=["a", "b"], name="total_deaths")
    cases = pd.Series([10.0, 8.0], index=["a", "b"])
    cfr = crude_cfr(deaths, cases)
    assert isinstance(cfr, pd.Series)
    assert list(cfr.index) == ["a", "b"]
    np.testing.assert_allclose(cfr.to_numpy(), [0.2, 0.5])


def test_lagged_cfr_uses_earlier_case_counts():
    # Day index:     0    1    2    3    4
    cases = np.array([10, 20, 40, 80, 160], dtype=float)
    deaths = np.array([0, 1, 2, 4, 8], dtype=float)
    lagged = lagged_cfr(deaths, cases, lag_days=2)
    assert np.isnan(lagged[0])
    assert np.isnan(lagged[1])
    np.testing.assert_allclose(lagged[2], 2 / 10)
    np.testing.assert_allclose(lagged[3], 4 / 20)
    np.testing.assert_allclose(lagged[4], 8 / 40)


def test_lagged_cfr_rejects_negative_lag():
    with pytest.raises(ValueError, match="lag_days"):
        lagged_cfr([1], [1], lag_days=-1)


def test_growth_rate_and_doubling_time_recover_seven_day_doubling():
    # Incidence doubles every 7 days: I_t = 2^(t/7)
    days = np.arange(15)
    incidence = 100 * np.power(2.0, days / 7.0)
    rate = growth_rate(incidence, periods=1)
    expected_r = math.log(2.0) / 7.0
    np.testing.assert_allclose(rate[1:], expected_r, rtol=1e-12)
    td = doubling_time(rate)
    np.testing.assert_allclose(td[1:], 7.0, rtol=1e-12)


def test_growth_rate_nan_when_incidence_not_positive():
    rate = growth_rate([0.0, 10.0, 20.0])
    assert np.isnan(rate[0])
    assert np.isnan(rate[1])
    np.testing.assert_allclose(rate[2], math.log(2.0))


def test_doubling_time_undefined_for_nonpositive_growth():
    td = doubling_time([0.1, 0.0, -0.1, np.nan])
    np.testing.assert_allclose(td[0], math.log(2.0) / 0.1)
    assert np.isnan(td[1])
    assert np.isnan(td[2])
    assert np.isnan(td[3])


def test_attack_rate_per_hundred_thousand():
    ar = attack_rate([2500, 0], [1_000_000, 500_000], per=100_000)
    np.testing.assert_allclose(ar, [250.0, 0.0])


def test_hospitalization_ratio_uses_weekly_case_sum():
    new_cases = np.array([10, 10, 10, 10, 10, 10, 10, 20], dtype=float)
    weekly_adm = np.array([np.nan] * 6 + [7.0, 14.0])
    ratio = hospitalization_ratio(weekly_adm, new_cases, window=7)
    assert np.all(np.isnan(ratio[:6]))
    np.testing.assert_allclose(ratio[6], 7 / 70)
    np.testing.assert_allclose(ratio[7], 14 / 80)


def test_icu_ratio():
    ratio = icu_ratio([10, 5, 1], [40, 0, np.nan])
    np.testing.assert_allclose(ratio[0], 0.25)
    assert np.isnan(ratio[1])
    assert np.isnan(ratio[2])


def test_excess_vs_reported_deaths():
    ratio = excess_vs_reported_deaths([120, 50, 10], [100, 0, np.nan])
    np.testing.assert_allclose(ratio[0], 1.2)
    assert np.isnan(ratio[1])
    assert np.isnan(ratio[2])


def test_hospital_pressure_against_total_beds():
    # 2 beds per 1,000 people * 1,000,000 people = 2,000 beds
    # 200 COVID patients -> 10% of total beds
    pressure = hospital_pressure([200], [2.0], [1_000_000])
    np.testing.assert_allclose(pressure, [0.10])


def test_rolling_mean_requires_full_window_by_default():
    values = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0])
    smoothed = rolling_mean(values, window=7)
    assert isinstance(smoothed, pd.Series)
    assert smoothed.iloc[:6].isna().all()
    np.testing.assert_allclose(smoothed.iloc[6], 4.0)
