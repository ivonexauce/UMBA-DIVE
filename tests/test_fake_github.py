"""Behavioral HTTP tests for the update test feed (tests/fake_github.py).

URL-derived tag/name values must never become filesystem paths. Traversal,
encoded separators, subpaths, dot segments, absolute paths, symlink escapes,
and unknown names/tags all return 404, while the exact fixture files (including
files written after the server starts) are served normally.
"""

from __future__ import annotations

import http.client
import json

import pytest

from fake_github import NAMES, REPO, FakeGitHub, write_release

PREFIX = f"/{REPO}/releases/download/"
DMG = b"fake dmg bytes " * 100


def http_get(gh: FakeGitHub, path: str) -> tuple[int, dict[str, str], bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", gh.port, timeout=5)
    try:
        conn.request("GET", path)
        response = conn.getresponse()
        return response.status, dict(response.getheaders()), response.read()
    finally:
        conn.close()


@pytest.fixture
def feed(tmp_path):
    root = tmp_path / "feed"
    root.mkdir()
    return root


def test_serves_exact_fixture_files_written_after_startup(feed):
    with FakeGitHub(feed) as gh:
        # The release does not exist when the server starts; lookups must
        # observe files written later.
        write_release(feed, "0.3.0", {"macos-arm64": DMG}, None)
        status, headers, body = http_get(gh, f"{PREFIX}v0.3.0/{NAMES['macos-arm64']}")
        assert status == 200
        assert body == DMG
        assert headers["Content-Type"] == "application/octet-stream"

        status, _, manifest = http_get(gh, f"{PREFIX}v0.3.0/umbadive-update.json")
        assert status == 200
        assert json.loads(manifest)["version"] == "0.3.0"

        status, _, listing = http_get(gh, f"/api/repos/{REPO}/releases")
        assert status == 200
        assert json.loads(listing)[0]["tag_name"] == "v0.3.0"


@pytest.mark.parametrize(
    "suffix",
    [
        "../UMBA-DIVE.dmg",
        "../../outside.txt",
        "../../../../etc/passwd",
        "v0.3.0/../UMBA-DIVE.dmg",
        "v0.3.0/../../outside.txt",
        "v0.3.0/../../../../etc/passwd",
        "v0.3.0/a/b",
        "v0.3.0/a%2fb",
        "v0.3.0/a\\b",
        "v0.3.0/%2e%2e/UMBA-DIVE.dmg",
        "v0.3.0/..%2f..%2fetc%2fpasswd",
        "v0.3.0/%2fetc%2fpasswd",
        "v0.3.0//etc/passwd",
        "v0.3.0/UMBA-DIVE.dmg/extra",
        "v0.3.0/..",
        "v0.3.0/.",
        "v0.3.0/",
        "v0.3.0/%00",
        "%2e%2e/UMBA-DIVE.dmg",
        "%2e%2e/%2e%2e/etc/passwd",
        "/etc/passwd",
        "//etc/passwd",
    ],
)
def test_traversal_and_malformed_paths_are_not_found(feed, suffix):
    with FakeGitHub(feed) as gh:
        write_release(feed, "0.3.0", {"macos-arm64": DMG}, None)
        (feed.parent / "outside.txt").write_bytes(b"outside")
        status, _, body = http_get(gh, PREFIX + suffix)
        assert status == 404, (suffix, status, body)
        assert body == b"not found"


@pytest.mark.parametrize("tag", ["v9.9.9", "..", ".", "", "a%2fb", "unknown-tag"])
def test_unknown_or_invalid_tag_is_not_found(feed, tag):
    with FakeGitHub(feed) as gh:
        write_release(feed, "0.3.0", {"macos-arm64": DMG}, None)
        status, _, _ = http_get(gh, f"{PREFIX}{tag}/UMBA-DIVE.dmg")
        assert status == 404


@pytest.mark.parametrize("name", ["missing.dmg", "..", ".", "", "UMBA-DIVE.dmg%00", "a%2fb", "a\\b"])
def test_unknown_or_invalid_name_is_not_found(feed, name):
    with FakeGitHub(feed) as gh:
        write_release(feed, "0.3.0", {"macos-arm64": DMG}, None)
        status, _, _ = http_get(gh, f"{PREFIX}v0.3.0/{name}")
        assert status == 404


def test_symlinks_escaping_the_feed_root_are_not_served(feed):
    outside_file = feed.parent / "outside.txt"
    outside_file.write_bytes(b"secret")
    outside_dir = feed.parent / "outside-dir"
    outside_dir.mkdir()
    (outside_dir / "UMBA-DIVE.dmg").write_bytes(b"secret")
    with FakeGitHub(feed) as gh:
        write_release(feed, "0.3.0", {"macos-arm64": DMG}, None)
        try:
            (feed / "v0.3.0" / "escape.txt").symlink_to(outside_file)
            (feed / "v9.9.9").symlink_to(outside_dir, target_is_directory=True)
        except OSError as exc:
            pytest.skip(f"symlinks not available: {exc}")
        assert http_get(gh, f"{PREFIX}v0.3.0/escape.txt")[0] == 404
        assert http_get(gh, f"{PREFIX}v9.9.9/UMBA-DIVE.dmg")[0] == 404


def test_redirects_remain_file_name_only_and_exact(feed):
    with FakeGitHub(feed) as gh:
        write_release(feed, "0.3.0", {"macos-arm64": DMG}, None)
        gh.redirects["UMBA-DIVE.dmg"] = "https://github.com/example/target.dmg"
        status, headers, _ = http_get(gh, f"{PREFIX}v0.3.0/UMBA-DIVE.dmg")
        assert status == 302
        assert headers["Location"] == "https://github.com/example/target.dmg"
        # A traversal path must not trigger the redirect entry either.
        status, _, _ = http_get(gh, f"{PREFIX}v0.3.0/../UMBA-DIVE.dmg")
        assert status == 404
