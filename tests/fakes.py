"""In-memory stand-in for the parts of supabase-py the tree code uses."""
from __future__ import annotations

import copy
from types import SimpleNamespace

PRIMARY_KEYS = {
    "new_year_tree_climbs": ("test_id", "user_id"),
    "test_results": ("test_id", "user_id"),
    "tests": ("id",),
    "friends_users": ("telegram_id",),
}


class _Query:
    def __init__(self, db: "FakeSupabase", table: str):
        self.db, self.table = db, table
        self.filters = []
        self.op = "select"
        self.payload = None
        self.on_conflict = ""
        self._limit = None

    # builders
    def select(self, *_cols, **_kw):
        self.op = "select"
        return self

    def eq(self, col, val):
        self.filters.append(lambda r, c=col, v=val: str(r.get(c)) == str(v))
        return self

    def in_(self, col, vals):
        vals = {str(v) for v in vals}
        self.filters.append(lambda r, c=col: str(r.get(c)) in vals)
        return self

    def order(self, *_a, **_kw):
        return self

    def limit(self, n):
        self._limit = n
        return self

    def upsert(self, payload, on_conflict="", **_kw):
        self.op, self.payload, self.on_conflict = "upsert", payload, on_conflict
        return self

    def insert(self, payload, **_kw):
        self.op, self.payload = "insert", payload
        return self

    def update(self, payload, **_kw):
        self.op, self.payload = "update", payload
        return self

    def delete(self, **_kw):
        self.op = "delete"
        return self

    def _match(self, row):
        return all(f(row) for f in self.filters)

    def execute(self):
        rows = self.db.tables.setdefault(self.table, [])
        self.db.calls.append((self.table, self.op))
        if self.op == "select":
            out = [copy.deepcopy(r) for r in rows if self._match(r)]
            return SimpleNamespace(data=out[: self._limit] if self._limit else out)
        if self.op in ("upsert", "insert"):
            items = self.payload if isinstance(self.payload, list) else [self.payload]
            keys = (tuple(k.strip() for k in self.on_conflict.split(",")) if self.on_conflict
                    else PRIMARY_KEYS.get(self.table, ("id",)))
            for item in items:
                existing = next((r for r in rows if all(str(r.get(k)) == str(item.get(k)) for k in keys)), None)
                if existing is not None and self.op == "upsert":
                    existing.update(copy.deepcopy(item))
                else:
                    rows.append(copy.deepcopy(item))
            return SimpleNamespace(data=copy.deepcopy(items))
        if self.op == "update":
            hit = [r for r in rows if self._match(r)]
            for r in hit:
                r.update(copy.deepcopy(self.payload))
            return SimpleNamespace(data=copy.deepcopy(hit))
        if self.op == "delete":
            keep = [r for r in rows if not self._match(r)]
            gone = len(rows) - len(keep)
            self.db.tables[self.table] = keep
            return SimpleNamespace(data=[{}] * gone)
        raise AssertionError(self.op)


class FakeSupabase:
    def __init__(self, tables=None):
        self.tables = copy.deepcopy(tables or {})
        self.calls = []

    def table(self, name):
        return _Query(self, name)
