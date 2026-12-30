import pytest

from meteostat.enumerations import Parameter
from meteostat.providers.noaa.metar import map_data


@pytest.mark.parametrize(
    "weather,coco",
    [
        ("-RA", 7),
        ("RA", 8),
        ("+RA", 9),
        ("-SN", 14),
        ("+SN", 16),
        ("-SHRA", 17),
        ("+TSRA", 26),
        ("-DZ", 7),
        ("VCSH", None),
        ("VCFG", None),
    ],
)
def test_weather_intensity(weather, coco):
    """
    Light and heavy weather should get a condition code
    """
    data = map_data(f"KJFK 291251Z 18010KT 2SM {weather} 10/09 A2990")
    assert data is not None

    assert data[Parameter.COCO] == coco


@pytest.mark.parametrize(
    "sky,cldc",
    [
        ("FEW008 BKN015 OVC030", 8),
        ("FEW020 BKN040", 6),
        ("SCT020", 4),
        ("CLR", None),
    ],
)
def test_cloud_cover_of_all_layers(sky, cldc):
    """
    Cloud cover should reflect the densest layer, not the lowest one
    """
    data = map_data(f"KJFK 291251Z 18010KT 10SM {sky} 10/09 A2990")
    assert data is not None

    assert data[Parameter.CLDC] == cldc
