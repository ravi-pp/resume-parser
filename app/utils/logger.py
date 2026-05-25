"""
Structured logging setup using loguru.
"""
import sys
from loguru import logger


def setup_logger() -> None:
    """Configure loguru logger with structured output."""
    logger.remove()  # Remove default handler

    # Console handler — human-readable
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
               "<level>{level: <8}</level> | "
               "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> — "
               "<level>{message}</level>",
        level="INFO",
        colorize=True,
    )

    # File handler — JSON-structured for production use
    logger.add(
        "logs/app.log",
        format="{time} | {level} | {name}:{function}:{line} — {message}",
        level="DEBUG",
        rotation="10 MB",
        retention="7 days",
        compression="zip",
    )

    logger.info("Logger initialised")
