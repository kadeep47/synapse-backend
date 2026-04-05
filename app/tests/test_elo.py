"""
Tests – ELO Service (Pure Unit Tests)
"""
import pytest
from app.services.elo_service import calculate_elo_change, calculate_expected_score


def test_expected_score_equal_ratings():
    score = calculate_expected_score(1000, 1000)
    assert abs(score - 0.5) < 0.001


def test_expected_score_higher_rating_wins():
    score = calculate_expected_score(1200, 1000)
    assert score > 0.5


def test_elo_change_equal_ratings():
    w, l = calculate_elo_change(1000, 1000)
    assert w == 16
    assert l == -16


def test_elo_change_underdog_wins():
    w, l = calculate_elo_change(800, 1200)
    assert w > 24  # Bigger gain for underdog
    assert l < -8  # Smaller loss for favourite


def test_elo_change_favourite_wins():
    w, l = calculate_elo_change(1200, 800)
    assert w < 16  # Small gain
    assert l > -16  # Small loss for underdog


def test_elo_change_zero_sum():
    """Winner gain should approximately equal loser loss (K-factor may cause ±1 rounding)."""
    w, l = calculate_elo_change(1000, 1000)
    assert abs(w + l) <= 1  # Near zero-sum due to rounding


def test_custom_k_factor():
    w1, _ = calculate_elo_change(1000, 1000, k_factor=32)
    w2, _ = calculate_elo_change(1000, 1000, k_factor=16)
    assert w1 == w2 * 2
