import numpy as np

from src.curve_analysis import analyze_growth_curve


def test_peak_minimum_auc_and_net_change():
    time = np.array([0, 1, 2, 3])
    od = np.array([1.0, 2.0, 1.5, 0.5])
    result = analyze_growth_curve(time, od, 0, 3)
    assert result.maximum_time == 1
    assert result.maximum_value == 2
    assert result.minimum_time == 3
    assert result.post_peak_minimum_time == 3
    assert np.isclose(result.auc, 4.25)
    assert np.isclose(result.net_change, -0.5)
    assert np.isclose(result.peak_to_minimum_drop, 1.5)


def test_specific_growth_rate():
    time = np.array([0, 1, 2])
    od = np.array([1.0, np.e, np.e**2])
    result = analyze_growth_curve(time, od, 0, 2)
    assert np.isclose(result.maximum_mu, 1.0)
    assert result.maximum_mu_start == 0
    assert result.maximum_mu_end == 1


def test_invalid_logarithmic_values():
    result = analyze_growth_curve([0, 1, 2], [1.0, 0.0, -1.0], 0, 2)
    assert result.maximum_mu is None
