"""
Test Full Process Flow

1. Create a temporary font asset structure with a dummy .ttf file.
2. Run the full font processing pipeline using a fake subset function.
3. Verify that the output .woff2 file is created and results indicate success.
"""

# pylint: disable=E0611


from pathlib import Path

from concurrent.futures import ThreadPoolExecutor

from src.core import processor


def fake_subset_main(args):
    """A fake subset_main function that simulates font processing."""
    # find --output-file=... and create a dummy output file
    out = None
    for a in args:
        if a.startswith("--output-file="):
            out = a.split("=", 1)[1]
            break
    if out:
        Path(out).write_text("stub")
    return 0


def test_full_process_flow(tmp_path):
    """Test the full font processing flow end-to-end."""
    assets = tmp_path / "assets"
    static = assets / "MyFamily" / "static"
    static.mkdir(parents=True)
    ttf = static / "A.ttf"
    ttf.write_text("dummy")

    dist = tmp_path / "dist"
    results = processor.process_fonts(
        assets_dir=assets,
        dist_dir=dist,
        max_workers=2,
        executor_cls=ThreadPoolExecutor,
        subset_main_func=fake_subset_main,
    )

    assert any("Complete" in r for r in results)
    # ensure output file was created
    out_files = list(dist.rglob("*.woff2"))
    assert len(out_files) == 1
    # CSS file should be generated per family
    css_file = dist / "MyFamily" / "fonts.css"
    assert css_file.exists()
    assert "@font-face" in css_file.read_text()
