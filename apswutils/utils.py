"""Row streaming, column-type inference, hashing, and SpatiaLite helpers for `apswutils`."""
# - order: 2
# - title: Utilities
from sqlite_minutils.utils import *
from sqlite_minutils.utils import (__all__ as _shared, SPATIALITE_PATHS, ORIGINAL_CSV_FIELD_SIZE_LIMIT,
    UpdateWrapper, NullProgressBar, IGNORE, SET_NULL)

__all__ = [*_shared, 'cursor_row2dict']

def cursor_row2dict(cursor, row):
    """Converts a cursor row into a dict with columns as keys"""
    columns = [d[0] for d in cursor.get_description()]
    return dict(zip(columns, row))
