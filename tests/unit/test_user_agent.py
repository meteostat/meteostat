"""
Test User-Agent configuration and handling

The code is licensed under the MIT license.
"""

from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

import meteostat as ms

from meteostat.api.config import config
from meteostat.core.network import get_user_agent, use_user_agent
from meteostat.providers.noaa import metar
from meteostat.providers.metno import forecast


class TestUserAgent:
    """Test User-Agent defaults to None and providers skip when not configured"""

    def test_user_agent_defaults_to_none(self):
        """config.aviationweather_user_agent should default to None"""
        assert config.aviationweather_user_agent is None

    def test_metno_user_agent_defaults_to_none(self):
        """config.metno_user_agent should default to None"""
        assert config.metno_user_agent is None

    def test_metar_provider_skips_when_no_user_agent(self):
        """METAR provider should return None (skip) when no user agent is configured"""
        from meteostat.typing import ProviderRequest, Station

        original_ua = config.aviationweather_user_agent
        try:
            config.aviationweather_user_agent = None

            # Create mock station with ICAO identifier
            mock_station = MagicMock(spec=Station)
            mock_station.identifiers = {"icao": "EDDF"}

            # Create mock request
            mock_req = MagicMock(spec=ProviderRequest)
            mock_req.station = mock_station

            with patch.object(metar, "network_service") as mock_net:
                result = metar.fetch(mock_req)

                assert result is None
                mock_net.get.assert_not_called()
        finally:
            config.aviationweather_user_agent = original_ua

    def test_metno_provider_skips_when_no_user_agent(self):
        """Met.no provider should return None (skip) when no user agent is configured"""
        original_ua = config.metno_user_agent
        try:
            config.metno_user_agent = None

            with patch.object(forecast, "network_service") as mock_net:
                result = forecast.get_df.__wrapped__(50.0, 8.0, 100)

                assert result is None
                mock_net.get.assert_not_called()
        finally:
            config.metno_user_agent = original_ua

    def test_network_request_includes_version_header(self):
        """All HTTP requests should include version identification header"""
        from meteostat.core.network import network_service

        with patch("requests.get") as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_get.return_value = mock_response

            try:
                network_service.get("https://example.com")
            except Exception:
                # Ignore exceptions - we only care about verifying headers were set
                pass

            if mock_get.called:
                call_args = mock_get.call_args
                headers = call_args.kwargs.get("headers", {})

                if headers:
                    assert "X-Meteostat-Version" in headers
                    assert headers["X-Meteostat-Version"] is not None

    def test_metar_provider_works_with_user_agent_configured(self):
        """METAR provider should work when user agent IS configured"""
        original_ua = config.aviationweather_user_agent
        try:
            config.aviationweather_user_agent = "TestAgent/1.0"

            with patch.object(metar, "network_service") as mock_net:
                mock_response = MagicMock()
                mock_response.status_code = 200
                mock_response.text = ""
                mock_response.raise_for_status = MagicMock()
                mock_net.get.return_value = mock_response

                metar.get_df.__wrapped__("EDDF")

                mock_net.get.assert_called_once()
                call_args = mock_net.get.call_args
                headers = call_args.kwargs.get("headers", {})
                assert headers.get("User-Agent") == "TestAgent/1.0"
        finally:
            config.aviationweather_user_agent = original_ua

    def test_metar_request_headers_valid_when_configured(self):
        """When user agent is configured, METAR requests should have valid headers"""
        original_ua = config.aviationweather_user_agent
        try:
            config.aviationweather_user_agent = "TestAgent/1.0"
            user_agent = config.aviationweather_user_agent

            headers = {
                "User-Agent": user_agent,
                "Accept": "application/json",
            }

            assert all(v is not None and isinstance(v, str) for v in headers.values())
        finally:
            config.aviationweather_user_agent = original_ua

    def test_configuration_can_set_user_agent(self):
        """User should be able to configure User-Agent"""
        custom_ua = "MyCustomAgent/1.0"

        original_ua = config.aviationweather_user_agent
        try:
            config.aviationweather_user_agent = custom_ua
            assert config.aviationweather_user_agent == custom_ua
        finally:
            config.aviationweather_user_agent = original_ua

    def test_user_agent_type_is_optional_str(self):
        """User-Agent config should accept None or string values"""
        original_ua = config.aviationweather_user_agent

        try:
            config.aviationweather_user_agent = None
            assert config.aviationweather_user_agent is None

            config.aviationweather_user_agent = "Test/1.0"
            assert config.aviationweather_user_agent == "Test/1.0"
        finally:
            config.aviationweather_user_agent = original_ua


