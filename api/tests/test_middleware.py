import pytest


@pytest.mark.parametrize(
    "path",
    [
        "/health",
        "/parameters",
        "/stations/10637",
        "/stations/10637/daily?start=2024-01-01&end=2024-01-02",
        "/stations/unknown",
        "/stations?limit=abc",
        "/openapi.json",
    ],
)
def test_head_matches_get(client, path):
    get = client.get(path)
    head = client.head(path)

    assert head.status_code == get.status_code
    assert head.headers == get.headers
    assert head.content == b""


@pytest.mark.parametrize("path", ["/mcp", "/mcp/"])
def test_head_excludes_mcp(client, path):
    assert client.head(path).status_code == 405
