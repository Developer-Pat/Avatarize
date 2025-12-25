"""
Database operations for avatar storage.

This module provides database-agnostic operations for
storing and retrieving avatar data.
"""

import sqlite3
from typing import Dict, List, Optional, Any
from pathlib import Path

from .models import Avatar, AvatarVariant, AvatarMetadata, AvatarCollection


class DatabaseOperations:
    """
    Database operations for avatar storage.
    
    This class provides a simple interface for storing and
    retrieving avatars using SQLite as the default backend.
    """
    
    def __init__(self, database_url: str = "avatars.db"):
        """
        Initialize database operations.
        
        Args:
            database_url: SQLite database file path or connection string
        """
        self.database_url = database_url
        self._ensure_tables()
    
    def _get_connection(self):
        """Get database connection."""
        return sqlite3.connect(self.database_url)
    
    def _ensure_tables(self):
        """Ensure required tables exist."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Create avatars table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS avatars (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    original_filename TEXT NOT NULL,
                    source_image_hash TEXT NOT NULL UNIQUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create avatar_variants table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS avatar_variants (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    avatar_id INTEGER NOT NULL,
                    size_type TEXT NOT NULL,
                    width INTEGER NOT NULL,
                    height INTEGER NOT NULL,
                    image_data BLOB NOT NULL,
                    file_size INTEGER NOT NULL,
                    format TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (avatar_id) REFERENCES avatars(id) ON DELETE CASCADE,
                    UNIQUE(avatar_id, size_type)
                )
            """)
            
            # Create avatar_metadata table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS avatar_metadata (
                    avatar_id INTEGER NOT NULL,
                    key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    FOREIGN KEY (avatar_id) REFERENCES avatars(id) ON DELETE CASCADE,
                    PRIMARY KEY (avatar_id, key)
                )
            """)
            
            conn.commit()
    
    def save_avatar(self, avatar: Avatar, variants: List[AvatarVariant]) -> int:
        """
        Save avatar and its variants to database.
        
        Args:
            avatar: Avatar instance to save
            variants: List of avatar variants
            
        Returns:
            Avatar ID
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            try:
                # Insert or update avatar
                if avatar.id is None:
                    cursor.execute("""
                        INSERT INTO avatars (original_filename, source_image_hash)
                        VALUES (?, ?)
                    """, (avatar.original_filename, avatar.source_image_hash))
                    avatar_id = cursor.lastrowid
                else:
                    cursor.execute("""
                        UPDATE avatars 
                        SET original_filename = ?, source_image_hash = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                    """, (avatar.original_filename, avatar.source_image_hash, avatar.id))
                    avatar_id = avatar.id
                
                # Insert variants
                for variant in variants:
                    cursor.execute("""
                        INSERT OR REPLACE INTO avatar_variants 
                        (avatar_id, size_type, width, height, image_data, file_size, format)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        avatar_id, variant.size_type, variant.width, variant.height,
                        variant.image_data, variant.file_size, variant.format
                    ))
                
                # Insert metadata
                for key, value in avatar.metadata.items():
                    cursor.execute("""
                        INSERT OR REPLACE INTO avatar_metadata (avatar_id, key, value)
                        VALUES (?, ?, ?)
                    """, (avatar_id, key, value))
                
                conn.commit()
                return avatar_id
                
            except Exception as e:
                conn.rollback()
                raise e
    
    def get_avatar(self, avatar_id: int) -> Optional[AvatarCollection]:
        """
        Get avatar and all its variants.
        
        Args:
            avatar_id: Avatar ID
            
        Returns:
            AvatarCollection or None if not found
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Get avatar
            cursor.execute("SELECT * FROM avatars WHERE id = ?", (avatar_id,))
            avatar_row = cursor.fetchone()
            
            if not avatar_row:
                return None
            
            # Create Avatar instance
            avatar = Avatar(
                id=avatar_row[0],
                original_filename=avatar_row[1],
                source_image_hash=avatar_row[2],
                created_at=avatar_row[3],
                updated_at=avatar_row[4]
            )
            
            collection = AvatarCollection(avatar)
            
            # Get variants
            cursor.execute("SELECT * FROM avatar_variants WHERE avatar_id = ?", (avatar_id,))
            variant_rows = cursor.fetchall()
            
            for row in variant_rows:
                variant = AvatarVariant(
                    id=row[0],
                    avatar_id=row[1],
                    size_type=row[2],
                    width=row[3],
                    height=row[4],
                    image_data=row[5],
                    file_size=row[6],
                    format=row[7]
                )
                collection.add_variant(variant)
            
            # Get metadata
            cursor.execute("SELECT * FROM avatar_metadata WHERE avatar_id = ?", (avatar_id,))
            metadata_rows = cursor.fetchall()
            
            for row in metadata_rows:
                metadata = AvatarMetadata(
                    avatar_id=row[0],
                    key=row[1],
                    value=row[2]
                )
                collection.add_metadata(metadata)
            
            return collection
    
    def get_avatar_variant(self, avatar_id: int, size_type: str) -> Optional[AvatarVariant]:
        """
        Get specific avatar variant.
        
        Args:
            avatar_id: Avatar ID
            size_type: Size type (e.g., 'small', 'medium')
            
        Returns:
            AvatarVariant or None if not found
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT * FROM avatar_variants 
                WHERE avatar_id = ? AND size_type = ?
            """, (avatar_id, size_type))
            
            row = cursor.fetchone()
            if not row:
                return None
            
            return AvatarVariant(
                id=row[0],
                avatar_id=row[1],
                size_type=row[2],
                width=row[3],
                height=row[4],
                image_data=row[5],
                file_size=row[6],
                format=row[7]
            )
    
    def find_avatar_by_hash(self, source_hash: str) -> Optional[Avatar]:
        """
        Find avatar by source image hash.
        
        Args:
            source_hash: SHA-256 hash of source image
            
        Returns:
            Avatar or None if not found
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM avatars WHERE source_image_hash = ?", (source_hash,))
            row = cursor.fetchone()
            
            if not row:
                return None
            
            return Avatar(
                id=row[0],
                original_filename=row[1],
                source_image_hash=row[2],
                created_at=row[3],
                updated_at=row[4]
            )
    
    def delete_avatar(self, avatar_id: int) -> bool:
        """
        Delete avatar and all its variants.
        
        Args:
            avatar_id: Avatar ID
            
        Returns:
            True if deleted, False if not found
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("DELETE FROM avatars WHERE id = ?", (avatar_id,))
            deleted = cursor.rowcount > 0
            
            conn.commit()
            return deleted
    
    def list_avatars(self, limit: int = 100, offset: int = 0) -> List[Avatar]:
        """
        List all avatars with pagination.
        
        Args:
            limit: Maximum number of avatars to return
            offset: Number of avatars to skip
            
        Returns:
            List of Avatar instances
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT * FROM avatars 
                ORDER BY created_at DESC 
                LIMIT ? OFFSET ?
            """, (limit, offset))
            
            rows = cursor.fetchall()
            avatars = []
            
            for row in rows:
                avatar = Avatar(
                    id=row[0],
                    original_filename=row[1],
                    source_image_hash=row[2],
                    created_at=row[3],
                    updated_at=row[4]
                )
                avatars.append(avatar)
            
            return avatars
    
    def get_database_stats(self) -> Dict[str, Any]:
        """
        Get database statistics.
        
        Returns:
            Dictionary with database statistics
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            stats = {}
            
            # Count avatars
            cursor.execute("SELECT COUNT(*) FROM avatars")
            stats['total_avatars'] = cursor.fetchone()[0]
            
            # Count variants
            cursor.execute("SELECT COUNT(*) FROM avatar_variants")
            stats['total_variants'] = cursor.fetchone()[0]
            
            # Total storage used
            cursor.execute("SELECT SUM(file_size) FROM avatar_variants")
            total_size = cursor.fetchone()[0] or 0
            stats['total_storage_bytes'] = total_size
            
            # Average variants per avatar
            if stats['total_avatars'] > 0:
                stats['avg_variants_per_avatar'] = stats['total_variants'] / stats['total_avatars']
            else:
                stats['avg_variants_per_avatar'] = 0
            
            return stats