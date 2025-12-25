"""
Database-to-database export functionality.

This module provides classes for exporting avatars from
one database to another.
"""

import logging
from typing import Dict, List, Optional, Any
from pathlib import Path

from ..database.base import DatabaseAdapterFactory
from ..database.models import AvatarCollection


logger = logging.getLogger(__name__)


class DatabaseExporter:
    """
    Export avatars to another database.
    
    This class provides functionality to export avatars from
    a source database to a target database.
    
    Available methods:
    - export_to_database: Export avatars to target database
    - export_batch: Export avatars in batches
    - export_by_size: Export avatars of specific size
    """
    
    def __init__(self, source_db):
        """
        Initialize database exporter.
        
        Args:
            source_db: Source database adapter instance
        """
        self.source_db = source_db
        self.target_db = None
    
    def export_to_database(self, target_db_params: Dict, avatar_ids: Optional[List[int]] = None) -> Dict[str, Any]:
        """
        Export avatars to another database.
        
        Args:
            target_db_params: Target database connection parameters
            avatar_ids: Optional list of specific avatar IDs to export
            
        Returns:
            Dictionary with export statistics
        """
        stats = {
            'total_processed': 0,
            'exported': 0,
            'duplicates_skipped': 0,
            'errors': 0,
            'error_details': []
        }
        
        try:
            # Connect to target database
            self.target_db = self._create_target_adapter(target_db_params)
            if not self.target_db.connect():
                raise ConnectionError("Failed to connect to target database")
            
            # Ensure target database tables exist
            self.target_db.ensure_tables()
            
            # Get avatars to export
            if avatar_ids:
                avatar_collections = []
                for avatar_id in avatar_ids:
                    try:
                        collection = self.source_db.get_avatar(avatar_id)
                        if collection:
                            avatar_collections.append(collection)
                    except Exception as e:
                        stats['errors'] += 1
                        stats['error_details'].append(f"Failed to get avatar {avatar_id}: {str(e)}")
                        logger.error(f"Failed to get avatar {avatar_id} from source: {e}")
            else:
                # Export all avatars
                avatars = self.source_db.list_avatars(limit=10000)  # Large limit for batch export
                avatar_collections = []
                for avatar in avatars:
                    try:
                        collection = self.source_db.get_avatar(avatar.id)
                        if collection:
                            avatar_collections.append(collection)
                    except Exception as e:
                        stats['errors'] += 1
                        stats['error_details'].append(f"Failed to get avatar {avatar.id}: {str(e)}")
                        logger.error(f"Failed to get avatar {avatar.id} from source: {e}")
            
            stats['total_processed'] = len(avatar_collections)
            
            # Export each avatar collection
            for collection in avatar_collections:
                try:
                    # Check for duplicates in target database
                    existing_avatar = self.target_db.find_avatar_by_hash(collection.avatar.source_image_hash)
                    if existing_avatar:
                        logger.info(f"Skipping duplicate avatar with hash {collection.avatar.source_image_hash}")
                        stats['duplicates_skipped'] += 1
                        continue
                    
                    # Export avatar and variants
                    avatar_id = self.target_db.save_avatar(collection.avatar, collection.variants)
                    logger.info(f"Exported avatar {collection.avatar.id} to target database as {avatar_id}")
                    stats['exported'] += 1
                    
                except Exception as e:
                    stats['errors'] += 1
                    stats['error_details'].append(f"Failed to export avatar {collection.avatar.id}: {str(e)}")
                    logger.error(f"Failed to export avatar {collection.avatar.id}: {e}")
            
            logger.info(f"Database export completed: {stats['exported']} exported, "
                       f"{stats['duplicates_skipped']} duplicates skipped, {stats['errors']} errors")
            
        except Exception as e:
            stats['errors'] += 1
            stats['error_details'].append(f"Export process failed: {str(e)}")
            logger.error(f"Database export process failed: {e}")
        
        finally:
            # Clean up target database connection
            if self.target_db:
                self.target_db.disconnect()
        
        return stats
    
    def export_batch(self, target_db_params: Dict, batch_size: int = 100) -> Dict[str, Any]:
        """
        Export avatars in batches to target database.
        
        Args:
            target_db_params: Target database connection parameters
            batch_size: Number of avatars to process in each batch
            
        Returns:
            Dictionary with batch export statistics
        """
        stats = {
            'total_processed': 0,
            'exported': 0,
            'duplicates_skipped': 0,
            'errors': 0,
            'batches_processed': 0,
            'error_details': []
        }
        
        try:
            # Connect to target database
            self.target_db = self._create_target_adapter(target_db_params)
            if not self.target_db.connect():
                raise ConnectionError("Failed to connect to target database")
            
            # Ensure target database tables exist
            self.target_db.ensure_tables()
            
            offset = 0
            while True:
                # Get batch of avatars
                avatars = self.source_db.list_avatars(limit=batch_size, offset=offset)
                if not avatars:
                    break  # No more avatars to process
                
                batch_stats = {
                    'processed': 0,
                    'exported': 0,
                    'duplicates_skipped': 0,
                    'errors': 0
                }
                
                for avatar in avatars:
                    try:
                        collection = self.source_db.get_avatar(avatar.id)
                        if not collection:
                            continue
                        
                        batch_stats['processed'] += 1
                        
                        # Check for duplicates
                        existing_avatar = self.target_db.find_avatar_by_hash(collection.avatar.source_image_hash)
                        if existing_avatar:
                            batch_stats['duplicates_skipped'] += 1
                            continue
                        
                        # Export avatar
                        self.target_db.save_avatar(collection.avatar, collection.variants)
                        batch_stats['exported'] += 1
                        
                    except Exception as e:
                        batch_stats['errors'] += 1
                        stats['error_details'].append(f"Failed to export avatar {avatar.id}: {str(e)}")
                        logger.error(f"Failed to export avatar {avatar.id} in batch: {e}")
                
                # Update overall statistics
                stats['total_processed'] += batch_stats['processed']
                stats['exported'] += batch_stats['exported']
                stats['duplicates_skipped'] += batch_stats['duplicates_skipped']
                stats['errors'] += batch_stats['errors']
                stats['batches_processed'] += 1
                
                logger.info(f"Batch {stats['batches_processed']}: "
                           f"{batch_stats['exported']} exported, "
                           f"{batch_stats['duplicates_skipped']} duplicates skipped, "
                           f"{batch_stats['errors']} errors")
                
                offset += batch_size
            
            logger.info(f"Batch export completed: {stats['batches_processed']} batches, "
                       f"{stats['exported']} exported, {stats['duplicates_skipped']} duplicates skipped, "
                       f"{stats['errors']} errors")
            
        except Exception as e:
            stats['errors'] += 1
            stats['error_details'].append(f"Batch export process failed: {str(e)}")
            logger.error(f"Batch export process failed: {e}")
        
        finally:
            if self.target_db:
                self.target_db.disconnect()
        
        return stats
    
    def export_by_size(self, target_db_params: Dict, size_type: str) -> Dict[str, Any]:
        """
        Export avatars of specific size to target database.
        
        Args:
            target_db_params: Target database connection parameters
            size_type: Size type to export (e.g., 'small', 'medium')
            
        Returns:
            Dictionary with export statistics
        """
        stats = {
            'total_processed': 0,
            'exported': 0,
            'duplicates_skipped': 0,
            'errors': 0,
            'error_details': []
        }
        
        try:
            # Connect to target database
            self.target_db = self._create_target_adapter(target_db_params)
            if not self.target_db.connect():
                raise ConnectionError("Failed to connect to target database")
            
            # Ensure target database tables exist
            self.target_db.ensure_tables()
            
            # Get all avatars from source
            avatars = self.source_db.list_avatars(limit=10000)
            
            for avatar in avatars:
                try:
                    collection = self.source_db.get_avatar(avatar.id)
                    if not collection:
                        continue
                    
                    stats['total_processed'] += 1
                    
                    # Check if avatar has the requested size variant
                    target_variant = collection.get_variant(size_type)
                    if not target_variant:
                        continue  # Skip avatars without the requested size
                    
                    # Check for duplicates in target database
                    existing_avatar = self.target_db.find_avatar_by_hash(collection.avatar.source_image_hash)
                    if existing_avatar:
                        stats['duplicates_skipped'] += 1
                        continue
                    
                    # Export avatar with only the requested size variant
                    avatar_id = self.target_db.save_avatar(collection.avatar, [target_variant])
                    logger.info(f"Exported avatar {collection.avatar.id} (size: {size_type}) to target database as {avatar_id}")
                    stats['exported'] += 1
                    
                except Exception as e:
                    stats['errors'] += 1
                    stats['error_details'].append(f"Failed to export avatar {avatar.id}: {str(e)}")
                    logger.error(f"Failed to export avatar {avatar.id}: {e}")
            
            logger.info(f"Size-based export completed: {stats['exported']} exported, "
                       f"{stats['duplicates_skipped']} duplicates skipped, {stats['errors']} errors")
            
        except Exception as e:
            stats['errors'] += 1
            stats['error_details'].append(f"Size-based export process failed: {str(e)}")
            logger.error(f"Size-based export process failed: {e}")
        
        finally:
            if self.target_db:
                self.target_db.disconnect()
        
        return stats
    
    def _create_target_adapter(self, target_db_params: Dict) -> DatabaseAdapter:
        """
        Create target database adapter from parameters.
        
        Args:
            target_db_params: Target database connection parameters
            
        Returns:
            DatabaseAdapter instance
            
        Raises:
            ValueError: If target database parameters are invalid
        """
        if 'connection_string' in target_db_params:
            return DatabaseAdapterFactory.create_adapter(target_db_params['connection_string'])
        elif 'db_type' in target_db_params:
            return DatabaseAdapterFactory.create_adapter_by_type(
                target_db_params['db_type'],
                **{k: v for k, v in target_db_params.items() if k != 'db_type'}
            )
        else:
            raise ValueError("Target database parameters must include 'connection_string' or 'db_type'")