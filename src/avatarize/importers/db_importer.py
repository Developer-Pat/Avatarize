"""
Database-to-database import functionality.

This module provides classes for importing avatars from
one database to another.
"""

import logging
from typing import Dict, List, Optional, Any
from pathlib import Path

from ..database.base import DatabaseAdapter, DatabaseAdapterFactory
from ..database.models import AvatarCollection


logger = logging.getLogger(__name__)


class DatabaseImporter:
    """
    Import avatars from another database.
    
    This class provides functionality to import avatars from
    a source database to a target database.
    """
    
    def __init__(self, target_db: DatabaseAdapter):
        """
        Initialize database importer.
        
        Args:
            target_db: Target database adapter instance
        """
        self.target_db = target_db
        self.source_db = None
    
    def import_from_database(self, source_db_params: Dict, avatar_ids: Optional[List[int]] = None) -> Dict[str, Any]:
        """
        Import avatars from another database.
        
        Args:
            source_db_params: Source database connection parameters
            avatar_ids: Optional list of specific avatar IDs to import
            
        Returns:
            Dictionary with import statistics
        """
        stats = {
            'total_processed': 0,
            'imported': 0,
            'duplicates_skipped': 0,
            'errors': 0,
            'error_details': []
        }
        
        try:
            # Connect to source database
            self.source_db = self._create_source_adapter(source_db_params)
            if not self.source_db.connect():
                raise ConnectionError("Failed to connect to source database")
            
            # Get avatars to import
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
                # Import all avatars
                avatars = self.source_db.list_avatars(limit=10000)  # Large limit for batch import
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
            
            # Import each avatar collection
            for collection in avatar_collections:
                try:
                    # Check for duplicates in target database
                    existing_avatar = self.target_db.find_avatar_by_hash(collection.avatar.source_image_hash)
                    if existing_avatar:
                        logger.info(f"Skipping duplicate avatar with hash {collection.avatar.source_image_hash}")
                        stats['duplicates_skipped'] += 1
                        continue
                    
                    # Import avatar and variants
                    avatar_id = self.target_db.save_avatar(collection.avatar, collection.variants)
                    logger.info(f"Imported avatar {avatar_id} from source database")
                    stats['imported'] += 1
                    
                except Exception as e:
                    stats['errors'] += 1
                    stats['error_details'].append(f"Failed to import avatar {collection.avatar.id}: {str(e)}")
                    logger.error(f"Failed to import avatar {collection.avatar.id}: {e}")
            
            logger.info(f"Database import completed: {stats['imported']} imported, "
                       f"{stats['duplicates_skipped']} duplicates skipped, {stats['errors']} errors")
            
        except Exception as e:
            stats['errors'] += 1
            stats['error_details'].append(f"Import process failed: {str(e)}")
            logger.error(f"Database import process failed: {e}")
        
        finally:
            # Clean up source database connection
            if self.source_db:
                self.source_db.disconnect()
        
        return stats
    
    def import_batch(self, source_db_params: Dict, batch_size: int = 100) -> Dict[str, Any]:
        """
        Import avatars in batches from source database.
        
        Args:
            source_db_params: Source database connection parameters
            batch_size: Number of avatars to process in each batch
            
        Returns:
            Dictionary with batch import statistics
        """
        stats = {
            'total_processed': 0,
            'imported': 0,
            'duplicates_skipped': 0,
            'errors': 0,
            'batches_processed': 0,
            'error_details': []
        }
        
        try:
            # Connect to source database
            self.source_db = self._create_source_adapter(source_db_params)
            if not self.source_db.connect():
                raise ConnectionError("Failed to connect to source database")
            
            offset = 0
            while True:
                # Get batch of avatars
                avatars = self.source_db.list_avatars(limit=batch_size, offset=offset)
                if not avatars:
                    break  # No more avatars to process
                
                batch_stats = {
                    'processed': 0,
                    'imported': 0,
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
                        
                        # Import avatar
                        self.target_db.save_avatar(collection.avatar, collection.variants)
                        batch_stats['imported'] += 1
                        
                    except Exception as e:
                        batch_stats['errors'] += 1
                        stats['error_details'].append(f"Failed to import avatar {avatar.id}: {str(e)}")
                        logger.error(f"Failed to import avatar {avatar.id} in batch: {e}")
                
                # Update overall statistics
                stats['total_processed'] += batch_stats['processed']
                stats['imported'] += batch_stats['imported']
                stats['duplicates_skipped'] += batch_stats['duplicates_skipped']
                stats['errors'] += batch_stats['errors']
                stats['batches_processed'] += 1
                
                logger.info(f"Batch {stats['batches_processed']}: "
                           f"{batch_stats['imported']} imported, "
                           f"{batch_stats['duplicates_skipped']} duplicates skipped, "
                           f"{batch_stats['errors']} errors")
                
                offset += batch_size
            
            logger.info(f"Batch import completed: {stats['batches_processed']} batches, "
                       f"{stats['imported']} imported, {stats['duplicates_skipped']} duplicates skipped, "
                       f"{stats['errors']} errors")
            
        except Exception as e:
            stats['errors'] += 1
            stats['error_details'].append(f"Batch import process failed: {str(e)}")
            logger.error(f"Batch import process failed: {e}")
        
        finally:
            if self.source_db:
                self.source_db.disconnect()
        
        return stats
    
    def _create_source_adapter(self, source_db_params: Dict) -> DatabaseAdapter:
        """
        Create source database adapter from parameters.
        
        Args:
            source_db_params: Source database connection parameters
            
        Returns:
            DatabaseAdapter instance
            
        Raises:
            ValueError: If source database parameters are invalid
        """
        if 'connection_string' in source_db_params:
            return DatabaseAdapterFactory.create_adapter(source_db_params['connection_string'])
        elif 'db_type' in source_db_params:
            return DatabaseAdapterFactory.create_adapter_by_type(
                source_db_params['db_type'],
                **{k: v for k, v in source_db_params.items() if k != 'db_type'}
            )
        else:
            raise ValueError("Source database parameters must include 'connection_string' or 'db_type'")