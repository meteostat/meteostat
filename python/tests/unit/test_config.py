"""
Test config module

The code is licensed under the MIT license.
"""

import asyncio
import threading

import pytest

from meteostat.api.config import ConfigService


class TestConfigService:
    """Test ConfigService class"""

    def test_parse_env_value_string(self):
        """Test parsing string environment variable"""

        class TestConfig(ConfigService):
            mystr: str = "default"

        config = TestConfig(prefix="TEST")
        result = config._parse_env_value("mystr", "test_value")
        assert result == "test_value"

    def test_parse_env_value_int(self):
        """Test parsing int environment variable"""

        class TestConfig(ConfigService):
            myint: int = 0

        config = TestConfig(prefix="TEST")
        result = config._parse_env_value("myint", "42")
        assert result == 42

    def test_load_env_with_bool_for_int_keeps_default(self, monkeypatch):
        """Test a JSON boolean for an int setting is skipped, not read as 1"""

        class TestConfig(ConfigService):
            myint: int = 42

        monkeypatch.setenv("TEST_MYINT", "true")
        config = TestConfig(prefix="TEST")
        assert config.myint == 42

    def test_parse_env_value_bool(self):
        """Test parsing bool environment variable"""

        class TestConfig(ConfigService):
            mybool: bool = False

        config = TestConfig(prefix="TEST")
        result = config._parse_env_value("mybool", "true")
        assert result is True

    def test_parse_env_value_list_str(self):
        """Test parsing list[str] environment variable"""

        class TestConfig(ConfigService):
            mylist: list[str] = []

        config = TestConfig(prefix="TEST")
        result = config._parse_env_value("mylist", '["item1", "item2", "item3"]')
        assert result == ["item1", "item2", "item3"]

    def test_parse_env_value_optional_list_str(self):
        """Test parsing list[str] | None environment variable"""

        class TestConfig(ConfigService):
            optional_list: list[str] | None = None

        config = TestConfig(prefix="TEST")
        result = config._parse_env_value("optional_list", '["item1", "item2"]')
        assert result == ["item1", "item2"]

    def test_parse_env_value_optional_list_str_with_null(self):
        """Test parsing list[str] | None with null value"""

        class TestConfig(ConfigService):
            optional_list: list[str] | None = None

        config = TestConfig(prefix="TEST")
        result = config._parse_env_value("optional_list", "null")
        assert result is None

    def test_parse_env_value_invalid_json(self):
        """Test that invalid JSON is handled gracefully and skipped"""

        class TestConfig(ConfigService):
            mylist: list[str] = ["default"]

        config = TestConfig(prefix="TEST")
        result = config._parse_env_value("mylist", "not valid json")
        # The parse should fail and return a skip indicator (not a valid list value)
        # We verify this by checking it's not a list
        assert not isinstance(result, list)

    def test_parse_env_value_type_mismatch(self):
        """Test that type mismatch is handled gracefully and skipped"""

        class TestConfig(ConfigService):
            mylist: list[str] = ["default"]

        config = TestConfig(prefix="TEST")
        # Passing a string instead of a list
        result = config._parse_env_value("mylist", '"not a list"')
        # The validation should fail and return a skip indicator
        # We verify this by checking it's not a list and not a string
        assert not isinstance(result, (list, str))

    def test_load_env_with_valid_list_str(self, monkeypatch):
        """Test loading environment variables with valid list[str]"""

        class TestConfig(ConfigService):
            endpoints: list[str] = ["default1", "default2"]

        monkeypatch.setenv("TEST_ENDPOINTS", '["endpoint1", "endpoint2"]')
        config = TestConfig(prefix="TEST")
        assert config.endpoints == ["endpoint1", "endpoint2"]

    def test_load_env_with_invalid_list_str(self, monkeypatch):
        """Test loading environment variables with invalid list[str] keeps default"""

        class TestConfig(ConfigService):
            endpoints: list[str] = ["default1", "default2"]

        monkeypatch.setenv("TEST_ENDPOINTS", "not a list")
        config = TestConfig(prefix="TEST")
        # Should keep the default value when parsing fails
        assert config.endpoints == ["default1", "default2"]

    def test_load_env_with_optional_list_str(self, monkeypatch):
        """Test loading environment variables with list[str] | None"""

        class TestConfig(ConfigService):
            modes: list[str] | None = None

        monkeypatch.setenv("TEST_MODES", '["mode1", "mode2"]')
        config = TestConfig(prefix="TEST")
        assert config.modes == ["mode1", "mode2"]

    def test_load_env_with_optional_list_str_null(self, monkeypatch):
        """Test loading environment variables with list[str] | None set to null"""

        class TestConfig(ConfigService):
            modes: list[str] | None = ["default"]

        monkeypatch.setenv("TEST_MODES", "null")
        config = TestConfig(prefix="TEST")
        assert config.modes is None

    def test_initialization_does_not_abort_on_invalid_env(self, monkeypatch):
        """Test that initialization continues when environment variable is invalid"""

        class TestConfig(ConfigService):
            mylist: list[str] = ["default"]
            mystring: str = "default_string"

        # Set an invalid list value
        monkeypatch.setenv("TEST_MYLIST", "invalid json")
        # Set a valid string value
        monkeypatch.setenv("TEST_MYSTRING", "valid_string")

        # Initialization should not raise an exception
        config = TestConfig(prefix="TEST")

        # Invalid env var should be ignored, keeping default
        assert config.mylist == ["default"]
        # Valid env var should be loaded
        assert config.mystring == "valid_string"


