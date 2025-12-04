"""Small logging helpers used by the project.

This module provides a convenience function to create a console logger
with a reasonable default format. The function is small and dependency-
free so it is safe to import from other modules.
"""

import logging


def setup_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """Return a configured console logger.

    Args:
        name: Logger name.
        level: Logging level, e.g. ``logging.INFO``.

    Returns:
        Configured ``logging.Logger`` instance.
    """

    logger = logging.getLogger(name)
    logger.setLevel(level)

    handler = logging.StreamHandler()
    handler.setLevel(level)

    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    handler.setFormatter(formatter)

    if not logger.hasHandlers():
        logger.addHandler(handler)

    return logger


if __name__ == "__main__":
    # Quick smoke test when executed directly.
    _logger = setup_logger("font_manager", logging.DEBUG)
    _logger.debug("debug message")
    _logger.info("info message")
    _logger.warning("warning message")
    _logger.error("error message")
    _logger.critical("critical message")
