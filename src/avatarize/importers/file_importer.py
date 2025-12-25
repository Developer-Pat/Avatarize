"""
File-based import functionality.

This module provides classes for importing avatars from
the file system into the avatarize system.
"""

import os
from pathlib import Path
from typing import List, Dict, Optional
from PIL import Image

from ..core.creator import AvatarCreator
from ..database.models import Avatar, AvatarVariant
from ..database.base import DatabaseAdapter
from ..utils.hash_utils import HashUtils


class FileImporter:
    """
    Import avatars from file system.
    
    This class handles importing images from directories
    and converting them to avatar variants.
    
    Available methods:
    - import_directory: Import all images from a directory
    - import_file: Import a single image file
    - import_files: Import multiple image files
    - validate_file: Validate if a file can be imported
    """
    
    def __init__(self, avatar_creator: AvatarCreator, db_adapter: DatabaseAdapter):
        """
        Initialize file importer.
        
        Args:
            avatar_creator: AvatarCreator instance for processing
            db_adapter: DatabaseAdapter instance for storage
        """
        self.avatar_creator = avatar_creator
        self.db_adapter = db_adapter
    
    def import_directory(
        self,
        source_dir: str,
        file_patterns: Optional[List[str]] = None,
        skip_duplicates: bool = True
    ) -> Dict[str, int]:
        """
        Import all images from a directory.
        
        Args:
            source_dir: Source directory path
            file_patterns: List of file extensions to import
            skip_duplicates: Whether to skip duplicate images
            
        Returns:
            Dictionary with import statistics
        """
        source_path = Path(source_dir)
        if not source_path.exists() or not source_path.is_dir():
            raise ValueError(f"Invalid directory: {source_dir}")
        
        # Default file patterns
        if file_patterns is None:
            file_patterns = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']
        
        stats = {
            'total_files': 0,
            'imported': 0,
            'duplicates_skipped': 0,
            'errors': 0,
            'error_files': []
        }
        
        # Scan directory for image files
        for file_path in source_path.rglob('*'):
            if file_path.is_file() and file_path.suffix.lower() in file_patterns:
                stats['total_files'] += 1
                
                try:
                    success = self.import_file(str(file_path), skip_duplicates)
                    if success:
                        stats['imported'] += 1
                    else:
                        stats['duplicates_skipped'] += 1
                        
                except Exception as e:
                    stats['errors'] += 1
                    stats['error_files'].append(str(file_path))
                    print(f"Error importing {file_path}: {e}")
        
        return stats
    
    def import_file(
        self,
        source_file: str,
        skip_duplicates: bool = True
    ) -> bool:
        """
        Import a single image file.
        
        Args:
            source_file: Path to source image file
            skip_duplicates: Whether to skip if duplicate exists
            
        Returns:
            True if imported, False if skipped as duplicate
            
        Raises:
            ValueError: If file cannot be processed
        """
        source_path = Path(source_file)
        if not source_path.exists():
            raise ValueError(f"File not found: {source_file}")
        
        # Check for duplicates
        if skip_duplicates:
            source_hash = HashUtils.calculate_file_hash(source_file)
            existing_avatar = self.db_adapter.find_avatar_by_hash(source_hash)
            if existing_avatar:
                print(f"Skipping duplicate: {source_file} (hash: {source_hash[:16]}...)")
                return False
        
        # Create avatar variants
        variants_dict, source_hash = self.avatar_creator.create_variants(source_file)
        
        # Create database models
        avatar = Avatar(
            original_filename=source_path.name,
            source_image_hash=source_hash
        )
        
        variants = []
        for size_name, image_bytes in variants_dict.items():
            width, height = self.avatar_creator.get_size_dimensions(size_name)
            variant = AvatarVariant(
                size_type=size_name,
                width=width,
                height=height,
                image_data=image_bytes,
                format=self.avatar_creator.output_format
            )
            variants.append(variant)
        
        # Save to database
        avatar_id = self.db_adapter.save_avatar(avatar, variants)
        print(f"Imported: {source_file} -> Avatar ID: {avatar_id}")
        
        return True
    
    def import_files(
        self,
        file_paths: List[str],
        skip_duplicates: bool = True
    ) -> Dict[str, int]:
        """
        Import multiple image files.
        
        Args:
            file_paths: List of file paths to import
            skip_duplicates: Whether to skip duplicates
            
        Returns:
            Dictionary with import statistics
        """
        stats = {
            'total_files': len(file_paths),
            'imported': 0,
            'duplicates_skipped': 0,
            'errors': 0,
            'error_files': []
        }
        
        for file_path in file_paths:
            try:
                success = self.import_file(file_path, skip_duplicates)
                if success:
                    stats['imported'] += 1
                else:
                    stats['duplicates_skipped'] += 1
                    
            except Exception as e:
                stats['errors'] += 1
                stats['error_files'].append(file_path)
                print(f"Error importing {file_path}: {e}")
        
        return stats
    
    def validate_file(self, file_path: str) -> Dict[str, any]:
        """
        Validate if a file can be imported.
        
        Args:
            file_path: Path to file to validate
            
        Returns:
            Dictionary with validation results
        """
        result = {
            'valid': False,
            'errors': [],
            'file_size': 0,
            'image_info': None
        }
        
        try:
            # Check file exists
            if not Path(file_path).exists():
                result['errors'].append("File does not exist")
                return result
            
            # Check file size
            file_size = Path(file_path).stat().st_size
            result['file_size'] = file_size
            
            if file_size == 0:
                result['errors'].append("File is empty")
                return result
            
            if file_size > 50 * 1024 * 1024:  # 50MB limit
                result['errors'].append("File too large (max 50MB)")
                return result
            
            # Check if it's a valid image
            try:
                with Image.open(file_path) as img:
                    img.verify()
                    img = Image.open(file_path)  # Reopen after verify
                    
                    result['image_info'] = {
                        'width': img.size[0],
                        'height': img.size[1],
                        'format': img.format,
                        'mode': img.mode
                    }
                    
                    # Check dimensions
                    if img.size[0] < 16 or img.size[1] < 16:
                        result['errors'].append("Image too small (min 16x16)")
                    
                    if img.size[0] > 4096 or img.size[1] > 4096:
                        result['errors'].append("Image too large (max 4096x4096)")
                    
            except Exception as e:
                result['errors'].append(f"Invalid image: {e}")
            
            # If no errors, mark as valid
            result['valid'] = len(result['errors']) == 0
            
        except Exception as e:
            result['errors'].append(f"Validation error: {e}")
        
        return result