"""
Database models for avatar storage.

This module defines the data models used for storing
avatars and their variants in databases.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Optional, List, Any
from pathlib import Path


@dataclass
class Avatar:
    """
    Represents a source avatar image and its metadata.
    """
    id: Optional[int] = None
    original_filename: str = ""
    source_image_hash: str = ""
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    metadata: Dict[str, str] = None
    
    def __post_init__(self):
        """Initialize default values."""
        if self.metadata is None:
            self.metadata = {}
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.updated_at is None:
            self.updated_at = self.created_at
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'id': self.id,
            'original_filename': self.original_filename,
            'source_image_hash': self.source_image_hash,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Avatar':
        """Create from dictionary."""
        # Handle datetime conversion
        created_at = None
        updated_at = None
        
        if data.get('created_at'):
            created_at = datetime.fromisoformat(data['created_at'])
        if data.get('updated_at'):
            updated_at = datetime.fromisoformat(data['updated_at'])
        
        return cls(
            id=data.get('id'),
            original_filename=data.get('original_filename', ''),
            source_image_hash=data.get('source_image_hash', ''),
            created_at=created_at,
            updated_at=updated_at,
            metadata=data.get('metadata', {})
        )


@dataclass
class AvatarVariant:
    """
    Represents a specific size variant of an avatar.
    """
    id: Optional[int] = None
    avatar_id: Optional[int] = None
    size_type: str = ""
    width: int = 0
    height: int = 0
    image_data: bytes = b""
    file_size: int = 0
    format: str = "JPEG"
    
    def __post_init__(self):
        """Initialize default values."""
        if self.file_size == 0 and self.image_data:
            self.file_size = len(self.image_data)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'id': self.id,
            'avatar_id': self.avatar_id,
            'size_type': self.size_type,
            'width': self.width,
            'height': self.height,
            'file_size': self.file_size,
            'format': self.format
            # Note: image_data is excluded from dict to avoid large serialization
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AvatarVariant':
        """Create from dictionary."""
        return cls(
            id=data.get('id'),
            avatar_id=data.get('avatar_id'),
            size_type=data.get('size_type', ''),
            width=data.get('width', 0),
            height=data.get('height', 0),
            file_size=data.get('file_size', 0),
            format=data.get('format', 'JPEG')
        )


@dataclass
class AvatarMetadata:
    """
    Represents additional metadata for an avatar.
    """
    avatar_id: int
    key: str
    value: str
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'avatar_id': self.avatar_id,
            'key': self.key,
            'value': self.value
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AvatarMetadata':
        """Create from dictionary."""
        return cls(
            avatar_id=data['avatar_id'],
            key=data['key'],
            value=data['value']
        )


class AvatarCollection:
    """
    Collection of an avatar and all its variants.
    """
    
    def __init__(self, avatar: Avatar):
        """
        Initialize with base avatar.
        
        Args:
            avatar: Base avatar instance
        """
        self.avatar = avatar
        self.variants: List[AvatarVariant] = []
        self.metadata: List[AvatarMetadata] = []
    
    def add_variant(self, variant: AvatarVariant):
        """Add a variant to the collection."""
        variant.avatar_id = self.avatar.id
        self.variants.append(variant)
    
    def add_metadata(self, metadata: AvatarMetadata):
        """Add metadata to the collection."""
        metadata.avatar_id = self.avatar.id
        self.metadata.append(metadata)
    
    def get_variant(self, size_type: str) -> Optional[AvatarVariant]:
        """Get variant by size type."""
        for variant in self.variants:
            if variant.size_type == size_type:
                return variant
        return None
    
    def get_metadata_value(self, key: str) -> Optional[str]:
        """Get metadata value by key."""
        for meta in self.metadata:
            if meta.key == key:
                return meta.value
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert collection to dictionary."""
        avatar_dict = self.avatar.to_dict()
        avatar_dict['variants'] = [v.to_dict() for v in self.variants]
        avatar_dict['metadata'] = {m.key: m.value for m in self.metadata}
        return avatar_dict
    
    def __len__(self) -> int:
        """Get number of variants."""
        return len(self.variants)
    
    def __contains__(self, size_type: str) -> bool:
        """Check if variant exists."""
        return any(v.size_type == size_type for v in self.variants)