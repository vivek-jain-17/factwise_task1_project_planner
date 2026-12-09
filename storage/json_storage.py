"""Thread-safe JSON file persistence for the project planner."""

import json
import threading
from pathlib import Path
from typing import Any


class JSONStorage:
    """Stores each resource collection in its own JSON file."""

    _locks: dict[str, threading.RLock] = {}
    _locks_guard = threading.Lock()

    def __init__(self, db_dir: str | Path | None = None):
        self.db_dir = Path(db_dir) if db_dir else Path(__file__).resolve().parents[1] / "db"
        self.db_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, collection: str) -> Path:
        if not collection.isidentifier():
            raise ValueError("Invalid collection name")
        return self.db_dir / f"{collection}.json"

    def _lock_for(self, collection: str) -> threading.RLock:
        key = str(self._path(collection).resolve())
        with self._locks_guard:
            return self._locks.setdefault(key, threading.RLock())

    def read_all(self, collection: str) -> list[dict[str, Any]]:
        path = self._path(collection)
        with self._lock_for(collection):
            if not path.exists():
                return []
            try:
                with path.open("r", encoding="utf-8") as file:
                    data = json.load(file)
            except json.JSONDecodeError as exc:
                raise RuntimeError(f"Storage file '{path.name}' contains invalid JSON") from exc
            if not isinstance(data, list):
                raise RuntimeError(f"Storage file '{path.name}' must contain a JSON list")
            return data

    def write_all(self, collection: str, records: list[dict[str, Any]]) -> None:
        path = self._path(collection)
        temp_path = path.with_suffix(path.suffix + ".tmp")
        with self._lock_for(collection):
            with temp_path.open("w", encoding="utf-8") as file:
                json.dump(records, file, indent=2, ensure_ascii=False)
                file.flush()
            temp_path.replace(path)

    def insert(self, collection: str, record: dict[str, Any]) -> None:
        with self._lock_for(collection):
            records = self.read_all(collection)
            records.append(record)
            self.write_all(collection, records)


# Shared default storage used by concrete implementations.
storage = JSONStorage()
