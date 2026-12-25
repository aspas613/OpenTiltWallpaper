"""Exercise the actual shaders with Mesa EGL. Run on the demo scene."""
import numpy as np
from renderer import render


def change(a, b):
    return np.abs(a.astype(float)-b)


center = render(0, 0)
assert center.std() > 20
assert change(render(-1), render(1)).mean() > 2
assert change(render(0, -1), render(0, 1)).mean() > 2
assert np.array_equal(center, render(0, 0))
for x, y, dx, dy in [(x, y, .0001, 0) for x in (-.48, 0, .38, .65) for y in (0, .75, -1)] + [
        (.2, y, 0, .0001) for y in (-.05, 0, .05)]:
    diff = change(render(x-dx, y-dy), render(x+dx, y+dy))
    print(f'{x:6.2f} {y:6.2f}   mean {diff.mean():.4f}   p99.9 {np.percentile(diff, 99.9):.2f}')
    assert diff.mean() < .25 and np.percentile(diff, 99.9) < 16
print('Demo shader smoke test passed')
