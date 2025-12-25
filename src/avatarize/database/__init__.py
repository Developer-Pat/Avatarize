"""
Database package for avatar storage.

This package provides database-agnostic operations for storing
and retrieving avatar data across different database backends.
"""

from .base import DatabaseAdapter, DatabaseAdapterFactory
from .models import Avatar, AvatarVariant, AvatarMetadata, AvatarCollection
from .sqlite_adapter import SQLiteAdapter

# PostgreSQL adapter is optional - only import if psycopg is available
try:
    from .postgres_adapter import PostgreSQLAdapter
    POSTGRES_AVAILABLE = True
except ImportError:
    POSTGRES_AVAILABLE = False
    PostgreSQLAdapter = None

__all__ = [
    'DatabaseAdapter',
    'DatabaseAdapterFactory',
    'Avatar',
    'AvatarVariant',
    'AvatarMetadata',
    'AvatarCollection',
    'SQLiteAdapter',
    'PostgreSQLAdapter',
    'POSTGRES_AVAILABLE',
]