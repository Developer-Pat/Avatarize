"""
Image manipulation utilities for avatar processing.

This module provides common image processing functions used
across the avatarize package, including format conversion,
optimization, and advanced image manipulation.
"""

import io
from typing import Tuple, Optional, Dict, Any
from PIL import Image


class ImageUtils:
    """Utility class for image manipulation operations."""
    
    # Supported formats and their properties
    SUPPORTED_FORMATS = {
        'JPEG': {
            'extensions': ['.jpg', '.jpeg'],
            'supports_alpha': False,
            'supports_animation': False,
            'default_quality': 85
        },
        'PNG': {
            'extensions': ['.png'],
            'supports_alpha': True,
            'supports_animation': False,
            'default_quality': None
        },
        'WEBP': {
            'extensions': ['.webp'],
            'supports_alpha': True,
            'supports_animation': True,
            'default_quality': 80
        }
    }
    
    # Optimization presets
    OPTIMIZATION_PRESETS = {
        'web': {
            'JPEG': {'quality': 75, 'optimize': True, 'progressive': True},
            'PNG': {'optimize': True, 'compress_level': 6},
            'WEBP': {'quality': 75, 'method': 4}
        },
        'mobile': {
            'JPEG': {'quality': 65, 'optimize': True, 'progressive': True},
            'PNG': {'optimize': True, 'compress_level': 9},
            'WEBP': {'quality': 60, 'method': 6}
        },
        'archive': {
            'JPEG': {'quality': 95, 'optimize': True, 'progressive': False},
            'PNG': {'optimize': True, 'compress_level': 3},
            'WEBP': {'quality': 90, 'method': 2, 'lossless': True}
        }
    }
    
    @staticmethod
    def validate_image_dimensions(
        image_path: str,
        min_width: int = 16,
        min_height: int = 16,
        max_width: int = 4096,
        max_height: int = 4096
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate image dimensions.
        
        Args:
            image_path: Path to image file
            min_width: Minimum allowed width
            min_height: Minimum allowed height
            max_width: Maximum allowed width
            max_height: Maximum allowed height
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            with Image.open(image_path) as img:
                width, height = img.size
                
                if width < min_width or height < min_height:
                    return False, f"Image too small: {width}x{height} (min: {min_width}x{min_height})"
                
                if width > max_width or height > max_height:
                    return False, f"Image too large: {width}x{height} (max: {max_width}x{max_height})"
                
                return True, None
                
        except Exception as e:
            return False, f"Failed to open image: {e}"
    
    @staticmethod
    def get_image_info(image_path: str) -> dict:
        """
        Get basic information about an image.
        
        Args:
            image_path: Path to image file
            
        Returns:
            Dictionary with image information
        """
        try:
            with Image.open(image_path) as img:
                return {
                    'width': img.size[0],
                    'height': img.size[1],
                    'format': img.format,
                    'mode': img.mode,
                    'size_bytes': img.size  # Note: This is dimensions, not file size
                }
        except Exception as e:
            raise ValueError(f"Failed to get image info: {e}")
    
    @staticmethod
    def convert_image_format(
        image_bytes: bytes,
        target_format: str,
        quality: int = 85
    ) -> bytes:
        """
        Convert image bytes to different format.
        
        Args:
            image_bytes: Source image bytes
            target_format: Target format ('JPEG', 'PNG', 'WEBP')
            quality: Quality for JPEG (1-100)
            
        Returns:
            Converted image bytes
        """
        try:
            img = Image.open(io.BytesIO(image_bytes))
            
            # Convert to RGB if necessary for JPEG
            if target_format.upper() == 'JPEG' and img.mode in ('RGBA', 'LA', 'P'):
                img = img.convert('RGB')
            
            output_bytes = io.BytesIO()
            save_kwargs = {'format': target_format.upper()}
            if target_format.upper() == 'JPEG':
                save_kwargs['quality'] = quality
            
            img.save(output_bytes, **save_kwargs)
            return output_bytes.getvalue()
            
        except Exception as e:
            raise ValueError(f"Failed to convert image format: {e}")
    
    @staticmethod
    def calculate_aspect_ratio(width: int, height: int) -> float:
        """
        Calculate aspect ratio.
        
        Args:
            width: Image width
            height: Image height
            
        Returns:
            Aspect ratio (width/height)
        """
        return width / height if height != 0 else float('inf')
    
    @staticmethod
    def is_square_image(width: int, height: int, tolerance: float = 0.05) -> bool:
        """
        Check if image is approximately square.

        Args:
            width: Image width
            height: Image height
            tolerance: Tolerance for aspect ratio difference

        Returns:
            True if image is approximately square
        """
        aspect_ratio = ImageUtils.calculate_aspect_ratio(width, height)
        return abs(aspect_ratio - 1.0) <= tolerance

    @staticmethod
    def get_format_info(format_name: str) -> Dict[str, Any]:
        """
        Get information about a specific image format.

        Args:
            format_name: Image format name (JPEG, PNG, WEBP)

        Returns:
            Dictionary with format information

        Raises:
            ValueError: If format is not supported
        """
        format_name = format_name.upper()
        if format_name not in ImageUtils.SUPPORTED_FORMATS:
            raise ValueError(f"Unsupported format: {format_name}")
        return ImageUtils.SUPPORTED_FORMATS[format_name].copy()

    @staticmethod
    def get_optimization_preset(preset_name: str, format_name: str) -> Dict[str, Any]:
        """
        Get optimization settings for a specific preset and format.

        Args:
            preset_name: Optimization preset name (web, mobile, archive)
            format_name: Image format name (JPEG, PNG, WEBP)

        Returns:
            Dictionary with optimization settings

        Raises:
            ValueError: If preset or format is not supported
        """
        preset_name = preset_name.lower()
        format_name = format_name.upper()
        
        if preset_name not in ImageUtils.OPTIMIZATION_PRESETS:
            raise ValueError(f"Unsupported preset: {preset_name}")
        
        if format_name not in ImageUtils.OPTIMIZATION_PRESETS[preset_name]:
            raise ValueError(f"Preset {preset_name} not available for format {format_name}")
        
        return ImageUtils.OPTIMIZATION_PRESETS[preset_name][format_name].copy()

    @staticmethod
    def optimize_image(
        image_bytes: bytes,
        target_format: str,
        preset: Optional[str] = None,
        **kwargs
    ) -> bytes:
        """
        Optimize image with advanced settings.

        Args:
            image_bytes: Source image bytes
            target_format: Target format ('JPEG', 'PNG', 'WEBP')
            preset: Optimization preset name (web, mobile, archive)
            **kwargs: Additional format-specific parameters

        Returns:
            Optimized image bytes
        """
        try:
            img = Image.open(io.BytesIO(image_bytes))
            
            # Get optimization settings
            save_kwargs = {'format': target_format.upper()}
            
            if preset:
                preset_settings = ImageUtils.get_optimization_preset(preset, target_format)
                save_kwargs.update(preset_settings)
            
            # Apply any additional kwargs
            save_kwargs.update(kwargs)
            
            # Handle format-specific conversions
            if target_format.upper() == 'JPEG' and img.mode in ('RGBA', 'LA', 'P'):
                # Convert to RGB for JPEG
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'RGBA':
                    background.paste(img, mask=img.split()[-1])
                else:
                    background.paste(img)
                img = background
            
            elif target_format.upper() in ('PNG', 'WEBP') and img.mode == 'P':
                # Convert palette images to RGBA for better quality
                img = img.convert('RGBA')
            
            output_bytes = io.BytesIO()
            img.save(output_bytes, **save_kwargs)
            return output_bytes.getvalue()
            
        except Exception as e:
            raise ValueError(f"Failed to optimize image: {e}")

    @staticmethod
    def strip_metadata(image_bytes: bytes) -> bytes:
        """
        Remove metadata from image bytes.

        Args:
            image_bytes: Source image bytes

        Returns:
            Image bytes without metadata
        """
        try:
            img = Image.open(io.BytesIO(image_bytes))
            
            # Create new image without metadata
            output_bytes = io.BytesIO()
            img.save(output_bytes, format=img.format)
            
            return output_bytes.getvalue()
            
        except Exception as e:
            raise ValueError(f"Failed to strip metadata: {e}")

    @staticmethod
    def get_file_size_reduction(
        original_bytes: bytes,
        optimized_bytes: bytes
    ) -> Dict[str, Any]:
        """
        Calculate file size reduction after optimization.

        Args:
            original_bytes: Original image bytes
            optimized_bytes: Optimized image bytes

        Returns:
            Dictionary with reduction statistics
        """
        original_size = len(original_bytes)
        optimized_size = len(optimized_bytes)
        reduction = original_size - optimized_size
        reduction_percent = (reduction / original_size) * 100 if original_size > 0 else 0
        
        return {
            'original_size': original_size,
            'optimized_size': optimized_size,
            'reduction_bytes': reduction,
            'reduction_percent': reduction_percent,
            'compression_ratio': original_size / optimized_size if optimized_size > 0 else 1.0
        }

    @staticmethod
    def supports_transparency(format_name: str) -> bool:
        """
        Check if format supports transparency.

        Args:
            format_name: Image format name

        Returns:
            True if format supports transparency
        """
        try:
            format_info = ImageUtils.get_format_info(format_name)
            return format_info['supports_alpha']
        except ValueError:
            return False

    @staticmethod
    def get_recommended_format(
        use_case: str,
        require_transparency: bool = False
    ) -> str:
        """
        Get recommended format for specific use case.

        Args:
            use_case: Use case description
            require_transparency: Whether transparency is required

        Returns:
            Recommended format name
        """
        use_case = use_case.lower()
        
        if require_transparency:
            if use_case in ('web', 'mobile'):
                return 'WEBP'
            else:
                return 'PNG'
        else:
            if use_case in ('web', 'mobile'):
                return 'WEBP'
            elif use_case == 'archive':
                return 'PNG'
            else:
                return 'JPEG'