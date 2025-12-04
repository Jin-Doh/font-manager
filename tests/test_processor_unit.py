"""Unit Tests for Processor Module"""

from src.core.processor import get_unicode_range, prepare_tasks, discover_font_files


def test_get_unicode_range():
    """Test unicode range determination based on font name."""
    assert get_unicode_range("Noto_Sans_KR") != "U+0020-007E"
    assert get_unicode_range("SomeRandomFont") == "U+0020-007E"


def test_prepare_and_discover(tmp_path):
    """Test discovery of font files and preparation of tasks."""
    assets = tmp_path / "assets"
    family = assets / "MyFont"
    static = family / "static"
    static.mkdir(parents=True)

    # create a fake ttf file
    in_file = static / "MyFont-Regular.ttf"
    in_file.write_text("dummy")

    found = discover_font_files(assets)
    assert len(found) == 1

    dist = tmp_path / "dist"
    tasks = prepare_tasks(found, assets, dist)
    assert len(tasks) == 1
    inp, out = tasks[0]
    assert inp.name == "MyFont-Regular.ttf"
    assert out.suffix == ".woff2"
    # target directory should have been created
    assert out.parent.exists()
