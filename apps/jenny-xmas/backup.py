"""Save a consistent copy of the running SQLite database for Velero."""
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import NamedTemporaryFile


def snapshot(database: Path) -> None:
    destination = database.with_name("velero-state.sqlite")
    with NamedTemporaryFile(dir=database.parent, prefix=".velero-", delete=False) as file:
        temporary = Path(file.name)
    try:
        source_uri = database.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(source_uri, uri=True)) as source:
            with closing(sqlite3.connect(temporary)) as copy:
                source.backup(copy)
                # The restore copy is a single file even when the app uses WAL.
                copy.execute("PRAGMA journal_mode=DELETE")
                if copy.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise RuntimeError("SQLite backup integrity check failed")
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    snapshot(Path(os.environ["DB_PATH"]))
