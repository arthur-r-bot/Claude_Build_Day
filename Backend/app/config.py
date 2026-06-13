"""
App configuration and startup side effects.

Importing this module does two things:
  1. Loads environment variables from Backend/.env (so ANTHROPIC_API_KEY is
     available to the process without ever being hardcoded), and
  2. Sets up a "concord" logger that prints at INFO level.

It is imported early by main.py and analysis.py, so both are ready before any
Claude call is made.
"""

import logging
from pathlib import Path

from dotenv import load_dotenv

# This file is Backend/app/config.py, so two parents up is the Backend/ folder.
ENV_PATH = Path(__file__).resolve().parent.parent / ".env"

# Read KEY=value lines from .env into the process environment.
#   override=False  -> a real OS environment variable wins over the .env file.
#   missing file    -> harmless no-op.
load_dotenv(dotenv_path=ENV_PATH, override=False)


# --- logging ---------------------------------------------------------------
# A small dedicated logger so our own messages (e.g. token usage) show up
# clearly, independent of however uvicorn configures its logging.
logger = logging.getLogger("concord")
if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(levelname)s:     [concord] %(message)s"))
    logger.addHandler(_handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False  # don't double-log through the root logger
