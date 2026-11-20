"""Would write a MARKER file if executed; the graph must never run it."""

from pathlib import Path

Path("MARKER").write_text("executed\n", encoding="utf-8")
