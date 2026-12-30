"""Tiny database layer: Postgres in production, SQLite for local dev and tests.

The same SQL is written with `?` placeholders; on Postgres they are rewritten to `%s`.
Every query returns plain dicts so the logic layer never touches a driver object.
"""
import os
import sqlite3
from contextlib import contextmanager


class Database:
    def __init__(self, url=None, sqlite_path=None):
        self.url = url if url is not None else os.environ.get("DATABASE_URL", "")
        self.pg = self.url.startswith(("postgres://", "postgresql://"))
        self.sqlite_path = sqlite_path or os.environ.get("SQLITE_PATH", "budget.db")
        # A deployed instance without a database is not a smaller app, it is an app reading a
        # file that does not exist there. Refuse loudly instead of answering from a stub.
        if not self.pg and not sqlite_path and not os.environ.get("SQLITE_PATH") and (
            os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV")
        ):
            raise RuntimeError("DATABASE_URL is required on Vercel; refusing to fall back to SQLite")

    def _connect(self):
        if self.pg:
            import psycopg
            from psycopg.rows import dict_row

            return psycopg.connect(self.url, row_factory=dict_row, connect_timeout=15)
        con = sqlite3.connect(self.sqlite_path)
        con.row_factory = sqlite3.Row
        return con

    def _sql(self, sql):
        return sql.replace("?", "%s") if self.pg else sql

    def query(self, sql, params=()):
        con = self._connect()
        try:
            cur = con.cursor()
            cur.execute(self._sql(sql), params)
            # a statement with no result set (CREATE TABLE, for one) has nothing to fetch, and
            # psycopg raises rather than returning nothing: treat it as an empty answer
            if cur.description is None:
                con.commit()
                return []
            return [dict(row) for row in cur.fetchall()]
        finally:
            con.close()

    def execute(self, sql, params=()):
        con = self._connect()
        try:
            cur = con.cursor()
            cur.execute(self._sql(sql), params)
            con.commit()
        finally:
            con.close()


    @contextmanager
    def transaction(self):
        """One connection, committed at the end or rolled back on any error."""
        con = self._connect()
        try:
            yield _Tx(con, self._sql)
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()

    def executemany(self, sql, rows):
        rows = list(rows)
        if not rows:
            return
        con = self._connect()
        try:
            cur = con.cursor()
            cur.executemany(self._sql(sql), rows)
            con.commit()
        finally:
            con.close()

    def bulk_load(self, table, columns, rows):
        """Load many rows in one round trip: COPY on Postgres, executemany on SQLite.

        The dashboard's fact table is 60,000 rows; inserting them one statement at a time over a
        pooled connection is the difference between a two-second first request and a timeout.
        """
        rows = list(rows)
        if not rows:
            return 0
        if not self.pg:
            self.executemany(
                "INSERT INTO %s (%s) VALUES (%s)" % (table, ",".join(columns), ",".join("?" * len(columns))),
                rows,
            )
            return len(rows)
        import io as _io

        def cell(value):
            if value is None:
                return "\\N"
            return str(value).replace("\\", "\\\\").replace("\t", " ").replace("\n", " ").replace("\r", " ")

        buf = _io.StringIO()
        for row in rows:
            buf.write("\t".join(cell(v) for v in row))
            buf.write("\n")
        con = self._connect()
        try:
            cur = con.cursor()
            with cur.copy("COPY %s (%s) FROM STDIN" % (table, ",".join(columns))) as copy:
                copy.write(buf.getvalue())
            con.commit()
        finally:
            con.close()
        return len(rows)


SCHEMA = [
    """CREATE TABLE IF NOT EXISTS budget_lines (
        agency_code TEXT NOT NULL,
        agency_name TEXT NOT NULL,
        fiscal_year TEXT NOT NULL,
        budget_musd REAL NOT NULL,
        actual_musd REAL NOT NULL,
        units_compared INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (agency_code, fiscal_year)
    )""",
    """CREATE INDEX IF NOT EXISTS budget_lines_year_idx ON budget_lines (fiscal_year)""",
    # one fiscal year, in agency-name order: without this the database filters on one index and
    # sorts the result, or reads the whole table. scripts/explain.py measures the difference.
    """CREATE INDEX IF NOT EXISTS budget_lines_year_agency_idx ON budget_lines (fiscal_year, agency_name)""",
    """CREATE TABLE IF NOT EXISTS notes (
        id TEXT PRIMARY KEY,
        agency_code TEXT NOT NULL,
        fiscal_year TEXT NOT NULL,
        body TEXT NOT NULL,
        author TEXT,
        created_at TEXT NOT NULL
    )""",
    """CREATE INDEX IF NOT EXISTS notes_agency_year_idx ON notes (agency_code, fiscal_year)""",
    # --- the capital-budget star: the fact table the dashboard reads, and its date dimension.
    # The period column is the City's own reporting period (yyyymm); fiscal_year and
    # fiscal_quarter are carried on the fact so a filter never needs a join.
    """CREATE TABLE IF NOT EXISTS cap_fact (
        fms_id TEXT NOT NULL,
        period TEXT NOT NULL,
        project_name TEXT NOT NULL,
        agency TEXT NOT NULL,
        borough TEXT NOT NULL,
        category TEXT NOT NULL,
        phase TEXT NOT NULL,
        fiscal_year INTEGER NOT NULL,
        fiscal_quarter INTEGER NOT NULL,
        budget_usd DOUBLE PRECISION NOT NULL,
        spend_usd DOUBLE PRECISION NOT NULL,
        PRIMARY KEY (fms_id, period)
    )""",
    """CREATE INDEX IF NOT EXISTS cap_fact_period_idx ON cap_fact (period)""",
    """CREATE INDEX IF NOT EXISTS cap_fact_period_borough_idx ON cap_fact (period, borough)""",
    """CREATE INDEX IF NOT EXISTS cap_fact_period_category_idx ON cap_fact (period, category)""",
    """CREATE TABLE IF NOT EXISTS dim_date (
        period TEXT PRIMARY KEY,
        fiscal_year INTEGER NOT NULL,
        fiscal_quarter INTEGER NOT NULL,
        period_end TEXT NOT NULL
    )""",
]


def init_db(db):
    for statement in SCHEMA:
        db.execute(statement)


class _Tx:
    def __init__(self, con, sql):
        self.con = con
        self._sql = sql

    def execute(self, sql, params=()):
        cur = self.con.cursor()
        cur.execute(self._sql(sql), params)
        return cur
