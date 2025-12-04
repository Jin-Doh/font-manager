"""Thin CLI entrypoint for the font manager.

This module parses CLI options and delegates work to
``core.FontProcessor`` so the same logic can be reused from an API.
"""

import argparse
import logging
from pathlib import Path

from src.core import FontProcessor, discover_font_files
from src.lib.logging import setup_logger

logger = setup_logger("Font convertor", logging.INFO)


def build_cli_parser() -> argparse.ArgumentParser:
    """Build and return the CLI argument parser."""
    p = argparse.ArgumentParser(description="Font subset and woff2 exporter")
    p.add_argument(
        "--assets",
        default="assets",
        help="assets root directory",
    )
    p.add_argument(
        "--dist",
        default="dist",
        help="output dist directory",
    )
    p.add_argument(
        "--workers",
        type=int,
        default=4,
        help="max parallel worker processes",
    )

    return p


def main() -> None:
    """Main entrypoint for the CLI."""
    parser = build_cli_parser()
    args = parser.parse_args()

    assets_dir = Path(args.assets)
    dist_dir = Path(args.dist)

    font_files = discover_font_files(assets_dir)
    logger.info("Start %d font conversions", len(font_files))
    workers = args.workers or 4

    processor = FontProcessor(
        assets_dir=assets_dir, dist_dir=dist_dir, max_workers=workers
    )
    results = processor.process()

    for r in results:
        logger.info(r)

    logger.info(
        "\n All tasks completed! Check the output folder at '%s'.",
        dist_dir,
    )


if __name__ == "__main__":
    main()
