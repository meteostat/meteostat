import threading
import time

from fastapi.testclient import TestClient

from meteostat_api import app as app_module
from meteostat_api import create_app
from meteostat_api.config import Settings
from meteostat_api.sources import Sources
from tests.conftest import wait_until_ready
from tests.fakes import FakeObservationSource, FakeTimeSeriesSource, station_source


class SlowSource:
    def __init__(self, fail: int = 0) -> None:
        self.release = threading.Event()
        self.fail = fail
        self.attempts = 0

    def load(self) -> None:
        self.attempts += 1
        if self.attempts <= self.fail:
            raise RuntimeError("network error")
        self.release.wait(5)

    def __getattr__(self, name):
        return getattr(station_source(), name)


def _app(stations) -> object:
    sources = Sources(
        stations=stations,
        timeseries=FakeTimeSeriesSource(),
        observations=FakeObservationSource(),
    )
    return create_app(sources=sources, settings=Settings())


def test_starting_until_loaded():
    stations = SlowSource()
    with TestClient(_app(stations)) as client:
        response = client.get("/health")
        assert response.status_code == 503
        assert response.json() == {"status": "starting"}

        stations.release.set()
        wait_until_ready(client)
        assert client.get("/health").json() == {"status": "ok"}


def test_retries_loading(monkeypatch):
    monkeypatch.setattr(app_module, "RETRY_DELAYS", (0.01,))
    stations = SlowSource(fail=2)
    stations.release.set()
    with TestClient(_app(stations)) as client:
        wait_until_ready(client)

    assert stations.attempts == 3


def test_shutdown_while_loading():
    stations = SlowSource()
    start = time.monotonic()
    with TestClient(_app(stations)):
        pass
    stations.release.set()

    assert time.monotonic() - start < 5
