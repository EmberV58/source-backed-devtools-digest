import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.devtools_digest import select_listings


def test_keeps_distinct_source_urls_for_editor_review() -> None:
    results = [
        {"title": "CLI Kit", "url": "https://one.example/cli", "snippet": "terminal tools"},
        {"title": "CLI Kit mirror", "url": "https://one.example/cli", "snippet": "duplicate"},
        {"title": "Build Panel", "url": "https://two.example/panel", "snippet": "release tools"},
    ]
    listings = select_listings(results)
    assert [item.url for item in listings] == [
        "https://one.example/cli", "https://two.example/panel",
    ]
    assert listings[1].title == "Build Panel"
