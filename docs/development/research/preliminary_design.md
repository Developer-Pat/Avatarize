


# Avatar Creation and Management Package

Building a utility package for avatar management with database portability. 

## Common Avatar Image Sizes

Here are the most common avatar dimensions used across platforms:

```python
# Standard avatar sizes
AVATAR_SIZES = {
    'tiny': (16, 16),      # Favicons, very small UI elements
    'small': (32, 32),     # Chat lists, user mentions
    'medium': (64, 64),    # Profile previews, comments
    'large': (128, 128),   # Profile pages, game lobbies
    'xlarge': (256, 256),  # High-res profile views
    'xxlarge': (512, 512), # Full-size profile images
    'hd': (1024, 1024)     # Maximum quality (rarely needed)
}

# Game-specific sizes
GAME_AVATAR_SIZES = {
    'icon': (32, 32),      # Game icons, leaderboards
    'character': (64, 64), # In-game character portraits
    'profile': (128, 128), # Player profiles
    'banner': (256, 256),  # Player banners
}
```

## Database Schema Design

For a portable avatar package, consider this flexible schema:

```sql
CREATE TABLE avatars (
    id SERIAL PRIMARY KEY,
    original_filename VARCHAR(255),
    source_image_hash VARCHAR(64),  -- SHA-256 of original image
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE avatar_variants (
    id SERIAL PRIMARY KEY,
    avatar_id INTEGER REFERENCES avatars(id) ON DELETE CASCADE,
    size_type VARCHAR(20),  -- 'tiny', 'small', 'medium', etc.
    width INTEGER,
    height INTEGER,
    image_data BYTEA,
    file_size INTEGER,
    format VARCHAR(10),  -- 'JPEG', 'PNG', 'WEBP'
    UNIQUE(avatar_id, size_type)
);

-- Optional metadata
CREATE TABLE avatar_metadata (
    avatar_id INTEGER REFERENCES avatars(id) ON DELETE CASCADE,
    key VARCHAR(50),
    value TEXT,
    PRIMARY KEY(avatar_id, key)
);
```

## Core Package Structure

Here's a suggested structure for your package:

