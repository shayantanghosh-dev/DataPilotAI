"""Offline parsing/profile budget and repeatable correctness at a realistic scale."""
from statistics import median
from time import perf_counter

from backend.app.services.analytics import parse_file, profile


def test_profile_50000_rows():
    source = ("region,revenue,quantity\n" + "".join(f"R{i%10},{i+1},{i%5}\n" for i in range(50000))).encode()
    times = []
    for _ in range(3):
        started = perf_counter()
        frame, columns = parse_file(source, ".csv")
        result = profile(frame, columns)
        times.append((perf_counter() - started) * 1000)
        assert result["rows"] == 50000
        assert result["missing"] == 0
        assert result["duplicates"] == 0
    print(f"50,000 synthetic rows: median={median(times):.1f}ms max={max(times):.1f}ms")
    assert max(times) < 10000
