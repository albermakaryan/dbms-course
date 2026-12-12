"""The shop's CREATE TABLE statements, read from steps/00-setup.sql, as collapsible sections.

Read from the setup file itself, so they always match what setup.sh created.
"""
import re
from pathlib import Path

import marimo as mo


def table_definitions(setup_file, tables=None):
    """One collapsible section per CREATE TABLE in setup_file (only `tables`, if given), all closed."""
    text = Path(setup_file).read_text()
    found = {name: block for block, name in re.findall(r"(CREATE TABLE (\w+) \(.*?\n\);)", text, flags=re.S)}
    names = tables or list(found)
    return mo.accordion({f"CREATE TABLE {name}": mo.md(f"```sql\n{found[name]}\n```") for name in names})
