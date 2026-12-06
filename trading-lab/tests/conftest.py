"""Remet les réglages globaux du labo à zéro après chaque test (évite qu'un test en pollue un autre)."""
import pytest

from tradinglab import multi_asset as ma


@pytest.fixture(autouse=True)
def _reset_multi_asset_globals():
    pairs, periods = ma.PAIRS, ma.PERIODS
    yield
    ma.PAIRS, ma.PERIODS = pairs, periods