class OverrideConfig(ConfigService):
    """A config to test override() on"""

    myint: int = 0
    mystr: str = "default"


class TestConfigOverride:
    """Test ConfigService.override()"""

    def test_sets_and_restores_class_default(self):
        config = OverrideConfig(prefix="TEST")
        with config.override(myint=1, mystr="changed"):
            assert config.myint == 1
            assert config.mystr == "changed"
        assert config.myint == 0
        assert config.mystr == "default"
        assert "myint" not in config.__dict__

    def test_restores_previous_instance_value(self):
        config = OverrideConfig(prefix="TEST")
        config.myint = 5
        with config.override(myint=1):
            assert config.myint == 1
        assert config.myint == 5

    def test_nested(self):
        config = OverrideConfig(prefix="TEST")
        with config.override(myint=1):
            with config.override(myint=2):
                assert config.myint == 2
            assert config.myint == 1
        assert config.myint == 0

    def test_restores_on_error(self):
        config = OverrideConfig(prefix="TEST")
        with pytest.raises(RuntimeError):
            with config.override(myint=1):
                raise RuntimeError
        assert config.myint == 0

    def test_local_to_thread(self):
        config = OverrideConfig(prefix="TEST")
        entered = threading.Barrier(2)
        seen = {}

        def worker(name, value):
            with config.override(myint=value):
                entered.wait()
                seen[name] = config.myint
                entered.wait()

        threads = [
            threading.Thread(target=worker, args=("a", 1)),
            threading.Thread(target=worker, args=("b", 2)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        assert seen == {"a": 1, "b": 2}
        assert config.myint == 0
        assert "myint" not in config.__dict__

    def test_local_to_asyncio_task(self):
        config = OverrideConfig(prefix="TEST")

        async def task(value):
            with config.override(myint=value):
                await asyncio.sleep(0)
                return config.myint

        async def main():
            return await asyncio.gather(task(1), task(2))

        assert asyncio.run(main()) == [1, 2]
        assert config.myint == 0

    def test_global_change_visible_outside_override(self):
        config = OverrideConfig(prefix="TEST")
        with config.override(myint=1):
            config.mystr = "global"
        assert config.mystr == "global"

    def test_rejects_assignment_of_overridden_setting(self):
        config = OverrideConfig(prefix="TEST")
        with config.override(myint=1):
            with pytest.raises(AttributeError):
                config.myint = 5
            assert config.myint == 1
        assert config.myint == 0
        assert "myint" not in config.__dict__

    @pytest.mark.parametrize("key", ["unknown", "_SKIP_VALUE", "prefix", "load_env"])
    def test_rejects_invalid_keys(self, key):
        config = OverrideConfig(prefix="TEST")
        with pytest.raises(KeyError):
            with config.override(myint=1, **{key: 1}):
                pass  # pragma: no cover
        assert config.myint == 0
