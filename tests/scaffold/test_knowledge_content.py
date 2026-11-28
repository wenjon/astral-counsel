import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = sorted((ROOT / "content/knowledge-notes").glob("*.json"))

EXPECTED_SLUGS = {
    "birth-chart-big-three",
    "saturn-return",
    "relationships",
    "mercury-retrograde",
    "lunar-timing",
    "outer-planets",
}


def test_six_articles_have_required_metadata():
    assert len(FILES) == 6
    for path in FILES:
        payload = json.loads(path.read_text(encoding="utf-8"))
        words = len(payload["content"].split())
        assert 700 <= words <= 1100, (path.name, words)
        assert len(payload["sources"]) >= 2, path.name
        assert all(url.startswith("https://") for url in payload["sources"]), path.name
        assert "symbolic" in payload["content"].lower(), path.name


def test_articles_cover_all_six_topics_with_unique_slugs():
    slugs = set()
    for path in FILES:
        payload = json.loads(path.read_text(encoding="utf-8"))
        slug = payload["slug"]
        assert slug not in slugs, f"duplicate slug {slug}"
        slugs.add(slug)
        assert payload["title"].strip(), path.name
        assert payload["excerpt"].strip(), path.name
    assert slugs == EXPECTED_SLUGS, slugs