```python
# avatar_manager/__init__.py
from .core import AvatarManager
from .database import AvatarDatabase
from .exporters import DatabaseExporter, FileSystemExporter
from .importers import DatabaseImporter, FileSystemImporter

__version__ = "1.0.0"

# avatar_manager/core.py
from PIL import Image
import hashlib
import io
from typing import Dict, Tuple, Optional

class AvatarManager:
    def __init__(self, sizes: Dict[str, Tuple[int, int]] = None):
        self.sizes = sizes or AVATAR_SIZES
    
    def create_variants(self, source_image_path: str) -> Dict[str, bytes]:
        """Create all avatar variants from source image"""
        variants = {}
        source_img = Image.open(source_image_path)
        
        # Calculate source hash for deduplication
        with open(source_image_path, 'rb') as f:
            source_hash = hashlib.sha256(f.read()).hexdigest()
        
        for size_name, dimensions in self.sizes.items():
            variant = self._create_variant(source_img, dimensions)
            variants[size_name] = variant
        
        return variants, source_hash
    
    def _create_variant(self, source_img: Image, size: Tuple[int, int]) -> bytes:
        """Create a single avatar variant"""
        # Create a copy to avoid modifying original
        img = source_img.copy()
        
        # Convert to RGB if necessary
        if img.mode in ('RGBA', 'LA', 'P'):
            img = img.convert('RGB')
        
        # Create thumbnail maintaining aspect ratio
        img.thumbnail(size, Image.LANCZOS)
        
        # Create square canvas with centered image
        canvas = Image.new('RGB', size, (255, 255, 255))
        offset = ((size[0] - img.size[0]) // 2, (size[1] - img.size[1]) // 2)
        canvas.paste(img, offset)
        
        # Convert to bytes
        img_bytes = io.BytesIO()
        canvas.save(img_bytes, format='JPEG', quality=85, optimize=True)
        return img_bytes.getvalue()

# avatar_manager/database.py
import psycopg2
from psycopg2 import sql
from typing import Dict, Any, List

class AvatarDatabase:
    def __init__(self, connection_params: Dict[str, Any]):
        self.connection_params = connection_params
    
    def save_avatar(self, filename: str, variants: Dict[str, bytes], 
                   source_hash: str, metadata: Dict[str, str] = None):
        """Save avatar and all variants to database"""
        conn = psycopg2.connect(**self.connection_params)
        cursor = conn.cursor()
        
        try:
            # Insert main avatar record
            cursor.execute(
                "INSERT INTO avatars (original_filename, source_image_hash) "
                "VALUES (%s, %s) RETURNING id",
                (filename, source_hash)
            )
            avatar_id = cursor.fetchone()[0]
            
            # Insert variants
            for size_name, image_data in variants.items():
                width, height = self.sizes[size_name]
                cursor.execute(
                    "INSERT INTO avatar_variants "
                    "(avatar_id, size_type, width, height, image_data, file_size, format) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    (avatar_id, size_name, width, height, 
                     psycopg2.Binary(image_data), len(image_data), 'JPEG')
                )
            
            # Insert metadata if provided
            if metadata:
                for key, value in metadata.items():
                    cursor.execute(
                        "INSERT INTO avatar_metadata (avatar_id, key, value) "
                        "VALUES (%s, %s, %s)",
                        (avatar_id, key, value)
                    )
            
            conn.commit()
            return avatar_id
        
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()
    
    def get_avatar(self, avatar_id: int, size_type: str = 'medium') -> bytes:
        """Retrieve a specific avatar variant"""
        conn = psycopg2.connect(**self.connection_params)
        cursor = conn.cursor()
        
        try:
            cursor.execute(
                "SELECT image_data FROM avatar_variants "
                "WHERE avatar_id = %s AND size_type = %s",
                (avatar_id, size_type)
            )
            result = cursor.fetchone()
            return result[0].tobytes() if result else None
        finally:
            cursor.close()
            conn.close()

# avatar_manager/exporters.py
class DatabaseExporter:
    def __init__(self, source_db: AvatarDatabase):
        self.source_db = source_db
    
    def export_to_database(self, target_db_params: Dict[str, Any], 
                          avatar_ids: List[int] = None):
        """Export avatars to another database"""
        target_db = AvatarDatabase(target_db_params)
        
        # Get avatars to export (all if None specified)
        if avatar_ids is None:
            avatar_ids = self._get_all_avatar_ids()
        
        for avatar_id in avatar_ids:
            avatar_data = self._get_avatar_data(avatar_id)
            target_db.save_avatar(**avatar_data)
    
    def _get_all_avatar_ids(self) -> List[int]:
        """Get all avatar IDs from source database"""
        # Implementation depends on your specific needs
        pass
    
    def _get_avatar_data(self, avatar_id: int) -> Dict[str, Any]:
        """Get complete avatar data for export"""
        # Implementation to fetch all variants and metadata
        pass

# avatar_manager/importers.py
class DatabaseImporter:
    def __init__(self, target_db: AvatarDatabase):
        self.target_db = target_db
    
    def import_from_database(self, source_db_params: Dict[str, Any], 
                           avatar_ids: List[int] = None):
        """Import avatars from another database"""
        source_db = AvatarDatabase(source_db_params)
        exporter = DatabaseExporter(source_db)
        exporter.export_to_database(self.target_db.connection_params, avatar_ids)
```

## Usage Examples

```python
# Basic usage
from avatar_manager import AvatarManager, AvatarDatabase

# Initialize components
avatar_manager = AvatarManager()
db = AvatarDatabase({
    'host': 'localhost',
    'database': 'avatar_db',
    'user': 'postgres',
    'password': 'password'
})

# Create and save avatars
variants, source_hash = avatar_manager.create_variants('user_photo.jpg')
avatar_id = db.save_avatar('user_photo.jpg', variants, source_hash)

# Retrieve an avatar
medium_avatar = db.get_avatar(avatar_id, 'medium')

# Export to another database
from avatar_manager.exporters import DatabaseExporter
exporter = DatabaseExporter(db)
exporter.export_to_database({
    'host': 'production-server',
    'database': 'app_db',
    'user': 'app_user',
    'password': 'secure_password'
})
```

## Additional Features to Consider

1. **Batch processing**: Handle multiple images at once
2. **Format conversion**: Support PNG, WebP, etc.
3. **Image optimization**: Further compress for storage
4. **Duplicate detection**: Skip processing identical images
5. **Progress tracking**: For large batch operations
6. **Error handling**: Robust error recovery
7. **Async support**: For non-blocking operations

Would you like me to elaborate on any specific part of this design?