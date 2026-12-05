"""Check your settings. explore.py calls this in its first cell;
from a terminal:   uv run python -m setup.check_setup

Reads .env and logs in to your Atlas cluster. Changes nothing.
Prints "✓ ok" or one line saying what to fix (README, step 7).
"""
import sys

from setup.load_data import SetupError, connect, read_settings

try:
    settings = read_settings()
    mongo_client = connect(settings)
except SetupError as setup_error:
    print(f"✗ {setup_error}")
    sys.exit(1)

print(f"✓ ok: logged in as {settings['MONGODB_USERNAME']}, MongoDB {mongo_client.server_info()['version']}.")
print(f"  Next: uv run python -m setup.load_data  (fills the database '{settings['MONGODB_DB']}')")
