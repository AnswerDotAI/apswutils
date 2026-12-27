"""APSW-backed SQLite database, table, and view API forked from `sqlite-utils`.

The [sqlite-minutils API](https://AnswerDotAI.github.io/sqlite-minutils/api/db.html) covers the shared database, table and view methods. APSW enables WAL, foreign keys, recursive triggers and a busy timeout by default. Its foreign keys cascade on update and delete. `SQLExpr` distinguishes SQL expressions from literal defaults.
"""
# - order: 1
# - title: Database and tables

# This file is from sqlite-utils and copyright and license is the same as that project
__all__ = ['Database', 'Queryable', 'Table', 'View', 'SQLExpr']

import apsw, apsw.ext, apsw.bestpractice
import logging, re
from contextlib import nullcontext
from typing import Any, Dict, Iterable
from fastcore.utils import asdict
from sqlite_minutils import db as _db
from sqlite_minutils.db import (Queryable, Column, ColumnDetails, ForeignKey, Index, XIndex, XIndexColumn, Trigger,
    ForeignKeyIndicator, ForeignKeysType, Default, DEFAULT, COLUMN_TYPE_MAPPING, SQLITE_MAX_VARS, AlterError,
    NoObviousTable, NoTable, BadPrimaryKey, NotFoundError, PrimaryKeyRequired, InvalidColumns, DescIndex,
    BadMultiValues, jsonify_if_needed, resolve_extracts, validate_column_names, fix_square_braces)
from .utils import chunks, hash_record, suggest_column_types, types_for_column_types, column_affinity, find_spatialite, cursor_row2dict

logger = logging.getLogger('apsw')
logger.setLevel(logging.ERROR)
apsw.ext.log_sqlite(logger=logger)

# We don't use bestpractice.connection_dqs because sqlite-utils allowed doublequotes
apsw.bestpractice.apply((
    apsw.bestpractice.connection_busy_timeout,
    apsw.bestpractice.connection_enable_foreign_keys,
    apsw.bestpractice.connection_optimize,
    apsw.bestpractice.connection_recursive_triggers,
    apsw.bestpractice.connection_wal
))

class SQLExpr:
    def __init__(self, expr, default=False): self.expr, self.default = expr, default
    def __str__(self): return f'SQLExpr: {self.expr}'
    def __repr__(self): return 'UNSET'

def remove_default_sql_exprs(records: Iterable[Dict[str, Any]]):
    for record in records:
        yield {k: v for k, v in asdict(record).items() if type(v) is not SQLExpr or not v.default}

class Table(_db.Table):
    "An APSW table. SQL expressions used as defaults are omitted on insert."
    def _prepare_records(self, records):
        return remove_default_sql_exprs(super()._prepare_records(records))

    def _decode_default_value(self, value):
        if value.startswith("'") and not re.fullmatch(r"'(?:[^']|\\')*'", value): return SQLExpr(value, True)
        return _db.decode_default_value(value, lambda expr: SQLExpr(expr, True))

class View(_db.View):
    "An APSW view."

class Database(_db.Database):
    "Pass a filename, an `apsw.Connection` or `memory=True`. `execute` accepts multiple statements and returns an `apsw.Cursor`."
    table_cls, view_cls = Table, View
    _sql_error = apsw.SQLError
    _counts_error = _unsupported_function = apsw.Error
    _foreign_key_actions = " ON UPDATE CASCADE ON DELETE CASCADE"
    ensure_autocommit_off = nullcontext

    def _connect(self, filename, uri=False):
        if uri: return apsw.Connection(filename, flags=apsw.SQLITE_OPEN_URI | apsw.SQLITE_OPEN_READWRITE)
        return apsw.Connection(filename)

    def _variable_limit(self): return self.conn.limit(apsw.SQLITE_LIMIT_VARIABLE_NUMBER)
    def _set_recursive_triggers(self, enabled): self.conn.pragma('recursive_triggers', enabled)
    def _pragma(self, *args): return self.conn.pragma(*args)
    def _create_function(self, name, arity, fn, **kwargs): self.conn.create_scalar_function(name, fn, arity, **kwargs)

    def _rows(self, cursor):
        cursor.row_trace = cursor_row2dict
        return cursor

    def executescript(self, sql: str) -> apsw.Cursor:
        "Execute multiple statements using APSW's native multi-statement support."
        return self.execute(sql)

    def modify_table_schema(self, tbl_name:str, schema:str):
        """
        Modify table `tbl_name` to use `schema`.

        :param tbl_name: Table to modify schema
        :param schema: New schema
        """
        self.execute("PRAGMA writable_schema=ON")
        self.execute(f"UPDATE sqlite_master SET sql = '{schema}' WHERE type='table' AND name='{tbl_name}'")
        self.execute("PRAGMA writable_schema=OFF")
        self.execute("VACUUM") # force sqlite to reload connections
