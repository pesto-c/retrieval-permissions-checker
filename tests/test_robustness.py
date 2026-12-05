"""Statistics for the robustness experiment."""

import pytest

from rpcheck.robustness import bootstrap_ci, kendall_tau_b, spread


def test_tau_is_one_for_the_same_order_and_minus_one_for_reversed():
    assert kendall_tau_b([1, 2, 3, 4], [10, 20, 30, 40]) == 1
    assert kendall_tau_b([1, 2, 3, 4], [4, 3, 2, 1]) == -1


def test_tau_b_handles_ties():
    # scipy.stats.kendalltau([1, 2, 2, 3], [1, 2, 3, 3]) gives 0.8
    assert kendall_tau_b([1, 2, 2, 3], [1, 2, 3, 3]) == pytest.approx(0.8)


def test_tau_is_undefined_when_one_side_is_constant():
    assert kendall_tau_b([1, 1, 1], [1, 2, 3]) is None


def test_bootstrap_interval_contains_the_mean_and_is_repeatable():
    values = [0.40, 0.45, 0.50, 0.55, 0.60]
    lo, hi = bootstrap_ci(values, seed=0)
    assert lo <= 0.5 <= hi and (lo, hi) == bootstrap_ci(values, seed=0)
    assert bootstrap_ci([0.3, 0.3, 0.3]) == (0.3, 0.3)


def test_spread_reports_median_and_range():
    assert spread([0.1, 0.5, 0.3]) == {"median": 0.3, "min": 0.1, "max": 0.5, "n": 3}


def test_keyword_vectors_are_never_zero_so_scores_never_become_nan():
    import math

    from rpcheck.adapters.llamaindex import HashEmbedding

    embed = HashEmbedding()
    for text in ("0x7ffe 0x1234 !!", "", "Parser crash in the URL bar"):
        vector = embed.get_text_embedding(text)
        assert math.isclose(sum(v * v for v in vector), 1.0)
    query = embed.get_query_embedding("parser crash")
    assert all(not math.isnan(sum(a * b for a, b in zip(query, embed.get_text_embedding(t), strict=True))) for t in ("", "1234"))
