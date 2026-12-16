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


def _point_balances(tables):
    out = {}
    for e in tables.get("point_events", []):
        out[e["user_id"]] = out.get(e["user_id"], 0) + e["amount"]
    return [{"user_id": u, "balance": b} for u, b in out.items()]


def _daily_invite_counts(tables):
    out = {}
    for i in tables.get("friend_invites", []):
        if i.get("qualified_on"):
            row = out.setdefault((i["qualified_on"], i["inviter_id"]), {
                "day": i["qualified_on"], "inviter_id": i["inviter_id"], "invites": 0, "last_at": ""})
            row["invites"] += 1
            row["last_at"] = max(row["last_at"], i["qualified_at"])
    return list(out.values())


# Same results as the views in migrations/2026-12-16_invites_letters_answers.sql
VIEWS = {"point_balances": _point_balances, "daily_invite_counts": _daily_invite_counts}


class _Query:
    def __init__(self, db: "FakeSupabase", table: str):
        self.db, self.table = db, table
        self.filters = []
        self.op = "select"
        self.payload = None
        self.on_conflict = ""
        self._limit = None
        self._order = []
        self._negate = False
        self.ignore_duplicates = False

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

    @property
    def not_(self):
        self._negate = True
        return self

    def is_(self, col, val):
        assert val == "null"
        want_null, self._negate = not self._negate, False
        self.filters.append(lambda r, c=col, w=want_null: (r.get(c) is None) == w)
        return self

    def order(self, col, desc=False, **_kw):
        self._order.append((col, desc))
        return self

    def limit(self, n):
        self._limit = n
        return self

    def upsert(self, payload, on_conflict="", ignore_duplicates=False, **_kw):
        self.op, self.payload, self.on_conflict = "upsert", payload, on_conflict
        self.ignore_duplicates = ignore_duplicates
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
        rows = (VIEWS[self.table](self.db.tables) if self.table in VIEWS
                else self.db.tables.setdefault(self.table, []))
        self.db.calls.append((self.table, self.op))
        if self.op == "select":
            out = [copy.deepcopy(r) for r in rows if self._match(r)]
            for col, desc in reversed(self._order):
                out.sort(key=lambda r, c=col: (r.get(c) is not None, r.get(c) if r.get(c) is not None else 0),
                         reverse=desc)
            return SimpleNamespace(data=out[: self._limit] if self._limit else out, count=len(out))
        if self.op in ("upsert", "insert"):
            items = self.payload if isinstance(self.payload, list) else [self.payload]
            keys = (tuple(k.strip() for k in self.on_conflict.split(",")) if self.on_conflict
                    else PRIMARY_KEYS.get(self.table, ("id",)))
            written = []
            for item in items:
                existing = next((r for r in rows if all(str(r.get(k)) == str(item.get(k)) for k in keys)), None)
                if existing is not None and self.ignore_duplicates:
                    continue
                written.append(item)
                if existing is not None and self.op == "upsert":
                    existing.update(copy.deepcopy(item))
                else:
                    rows.append(copy.deepcopy(item))
            return SimpleNamespace(data=copy.deepcopy(written))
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
