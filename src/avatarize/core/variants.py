"""
Avatar variant management.

This module handles the management and organization of
different avatar size variants.
"""

from typing import Dict, List, Tuple, Optional
from pathlib import Path
import json


class AvatarVariants:
    """
    Manages avatar variants and their metadata.
    
    This class provides functionality to organize, track,
    and manage multiple avatar variants created from a source image.
    """
    
    def __init__(self, source_image_path: str, source_hash: str):
        """
        Initialize AvatarVariants.
        
        Args:
            source_image_path: Path to source image
            source_hash: SHA-256 hash of source image
        """
        self.source_image_path = Path(source_image_path)
        self.source_hash = source_hash
        self.variants: Dict[str, dict] = {}  # size_name -> variant_info
        self.metadata: Dict[str, str] = {}
    
    def add_variant(
        self,
        size_name: str,
        image_bytes: bytes,
        dimensions: Tuple[int, int],
        format: str = 'JPEG'
    ):
        """
        Add a variant to the collection.
        
        Args:
            size_name: Name of the size variant
            image_bytes: Image data as bytes
            dimensions: Dimensions (width, height)
            format: Image format
        """
        self.variants[size_name] = {
            'bytes': image_bytes,
            'dimensions': dimensions,
            'format': format.upper(),
            'file_size': len(image_bytes),
            'created_at': self._get_current_timestamp()
        }
    
    def get_variant(self, size_name: str) -> Optional[bytes]:
        """
        Get variant image bytes.
        
        Args:
            size_name: Name of the size variant
            
        Returns:
            Image bytes or None if not found
        """
        variant = self.variants.get(size_name)
        return variant['bytes'] if variant else None
    
    def get_variant_info(self, size_name: str) -> Optional[dict]:
        """
        Get variant information.
        
        Args:
            size_name: Name of the size variant
            
        Returns:
            Variant information dictionary or None
        """
        return self.variants.get(size_name)
    
    def list_variants(self) -> List[str]:
        """
        Get list of available variant names.
        
        Returns:
            List of size names
        """
        return list(self.variants.keys())
    
    def get_total_size(self) -> int:
        """
        Get total size of all variants in bytes.
        
        Returns:
            Total size in bytes
        """
        return sum(variant['file_size'] for variant in self.variants.values())
    
    def save_to_directory(self, output_dir: str, base_name: Optional[str] = None):
        """
        Save all variants to a directory.
        
        Args:
            output_dir: Directory to save variants
            base_name: Base name for files (uses source filename if None)
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        if base_name is None:
            base_name = self.source_image_path.stem
        
        for size_name, variant in self.variants.items():
            filename = f"{base_name}_{size_name}_{variant['dimensions'][0]}x{variant['dimensions'][1]}.{variant['format'].lower()}"
            file_path = output_path / filename
            
            with open(file_path, 'wb') as f:
                f.write(variant['bytes'])
    
    def save_metadata(self, output_dir: str, base_name: Optional[str] = None):
        """
        Save metadata to JSON file.
        
        Args:
            output_dir: Directory to save metadata
            base_name: Base name for metadata file
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        if base_name is None:
            base_name = self.source_image_path.stem
        
        metadata = {
            'source_image': str(self.source_image_path),
            'source_hash': self.source_hash,
            'total_variants': len(self.variants),
            'total_size_bytes': self.get_total_size(),
            'variants': {
                size_name: {
                    'dimensions': variant['dimensions'],
                    'format': variant['format'],
                    'file_size': variant['file_size'],
                    'created_at': variant['created_at']
                }
                for size_name, variant in self.variants.items()
            },
            'custom_metadata': self.metadata
        }
        
        metadata_file = output_path / f"{base_name}_metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
    
    def set_metadata(self, key: str, value: str):
        """
        Set custom metadata.
        
        Args:
            key: Metadata key
            value: Metadata value
        """
        self.metadata[key] = value
    
    def get_metadata(self, key: str) -> Optional[str]:
        """
        Get custom metadata.
        
        Args:
            key: Metadata key
            
        Returns:
            Metadata value or None
        """
        return self.metadata.get(key)
    
    def _get_current_timestamp(self) -> str:
        """
        Get current timestamp in ISO format.
        
        Returns:
            ISO format timestamp string
        """
        from datetime import datetime
        return datetime.now().isoformat()
    
    def __len__(self) -> int:
        """Get number of variants."""
        return len(self.variants)
    
    def __contains__(self, size_name: str) -> bool:
        """Check if variant exists."""
        return size_name in self.variants