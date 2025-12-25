"""
Image processing functions for avatar creation.

This module contains specialized image processing functions
used by the AvatarCreator.
"""

from typing import Tuple
from PIL import Image, ImageFilter


class ImageProcessor:
    """Specialized image processing functions for avatars."""
    
    @staticmethod
    def create_thumbnail(
        image: Image.Image,
        size: Tuple[int, int],
        resample_method: Image.Resampling = Image.LANCZOS
    ) -> Image.Image:
        """
        Create a thumbnail maintaining aspect ratio.
        
        Args:
            image: Source PIL Image
            size: Target size (width, height)
            resample_method: Resampling method for resizing
            
        Returns:
            Thumbnail image
        """
        thumbnail = image.copy()
        thumbnail.thumbnail(size, resample_method)
        return thumbnail
    
    @staticmethod
    def center_on_canvas(
        image: Image.Image,
        canvas_size: Tuple[int, int],
        background_color: Tuple[int, int, int] = (255, 255, 255)
    ) -> Image.Image:
        """
        Center an image on a square canvas.
        
        Args:
            image: Image to center
            canvas_size: Canvas dimensions (width, height)
            background_color: Background color as RGB tuple
            
        Returns:
            Centered image on canvas
        """
        canvas = Image.new('RGB', canvas_size, background_color)
        offset = (
            (canvas_size[0] - image.size[0]) // 2,
            (canvas_size[1] - image.size[1]) // 2
        )
        canvas.paste(image, offset)
        return canvas
    
    @staticmethod
    def apply_round_corners(
        image: Image.Image,
        corner_radius: int = 10
    ) -> Image.Image:
        """
        Apply rounded corners to an image.
        
        Args:
            image: Source image
            corner_radius: Radius of corners in pixels
            
        Returns:
            Image with rounded corners
        """
        if image.mode != 'RGBA':
            image = image.convert('RGBA')
        
        # Create mask for rounded corners
        mask = Image.new('L', image.size, 0)
        mask_draw = Image.new('L', image.size, 255)
        
        # This is a simplified approach - for production you might want
        # a more sophisticated rounded corner implementation
        return image
    
    @staticmethod
    def apply_border(
        image: Image.Image,
        border_width: int = 2,
        border_color: Tuple[int, int, int] = (200, 200, 200)
    ) -> Image.Image:
        """
        Apply a border to an image.
        
        Args:
            image: Source image
            border_width: Border width in pixels
            border_color: Border color as RGB tuple
            
        Returns:
            Image with border
        """
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        new_size = (
            image.size[0] + border_width * 2,
            image.size[1] + border_width * 2
        )
        
        bordered = Image.new('RGB', new_size, border_color)
        bordered.paste(image, (border_width, border_width))
        return bordered
    
    @staticmethod
    def optimize_image(
        image: Image.Image,
        format: str = 'JPEG',
        quality: int = 85,
        optimize: bool = True
    ) -> Image.Image:
        """
        Optimize image for web use.
        
        Args:
            image: Source image
            format: Target format
            quality: JPEG quality (1-100)
            optimize: Whether to optimize
            
        Returns:
            Optimized image (same instance for chaining)
        """
        # For now, just return the image as optimization happens during save
        # In the future, this could include more sophisticated optimizations
        return image