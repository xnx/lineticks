import matplotlib
import matplotlib.pyplot as plt
import pytest

# Draw without a screen, one pixel per pixel.
matplotlib.use("Agg")


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")