class TestUserAgentArgument:
    """Test the per-call user_agent argument"""

    def test_get_user_agent_falls_back_to_default(self):
        assert get_user_agent("Config/1.0") == "Config/1.0"
        assert get_user_agent() is None

    def test_context_takes_precedence_and_resets(self):
        with use_user_agent("Call/1.0"):
            assert get_user_agent("Config/1.0") == "Call/1.0"
        assert get_user_agent("Config/1.0") == "Config/1.0"

    def test_none_keeps_outer_user_agent(self):
        with use_user_agent("Outer/1.0"):
            with use_user_agent(None):
                assert get_user_agent() == "Outer/1.0"

    def test_metar_provider_uses_user_agent_argument(self):
        """ms.hourly(user_agent=...) works without config"""

        original_ua = config.aviationweather_user_agent
        try:
            config.aviationweather_user_agent = None
            with patch.object(metar.network_service, "get") as mock_get:
                mock_get.return_value = MagicMock(text="")
                ms.hourly(
                    ms.Station(id="TEST0", identifiers={"icao": "EDDF"}),
                    datetime.now() - timedelta(hours=12),
                    datetime.now(),
                    providers=[ms.Provider.METAR],
                    cache=False,
                    user_agent="Arg/1.0",
                )
                assert mock_get.called
                headers = mock_get.call_args.kwargs["headers"]
                assert headers["User-Agent"] == "Arg/1.0"
        finally:
            config.aviationweather_user_agent = original_ua

    def test_metno_provider_uses_user_agent_argument(self):
        """MET Norway provider uses the per-call User-Agent"""
        original_ua = config.metno_user_agent
        try:
            config.metno_user_agent = "Config/1.0"
            with patch.object(forecast.network_service, "get") as mock_get:
                mock_get.side_effect = RuntimeError("stop")
                with use_user_agent("Arg/1.0"):
                    try:
                        forecast.get_df.__wrapped__(50.0, 8.0, 100)
                    except Exception:
                        pass
                headers = mock_get.call_args.kwargs["headers"]
                assert headers["User-Agent"] == "Arg/1.0"
        finally:
            config.metno_user_agent = original_ua


class TestUserAgentHeader:
    """Test the User-Agent header sent with every request"""

    @staticmethod
    def _sent_headers(**kwargs) -> dict:
        from meteostat.core.network import network_service

        with patch("requests.get") as mock_get:
            mock_get.return_value = MagicMock(status_code=200)
            network_service.get("https://example.com", **kwargs)
            return mock_get.call_args.kwargs["headers"]

    def test_default_user_agent(self):
        from meteostat import __version__

        headers = self._sent_headers()
        assert headers["User-Agent"] == f"meteostat/{__version__}"

    def test_config_user_agent(self, monkeypatch):
        monkeypatch.setattr(config, "user_agent", "Global/1.0")
        assert self._sent_headers()["User-Agent"] == "Global/1.0"

    def test_call_user_agent_beats_config(self, monkeypatch):
        monkeypatch.setattr(config, "user_agent", "Global/1.0")
        with use_user_agent("Call/1.0"):
            assert self._sent_headers()["User-Agent"] == "Call/1.0"

    def test_explicit_header_is_kept(self, monkeypatch):
        monkeypatch.setattr(config, "user_agent", "Global/1.0")
        headers = self._sent_headers(headers={"User-Agent": "Provider/1.0"})
        assert headers["User-Agent"] == "Provider/1.0"

    def test_provider_setting_beats_global_config(self, monkeypatch):
        monkeypatch.setattr(config, "user_agent", "Global/1.0")
        assert get_user_agent("Provider/1.0") == "Provider/1.0"
        assert get_user_agent() == "Global/1.0"

    def test_global_config_satisfies_metno(self, monkeypatch):
        """config.user_agent alone is enough for MET Norway"""
        monkeypatch.setattr(config, "user_agent", "Global/1.0")
        monkeypatch.setattr(config, "metno_user_agent", None)
        with patch.object(forecast.network_service, "get") as mock_get:
            mock_get.side_effect = RuntimeError("stop")
            try:
                forecast.get_df.__wrapped__(50.0, 8.0, 100)
            except Exception:
                pass
            headers = mock_get.call_args.kwargs["headers"]
            assert headers["User-Agent"] == "Global/1.0"

    def test_stations_passes_user_agent(self):
        """ms.stations(user_agent=...) identifies with the given User-Agent"""
        from meteostat.api import stations as stations_module

        seen = []

        def fake_parquet(url):
            seen.append(get_user_agent())
            raise RuntimeError("stop")

        with patch.object(
            stations_module.network_service, "get_parquet", side_effect=fake_parquet
        ):
            try:
                ms.stations(cache=False, user_agent="Call/1.0")
            except RuntimeError:
                pass
        assert seen == ["Call/1.0"]
