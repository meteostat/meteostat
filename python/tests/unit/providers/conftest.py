"""
Shared helpers for the unit tests of providers

These tests feed each provider with a fixture of real (trimmed) source data in
the units of the source and check that the provider returns Meteostat's units:
°C, mm, cm (snow depth), km/h, °, hPa (MSL), m (visibility), minutes, oktas,
W/m² (solar irradiance) and Meteostat condition codes. They run offline.

Fixtures are in tests/fixtures/providers (see the README there).

The code is licensed under the MIT license.
"""

import ftplib
import json
from pathlib import Path
from typing import Any, Callable

import pytest

import meteostat as ms

FIXTURES = Path(__file__).parent.parent.parent / "fixtures" / "providers"


@pytest.fixture(autouse=True)
def no_cache(monkeypatch):
    """Providers cache their results: the tests must read the fixtures"""
    monkeypatch.setattr(ms.config, "cache_enable", False)


class FakeFTP:
    """FTP server serving a local directory that mirrors the server's paths"""

    def __init__(self, root: Path):
        self.root = root
        self.path = root

    def login(self) -> None:
        pass

    def cwd(self, path: str) -> None:
        target = self.root / path.lstrip("/")
        if not target.is_dir():
            raise ftplib.error_perm(f"550 {path}: No such file or directory")
        self.path = target

    def nlst(self) -> list[str]:
        return sorted(item.name for item in self.path.iterdir())

    def _file(self, command: str) -> Path:
        name = command.split(" ", 1)[1]
        return (
            self.root / name.lstrip("/") if name.startswith("/") else self.path / name
        )

    def retrbinary(self, command: str, callback: Callable[[bytes], Any]) -> None:
        callback(self._file(command).read_bytes())

    def retrlines(self, command: str, callback: Callable[[str], Any]) -> None:
        for line in self._file(command).read_text().splitlines():
            callback(line)

    def quit(self) -> None:
        pass


class FakeResponse:
    """HTTP response of network_service.get()"""

    def __init__(self, content: bytes, status_code: int = 200):
        self.content = content
        self.status_code = status_code
        self.ok = status_code < 400

    @property
    def text(self) -> str:
        return self.content.decode("utf-8")

    def json(self) -> Any:
        return json.loads(self.content)

    def raise_for_status(self) -> None:
        if not self.ok:
            raise RuntimeError(f"HTTP {self.status_code}")


def fixture_response(path: Path) -> FakeResponse:
    return FakeResponse(path.read_bytes())
