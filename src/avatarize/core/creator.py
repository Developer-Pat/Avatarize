"""
Main avatar creation logic.

This module contains the AvatarCreator class which handles
generating multiple avatar variants from source images.
"""

import hashlib
import io
from pathlib import Path
from typing import Dict, Tuple, Optional, List

from PIL import Image

from ..utils.image_utils import ImageUtils
from ..utils.hash_utils import HashUtils


class AvatarCreator:
    """
    Main class for creating avatar variants from source images.
    
    This class handles the generation of multiple size variants
    from a source image, with options for format, quality, and
    duplicate detection.
    """
    
    # Standard avatar sizes as defined in research
    STANDARD_SIZES = {
        'tiny': (16, 16),      # Favicons, very small UI elements
        'small': (32, 32),     # Chat lists, user mentions
        'medium': (64, 64),    # Profile previews, comments
        'large': (128, 128),   # Profile pages, game lobbies
        'xlarge': (256, 256),  # High-res profile views
        'xxlarge': (512, 512), # Full-size profile images
        'hd': (1024, 1024)     # Maximum quality (rarely needed)
    }
    
    def __init__(
        self,
        sizes: Optional[Dict[str, Tuple[int, int]]] = None,
        output_format: str = 'JPEG',
        quality: int = 85,
        optimize: bool = True
    ):
        """
        Initialize the AvatarCreator.
        
        Args:
            sizes: Dictionary mapping size names to dimensions.
                   Uses STANDARD_SIZES if None.
            output_format: Output image format ('JPEG', 'PNG', 'WEBP')
            quality: JPEG quality (1-100), ignored for PNG
            optimize: Whether to optimize the output image
        """
        self.sizes = sizes or self.STANDARD_SIZES
        self.output_format = output_format.upper()
        self.quality = quality
        self.optimize = optimize
        
        # Validate output format
        if self.output_format not in ['JPEG', 'PNG', 'WEBP']:
            raise ValueError(f"Unsupported format: {self.output_format}")
        
        # Validate quality for JPEG
        if self.output_format == 'JPEG' and not (1 <= quality <= 100):
            raise ValueError("Quality must be between 1 and 100 for JPEG")
    
    def create_variants(
        self,
        source_image_path: str,
        output_dir: Optional[str] = None
    ) -> Dict[str, bytes]:
        """
        Create all avatar variants from source image.
        
        Args:
            source_image_path: Path to source image file
            output_dir: Optional directory to save variants as files
            
        Returns:
            Dictionary mapping size names to image bytes
        """
        source_path = Path(source_image_path)
        if not source_path.exists():
            raise FileNotFoundError(f"Source image not found: {source_image_path}")
        
        # Open and validate source image
        try:
            source_img = Image.open(source_image_path)
            source_img.verify()  # Verify file integrity
            source_img = Image.open(source_image_path)  # Reopen after verify
        except Exception as e:
            raise ValueError(f"Invalid image file: {e}")
        
        # Calculate source hash for deduplication
        source_hash = HashUtils.calculate_file_hash(source_image_path)
        
        # Create variants
        variants = {}
        for size_name, dimensions in self.sizes.items():
            variant_bytes = self._create_variant(source_img, dimensions)
            variants[size_name] = variant_bytes
            
            # Save to file if output directory specified
            if output_dir:
                self._save_variant_to_file(
                    variant_bytes, size_name, dimensions, output_dir
                )
        
        return variants, source_hash
    
    def _create_variant(
        self,
        source_img: Image.Image,
        size: Tuple[int, int]
    ) -> bytes:
        """
        Create a single avatar variant.
        
        Args:
            source_img: Source PIL Image object
            size: Target dimensions (width, height)
            
        Returns:
            Image bytes in the specified format
        """
        # Create a copy to avoid modifying original
        img = source_img.copy()
        
        # Convert to RGB if necessary (JPEG doesn't support transparency)
        if self.output_format == 'JPEG' and img.mode in ('RGBA', 'LA', 'P'):
            img = img.convert('RGB')
        
        # Create thumbnail maintaining aspect ratio
        img.thumbnail(size, Image.LANCZOS)
        
        # Create square canvas with centered image
        canvas = Image.new('RGB', size, (255, 255, 255))  # White background
        offset = ((size[0] - img.size[0]) // 2, (size[1] - img.size[1]) // 2)
        canvas.paste(img, offset)
        
        # Convert to bytes
        img_bytes = io.BytesIO()
        save_kwargs = {'format': self.output_format, 'optimize': self.optimize}
        if self.output_format == 'JPEG':
            save_kwargs['quality'] = self.quality
        
        canvas.save(img_bytes, **save_kwargs)
        return img_bytes.getvalue()
    
    def _save_variant_to_file(
        self,
        variant_bytes: bytes,
        size_name: str,
        dimensions: Tuple[int, int],
        output_dir: str
    ):
        """
        Save a variant to file system.
        
        Args:
            variant_bytes: Image bytes to save
            size_name: Name of the size variant
            dimensions: Dimensions of the variant
            output_dir: Directory to save the file
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        filename = f"avatar_{size_name}_{dimensions[0]}x{dimensions[1]}.{self.output_format.lower()}"
        file_path = output_path / filename
        
        with open(file_path, 'wb') as f:
            f.write(variant_bytes)
    
    def get_available_sizes(self) -> List[str]:
        """
        Get list of available size names.
        
        Returns:
            List of size names configured for this creator
        """
        return list(self.sizes.keys())
    
    def get_size_dimensions(self, size_name: str) -> Tuple[int, int]:
        """
        Get dimensions for a specific size.
        
        Args:
            size_name: Name of the size variant
            
        Returns:
            Tuple of (width, height) dimensions
            
        Raises:
            ValueError: If size_name is not found
        """
        if size_name not in self.sizes:
            raise ValueError(f"Unknown size: {size_name}")
        return self.sizes[size_name]