"""
PostgreSQL database adapter.

This module provides PostgreSQL-specific implementation of the
database adapter interface for storing avatar data.
"""

import logging
import psycopg
from typing import Dict, List, Optional, Any
from datetime import datetime

from .base import DatabaseAdapter
from .models import Avatar, AvatarVariant, AvatarMetadata, AvatarCollection


logger = logging.getLogger(__name__)


class PostgreSQLAdapter(DatabaseAdapter):
    """
    PostgreSQL database adapter for avatar storage.
    
    This class implements the DatabaseAdapter interface for PostgreSQL,
    providing optimized operations for PostgreSQL databases.
    """
    
    def __init__(self, connection_string: str):
        """
        Initialize PostgreSQL adapter.
        
        Args:
            connection_string: PostgreSQL connection string
        """
        self.connection_string = connection_string
        self.connection = None
        self.ensure_tables()
    
    def connect(self) -> bool:
        """Connect to PostgreSQL database."""
        try:
            self.connection = psycopg.connect(self.connection_string)
            logger.info("Connected to PostgreSQL database")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to PostgreSQL: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from PostgreSQL database."""
        if self.connection:
            self.connection.close()
            self.connection = None
            logger.info("Disconnected from PostgreSQL database")
    
    def ensure_tables(self):
        """Ensure required tables exist in PostgreSQL."""
        if not self.connection:
            self.connect()
        
        with self.connection.cursor() as cursor:
            # Create avatars table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS avatars (
                    id SERIAL PRIMARY KEY,
                    original_filename TEXT NOT NULL,
                    source_image_hash TEXT NOT NULL UNIQUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create avatar_variants table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS avatar_variants (
                    id SERIAL PRIMARY KEY,
                    avatar_id INTEGER NOT NULL,
                    size_type TEXT NOT NULL,
                    width INTEGER NOT NULL,
                    height INTEGER NOT NULL,
                    image_data BYTEA NOT NULL,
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
            
            # Create indexes for better performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_avatars_hash ON avatars(source_image_hash)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_variants_avatar_id ON avatar_variants(avatar_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_variants_size_type ON avatar_variants(size_type)")
            
            self.connection.commit()
            logger.info("PostgreSQL tables ensured")
    
    def save_avatar(self, avatar: Avatar, variants: List[AvatarVariant]) -> int:
        """
        Save avatar and its variants to PostgreSQL.
        
        Args:
            avatar: Avatar instance to save
            variants: List of avatar variants
            
        Returns:
            Avatar ID
        """
        if not self.connection:
            self.connect()
        
        with self.connection.cursor() as cursor:
            try:
                # Insert or update avatar
                if avatar.id is None:
                    cursor.execute("""
                        INSERT INTO avatars (original_filename, source_image_hash)
                        VALUES (%s, %s)
                        RETURNING id
                    """, (avatar.original_filename, avatar.source_image_hash))
                    avatar_id = cursor.fetchone()[0]
                else:
                    cursor.execute("""
                        UPDATE avatars 
                        SET original_filename = %s, source_image_hash = %s, updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s
                    """, (avatar.original_filename, avatar.source_image_hash, avatar.id))
                    avatar_id = avatar.id
                
                # Insert variants using PostgreSQL's ON CONFLICT for upsert
                for variant in variants:
                    cursor.execute("""
                        INSERT INTO avatar_variants 
                        (avatar_id, size_type, width, height, image_data, file_size, format)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (avatar_id, size_type) DO UPDATE SET
                            width = EXCLUDED.width,
                            height = EXCLUDED.height,
                            image_data = EXCLUDED.image_data,
                            file_size = EXCLUDED.file_size,
                            format = EXCLUDED.format,
                            created_at = CURRENT_TIMESTAMP
                    """, (
                        avatar_id, variant.size_type, variant.width, variant.height,
                        variant.image_data, variant.file_size, variant.format
                    ))
                
                # Insert metadata using PostgreSQL's ON CONFLICT for upsert
                for key, value in avatar.metadata.items():
                    cursor.execute("""
                        INSERT INTO avatar_metadata (avatar_id, key, value)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (avatar_id, key) DO UPDATE SET
                            value = EXCLUDED.value
                    """, (avatar_id, key, value))
                
                self.connection.commit()
                logger.info(f"Saved avatar {avatar_id} with {len(variants)} variants")
                return avatar_id
                
            except Exception as e:
                self.connection.rollback()
                logger.error(f"Failed to save avatar: {e}")
                raise e
    
    def get_avatar(self, avatar_id: int) -> Optional[AvatarCollection]:
        """
        Get avatar and all its variants from PostgreSQL.
        
        Args:
            avatar_id: Avatar ID
            
        Returns:
            AvatarCollection or None if not found
        """
        if not self.connection:
            self.connect()
        
        with self.connection.cursor() as cursor:
            # Get avatar
            cursor.execute("SELECT * FROM avatars WHERE id = %s", (avatar_id,))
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
            cursor.execute("SELECT * FROM avatar_variants WHERE avatar_id = %s", (avatar_id,))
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
            cursor.execute("SELECT * FROM avatar_metadata WHERE avatar_id = %s", (avatar_id,))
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
        Get specific avatar variant from PostgreSQL.
        
        Args:
            avatar_id: Avatar ID
            size_type: Size type (e.g., 'small', 'medium')
            
        Returns:
            AvatarVariant or None if not found
        """
        if not self.connection:
            self.connect()
        
        with self.connection.cursor() as cursor:
            cursor.execute("""
                SELECT * FROM avatar_variants 
                WHERE avatar_id = %s AND size_type = %s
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
        Find avatar by source image hash in PostgreSQL.
        
        Args:
            source_hash: SHA-256 hash of source image
            
        Returns:
            Avatar or None if not found
        """
        if not self.connection:
            self.connect()
        
        with self.connection.cursor() as cursor:
            cursor.execute("SELECT * FROM avatars WHERE source_image_hash = %s", (source_hash,))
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
        Delete avatar and all its variants from PostgreSQL.
        
        Args:
            avatar_id: Avatar ID
            
        Returns:
            True if deleted, False if not found
        """
        if not self.connection:
            self.connect()
        
        with self.connection.cursor() as cursor:
            cursor.execute("DELETE FROM avatars WHERE id = %s", (avatar_id,))
            deleted = cursor.rowcount > 0
            
            self.connection.commit()
            if deleted:
                logger.info(f"Deleted avatar {avatar_id}")
            return deleted
    
    def list_avatars(self, limit: int = 100, offset: int = 0) -> List[Avatar]:
        """
        List all avatars with pagination from PostgreSQL.
        
        Args:
            limit: Maximum number of avatars to return
            offset: Number of avatars to skip
            
        Returns:
            List of Avatar instances
        """
        if not self.connection:
            self.connect()
        
        with self.connection.cursor() as cursor:
            cursor.execute("""
                SELECT * FROM avatars 
                ORDER BY created_at DESC 
                LIMIT %s OFFSET %s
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
        Get PostgreSQL database statistics.
        
        Returns:
            Dictionary with database statistics
        """
        if not self.connection:
            self.connect()
        
        with self.connection.cursor() as cursor:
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
            
            # PostgreSQL-specific stats
            cursor.execute("SELECT pg_size_pretty(pg_database_size(current_database()))")
            stats['database_size'] = cursor.fetchone()[0]
            
            return stats
    
    def batch_save_avatars(self, avatar_collections: List[AvatarCollection]) -> Dict[str, Any]:
        """
        Save multiple avatars in batch to PostgreSQL.
        
        Args:
            avatar_collections: List of AvatarCollection instances
            
        Returns:
            Dictionary with batch operation statistics
        """
        if not self.connection:
            self.connect()
        
        stats = {
            'total_processed': len(avatar_collections),
            'successful': 0,
            'failed': 0,
            'errors': []
        }
        
        for collection in avatar_collections:
            try:
                self.save_avatar(collection.avatar, collection.variants)
                stats['successful'] += 1
            except Exception as e:
                stats['failed'] += 1
                stats['errors'].append(str(e))
                logger.error(f"Failed to save avatar in batch: {e}")
        
        logger.info(f"Batch save completed: {stats['successful']} successful, {stats['failed']} failed")
        return stats
    
    def batch_delete_avatars(self, avatar_ids: List[int]) -> Dict[str, Any]:
        """
        Delete multiple avatars in batch from PostgreSQL.
        
        Args:
            avatar_ids: List of avatar IDs to delete
            
        Returns:
            Dictionary with batch operation statistics
        """
        if not self.connection:
            self.connect()
        
        stats = {
            'total_requested': len(avatar_ids),
            'deleted': 0,
            'failed': 0,
            'errors': []
        }
        
        for avatar_id in avatar_ids:
            try:
                if self.delete_avatar(avatar_id):
                    stats['deleted'] += 1
                else:
                    stats['failed'] += 1
                    stats['errors'].append(f"Avatar {avatar_id} not found")
            except Exception as e:
                stats['failed'] += 1
                stats['errors'].append(str(e))
                logger.error(f"Failed to delete avatar {avatar_id} in batch: {e}")
        
        logger.info(f"Batch delete completed: {stats['deleted']} deleted, {stats['failed']} failed")
        return stats
    
    @classmethod
    def from_params(cls, host: str, port: int = 5432, database: str = "avatarize",
                   user: str = "postgres", password: str = "") -> 'PostgreSQLAdapter':
        """
        Create PostgreSQL adapter from connection parameters.
        
        Args:
            host: Database host
            port: Database port (default: 5432)
            database: Database name (default: avatarize)
            user: Database user (default: postgres)
            password: Database password
            
        Returns:
            PostgreSQLAdapter instance
        """
        connection_string = f"postgresql://{user}:{password}@{host}:{port}/{database}"
        return cls(connection_string)