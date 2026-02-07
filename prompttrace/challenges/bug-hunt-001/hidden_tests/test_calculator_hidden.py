"""Hidden tests for calculator."""
# PYTHONPATH is set by the runner to point to the workdir
from calculator import power


def test_power_extended():
    """Test power with multiple cases."""
    assert power(2, 3) == 8, "2^3 should be 8"
    assert power(5, 2) == 25, "5^2 should be 25"
    assert power(3, 3) == 27, "3^3 should be 27"
    assert power(10, 0) == 1, "10^0 should be 1"
    assert power(2, 10) == 1024, "2^10 should be 1024"
