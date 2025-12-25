"""
File-based export functionality.

This module provides classes for exporting avatars from
the avatarize system to the file system.
"""

import json
from pathlib import Path
from typing import List, Dict, Optional
from PIL import Image

from ..database.base import DatabaseAdapter
from ..database.models import AvatarCollection


class FileExporter:
    """
    Export avatars to file system.
    
    This class handles exporting avatar variants from the database
    to organized directory structures on the file system.
    
    Available methods:
    - export_avatar: Export a single avatar with all variants
    - export_all_avatars: Export all avatars from database
    - export_variant: Export a specific avatar variant
    - export_by_size: Export all avatars of a specific size
    - create_export_manifest: Create manifest file with export information
    """
    
    def __init__(self, db_adapter: DatabaseAdapter):
        """
        Initialize file exporter.
        
        Args:
            db_adapter: DatabaseAdapter instance for data access
        """
        self.db_adapter = db_adapter
    
    def export_avatar(
        self,
        avatar_id: int,
        output_dir: str,
        include_metadata: bool = True,
        base_filename: Optional[str] = None
    ) -> bool:
        """
        Export a single avatar to file system.
        
        Args:
            avatar_id: Avatar ID to export
            output_dir: Output directory path
            include_metadata: Whether to include metadata JSON
            base_filename: Base filename (uses avatar ID if None)
            
        Returns:
            True if exported successfully
        """
        # Get avatar from database
        collection = self.db_adapter.get_avatar(avatar_id)
        if not collection:
            raise ValueError(f"Avatar not found: {avatar_id}")
        
        # Create output directory
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Determine base filename
        if base_filename is None:
            base_filename = f"avatar_{avatar_id}"
        else:
            # Remove extension if present
            base_filename = Path(base_filename).stem
        
        # Export variants
        exported_files = []
        for variant in collection.variants:
            filename = f"{base_filename}_{variant.size_type}_{variant.width}x{variant.height}.{variant.format.lower()}"
            file_path = output_path / filename
            
            with open(file_path, 'wb') as f:
                f.write(variant.image_data)
            
            exported_files.append(str(file_path))
        
        # Export metadata if requested
        if include_metadata:
            metadata = self._create_metadata_dict(collection, exported_files)
            metadata_file = output_path / f"{base_filename}_metadata.json"
            
            with open(metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2)
        
        print(f"Exported avatar {avatar_id} to {output_dir} ({len(exported_files)} files)")
        return True
    
    def export_all_avatars(
        self,
        output_dir: str,
        include_metadata: bool = True,
        limit: int = 1000
    ) -> Dict[str, int]:
        """
        Export all avatars to file system.
        
        Args:
            output_dir: Output directory path
            include_metadata: Whether to include metadata
            limit: Maximum number of avatars to export
            
        Returns:
            Dictionary with export statistics
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        stats = {
            'total_avatars': 0,
            'exported': 0,
            'errors': 0,
            'error_ids': []
        }
        
        # Get all avatars
        avatars = self.db_adapter.list_avatars(limit=limit)
        stats['total_avatars'] = len(avatars)
        
        for avatar in avatars:
            try:
                success = self.export_avatar(
                    avatar.id,
                    str(output_path / f"avatar_{avatar.id}"),
                    include_metadata,
                    f"avatar_{avatar.id}"
                )
                if success:
                    stats['exported'] += 1
                    
            except Exception as e:
                stats['errors'] += 1
                stats['error_ids'].append(avatar.id)
                print(f"Error exporting avatar {avatar.id}: {e}")
        
        return stats
    
    def export_variant(
        self,
        avatar_id: int,
        size_type: str,
        output_file: str
    ) -> bool:
        """
        Export a specific avatar variant.
        
        Args:
            avatar_id: Avatar ID
            size_type: Size type (e.g., 'small', 'medium')
            output_file: Output file path
            
        Returns:
            True if exported successfully
        """
        variant = self.db_adapter.get_avatar_variant(avatar_id, size_type)
        if not variant:
            raise ValueError(f"Variant not found: avatar_id={avatar_id}, size_type={size_type}")
        
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'wb') as f:
            f.write(variant.image_data)
        
        print(f"Exported variant {size_type} of avatar {avatar_id} to {output_file}")
        return True
    
    def export_by_size(
        self,
        size_type: str,
        output_dir: str,
        limit: int = 1000
    ) -> Dict[str, int]:
        """
        Export all avatars of a specific size to organized directories.
        
        Args:
            size_type: Size type to export
            output_dir: Output directory path
            limit: Maximum number of avatars to export
            
        Returns:
            Dictionary with export statistics
        """
        output_path = Path(output_dir) / size_type
        output_path.mkdir(parents=True, exist_ok=True)
        
        stats = {
            'total_avatars': 0,
            'exported': 0,
            'errors': 0,
            'error_ids': []
        }
        
        # Get all avatars
        avatars = self.db_adapter.list_avatars(limit=limit)
        stats['total_avatars'] = len(avatars)
        
        for avatar in avatars:
            try:
                output_file = output_path / f"avatar_{avatar.id}_{size_type}.jpg"
                success = self.export_variant(avatar.id, size_type, str(output_file))
                if success:
                    stats['exported'] += 1
                    
            except Exception as e:
                stats['errors'] += 1
                stats['error_ids'].append(avatar.id)
                print(f"Error exporting avatar {avatar.id}: {e}")
        
        return stats
    
    def create_export_manifest(
        self,
        output_file: str,
        limit: int = 1000
    ) -> bool:
        """
        Create a manifest file with information about all avatars.
        
        Args:
            output_file: Output manifest file path
            limit: Maximum number of avatars to include
            
        Returns:
            True if manifest created successfully
        """
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Get database statistics
        stats = self.db_adapter.get_database_stats()
        
        # Get all avatars
        avatars = self.db_adapter.list_avatars(limit=limit)
        
        manifest = {
            'export_info': {
                'timestamp': self._get_current_timestamp(),
                'total_avatars': len(avatars),
                'database_stats': stats
            },
            'avatars': []
        }
        
        for avatar in avatars:
            collection = self.db_adapter.get_avatar(avatar.id)
            if collection:
                avatar_info = {
                    'id': avatar.id,
                    'original_filename': avatar.original_filename,
                    'source_hash': avatar.source_image_hash,
                    'created_at': avatar.created_at.isoformat() if hasattr(avatar.created_at, 'isoformat') else str(avatar.created_at),
                    'variants': [v.size_type for v in collection.variants],
                    'metadata': {m.key: m.value for m in collection.metadata}
                }
                manifest['avatars'].append(avatar_info)
        
        with open(output_path, 'w') as f:
            json.dump(manifest, f, indent=2)
        
        print(f"Created export manifest: {output_file}")
        return True
    
    def _create_metadata_dict(
        self,
        collection: AvatarCollection,
        exported_files: List[str]
    ) -> Dict[str, any]:
        """
        Create metadata dictionary for export.
        
        Args:
            collection: AvatarCollection instance
            exported_files: List of exported file paths
            
        Returns:
            Metadata dictionary
        """
        return {
            'avatar_id': collection.avatar.id,
            'original_filename': collection.avatar.original_filename,
            'source_hash': collection.avatar.source_image_hash,
            'created_at': collection.avatar.created_at.isoformat() if hasattr(collection.avatar.created_at, 'isoformat') else str(collection.avatar.created_at),
            'updated_at': collection.avatar.updated_at.isoformat() if hasattr(collection.avatar.updated_at, 'isoformat') else str(collection.avatar.updated_at),
            'exported_at': self._get_current_timestamp(),
            'variants': [
                {
                    'size_type': v.size_type,
                    'width': v.width,
                    'height': v.height,
                    'format': v.format,
                    'file_size': v.file_size
                }
                for v in collection.variants
            ],
            'metadata': {m.key: m.value for m in collection.metadata},
            'exported_files': exported_files
        }
    
    def _get_current_timestamp(self) -> str:
        """
        Get current timestamp in ISO format.
        
        Returns:
            ISO format timestamp string
        """
        from datetime import datetime
        return datetime.now().isoformat()