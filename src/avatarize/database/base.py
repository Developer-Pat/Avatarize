"""
Base database adapter interface.

This module defines the abstract base class for database adapters,
providing a common interface for different database backends.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from pathlib import Path

from .models import Avatar, AvatarVariant, AvatarCollection


class DatabaseAdapter(ABC):
    """
    Abstract base class for database adapters.
    
    This class defines the common interface that all database
    adapters must implement, allowing for database-agnostic
    operations across different backends.
    """
    
    @abstractmethod
    def __init__(self, connection_string: str):
        """
        Initialize database adapter.
        
        Args:
            connection_string: Database connection string or URL
        """
        pass
    
    @abstractmethod
    def connect(self) -> bool:
        """
        Connect to the database.
        
        Returns:
            True if connection successful, False otherwise
        """
        pass
    
    @abstractmethod
    def disconnect(self):
        """Disconnect from the database."""
        pass
    
    @abstractmethod
    def ensure_tables(self):
        """Ensure required tables exist."""
        pass
    
    @abstractmethod
    def save_avatar(self, avatar: Avatar, variants: List[AvatarVariant]) -> int:
        """
        Save avatar and its variants to database.
        
        Args:
            avatar: Avatar instance to save
            variants: List of avatar variants
            
        Returns:
            Avatar ID
        """
        pass
    
    @abstractmethod
    def get_avatar(self, avatar_id: int) -> Optional[AvatarCollection]:
        """
        Get avatar and all its variants.
        
        Args:
            avatar_id: Avatar ID
            
        Returns:
            AvatarCollection or None if not found
        """
        pass
    
    @abstractmethod
    def get_avatar_variant(self, avatar_id: int, size_type: str) -> Optional[AvatarVariant]:
        """
        Get specific avatar variant.
        
        Args:
            avatar_id: Avatar ID
            size_type: Size type (e.g., 'small', 'medium')
            
        Returns:
            AvatarVariant or None if not found
        """
        pass
    
    @abstractmethod
    def find_avatar_by_hash(self, source_hash: str) -> Optional[Avatar]:
        """
        Find avatar by source image hash.
        
        Args:
            source_hash: SHA-256 hash of source image
            
        Returns:
            Avatar or None if not found
        """
        pass
    
    @abstractmethod
    def delete_avatar(self, avatar_id: int) -> bool:
        """
        Delete avatar and all its variants.
        
        Args:
            avatar_id: Avatar ID
            
        Returns:
            True if deleted, False if not found
        """
        pass
    
    @abstractmethod
    def list_avatars(self, limit: int = 100, offset: int = 0) -> List[Avatar]:
        """
        List all avatars with pagination.
        
        Args:
            limit: Maximum number of avatars to return
            offset: Number of avatars to skip
            
        Returns:
            List of Avatar instances
        """
        pass
    
    @abstractmethod
    def get_database_stats(self) -> Dict[str, Any]:
        """
        Get database statistics.
        
        Returns:
            Dictionary with database statistics
        """
        pass
    
    @abstractmethod
    def batch_save_avatars(self, avatar_collections: List[AvatarCollection]) -> Dict[str, Any]:
        """
        Save multiple avatars in batch.
        
        Args:
            avatar_collections: List of AvatarCollection instances
            
        Returns:
            Dictionary with batch operation statistics
        """
        pass
    
    @abstractmethod
    def batch_delete_avatars(self, avatar_ids: List[int]) -> Dict[str, Any]:
        """
        Delete multiple avatars in batch.
        
        Args:
            avatar_ids: List of avatar IDs to delete
            
        Returns:
            Dictionary with batch operation statistics
        """
        pass


class DatabaseAdapterFactory:
    """
    Factory class for creating database adapters.
    
    This class provides a unified way to create database adapters
    based on connection string or database type.
    """
    
    @staticmethod
    def create_adapter(connection_string: str) -> DatabaseAdapter:
        """
        Create a database adapter based on connection string.
        
        Args:
            connection_string: Database connection string
            
        Returns:
            DatabaseAdapter instance
            
        Raises:
            ValueError: If connection string format is invalid
            ImportError: If required database driver is not available
        """
        # Parse connection string to determine database type
        if connection_string.startswith("postgresql://") or connection_string.startswith("postgres://"):
            from . import POSTGRES_AVAILABLE, PostgreSQLAdapter
            if not POSTGRES_AVAILABLE:
                raise ImportError(
                    "PostgreSQL adapter requires psycopg package. "
                    "Install with: pip install psycopg[binary]"
                )
            return PostgreSQLAdapter(connection_string)
        elif connection_string.endswith(".db") or ":memory:" in connection_string:
            from .sqlite_adapter import SQLiteAdapter
            return SQLiteAdapter(connection_string)
        else:
            # Default to SQLite for file paths
            from .sqlite_adapter import SQLiteAdapter
            return SQLiteAdapter(connection_string)
    
    @staticmethod
    def create_adapter_by_type(db_type: str, **kwargs) -> DatabaseAdapter:
        """
        Create a database adapter by type.
        
        Args:
            db_type: Database type ('sqlite', 'postgresql')
            **kwargs: Database-specific connection parameters
            
        Returns:
            DatabaseAdapter instance
            
        Raises:
            ValueError: If database type is not supported
        """
        if db_type == "sqlite":
            from .sqlite_adapter import SQLiteAdapter
            database_path = kwargs.get('database_path', 'avatars.db')
            return SQLiteAdapter(database_path)
        elif db_type == "postgresql":
            from . import POSTGRES_AVAILABLE, PostgreSQLAdapter
            if not POSTGRES_AVAILABLE:
                raise ImportError(
                    "PostgreSQL adapter requires psycopg package. "
                    "Install with: pip install psycopg[binary]"
                )
            return PostgreSQLAdapter.from_params(**kwargs)
        else:
            raise ValueError(f"Unsupported database type: {db_type}")