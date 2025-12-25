"""
Advanced duplicate detection functionality.

This module provides enhanced duplicate detection capabilities
beyond basic file hashing, including perceptual hashing
and image similarity detection.
"""

from typing import Dict, List, Set, Tuple
from pathlib import Path
from PIL import Image
import imagehash

from .hash_utils import HashUtils


class DuplicateDetector:
    """
    Advanced duplicate detection for images.
    
    This class provides multiple methods for detecting duplicate
    or similar images, including perceptual hashing.
    """
    
    def __init__(self, hash_size: int = 8, highfreq_factor: int = 4):
        """
        Initialize duplicate detector.
        
        Args:
            hash_size: Size of perceptual hash (default 8x8)
            highfreq_factor: High frequency factor for perceptual hash
        """
        self.hash_size = hash_size
        self.highfreq_factor = highfreq_factor
    
    def detect_duplicates_by_hash(
        self,
        directory: str,
        algorithm: str = 'sha256',
        file_patterns: List[str] = None
    ) -> Dict[str, List[str]]:
        """
        Detect duplicate files using cryptographic hashing.
        
        Args:
            directory: Directory to scan
            algorithm: Hash algorithm ('md5', 'sha1', 'sha256')
            file_patterns: File extensions to include
            
        Returns:
            Dictionary mapping hashes to lists of duplicate file paths
        """
        return HashUtils.scan_directory_for_duplicates(
            directory, algorithm, file_patterns
        )
    
    def detect_duplicates_by_perceptual_hash(
        self,
        directory: str,
        similarity_threshold: float = 0.9,
        file_patterns: List[str] = None
    ) -> Dict[str, List[str]]:
        """
        Detect similar images using perceptual hashing.
        
        Args:
            directory: Directory to scan
            similarity_threshold: Similarity threshold (0.0 to 1.0)
            file_patterns: File extensions to include
            
        Returns:
            Dictionary mapping perceptual hashes to lists of similar file paths
        """
        if file_patterns is None:
            file_patterns = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']
        
        dir_path = Path(directory)
        if not dir_path.exists() or not dir_path.is_dir():
            raise ValueError(f"Invalid directory: {directory}")
        
        # Collect perceptual hashes
        perceptual_hashes = {}
        
        for file_path in dir_path.rglob('*'):
            if file_path.is_file() and file_path.suffix.lower() in file_patterns:
                try:
                    phash = self._calculate_perceptual_hash(str(file_path))
                    if phash:
                        perceptual_hashes[str(file_path)] = phash
                except Exception as e:
                    print(f"Error processing {file_path}: {e}")
                    continue
        
        # Group similar images
        similar_groups = self._group_similar_images(perceptual_hashes, similarity_threshold)
        
        return similar_groups
    
    def _calculate_perceptual_hash(self, image_path: str) -> str:
        """
        Calculate perceptual hash for an image.
        
        Args:
            image_path: Path to image file
            
        Returns:
            Perceptual hash string or None if failed
        """
        try:
            with Image.open(image_path) as img:
                # Convert to RGB if necessary
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                
                # Calculate perceptual hash
                phash = imagehash.phash(
                    img, 
                    hash_size=self.hash_size,
                    highfreq_factor=self.highfreq_factor
                )
                return str(phash)
                
        except Exception as e:
            print(f"Error calculating perceptual hash for {image_path}: {e}")
            return None
    
    def _group_similar_images(
        self,
        perceptual_hashes: Dict[str, str],
        similarity_threshold: float
    ) -> Dict[str, List[str]]:
        """
        Group images by perceptual similarity.
        
        Args:
            perceptual_hashes: Dictionary of file paths to perceptual hashes
            similarity_threshold: Similarity threshold (0.0 to 1.0)
            
        Returns:
            Dictionary mapping group identifiers to lists of similar file paths
        """
        if not perceptual_hashes:
            return {}
        
        # Convert threshold to Hamming distance
        max_distance = int((1 - similarity_threshold) * 64)  # 64-bit hash
        
        groups = {}
        processed = set()
        
        files = list(perceptual_hashes.keys())
        
        for i, file1 in enumerate(files):
            if file1 in processed:
                continue
            
            group = [file1]
            hash1 = perceptual_hashes[file1]
            
            for j, file2 in enumerate(files[i+1:], i+1):
                if file2 in processed:
                    continue
                
                hash2 = perceptual_hashes[file2]
                
                # Calculate Hamming distance
                distance = self._hamming_distance(hash1, hash2)
                
                if distance <= max_distance:
                    group.append(file2)
                    processed.add(file2)
            
            if len(group) > 1:
                group_key = f"group_{len(groups) + 1}"
                groups[group_key] = group
                processed.add(file1)
        
        return groups
    
    def _hamming_distance(self, hash1: str, hash2: str) -> int:
        """
        Calculate Hamming distance between two perceptual hashes.
        
        Args:
            hash1: First perceptual hash
            hash2: Second perceptual hash
            
        Returns:
            Hamming distance (number of differing bits)
        """
        if len(hash1) != len(hash2):
            raise ValueError("Hashes must be of equal length")
        
        return sum(c1 != c2 for c1, c2 in zip(hash1, hash2))
    
    def find_potential_duplicates(
        self,
        new_image_path: str,
        existing_images_dir: str,
        similarity_threshold: float = 0.95
    ) -> List[Tuple[str, float]]:
        """
        Find potential duplicates of a new image in existing directory.
        
        Args:
            new_image_path: Path to new image
            existing_images_dir: Directory with existing images
            similarity_threshold: Similarity threshold
            
        Returns:
            List of tuples (file_path, similarity_score) for potential duplicates
        """
        # Calculate perceptual hash for new image
        new_phash = self._calculate_perceptual_hash(new_image_path)
        if not new_phash:
            return []
        
        # Scan existing directory for similar images
        existing_hashes = {}
        dir_path = Path(existing_images_dir)
        
        for file_path in dir_path.rglob('*'):
            if file_path.is_file() and file_path.suffix.lower() in ['.jpg', '.jpeg', '.png']:
                try:
                    phash = self._calculate_perceptual_hash(str(file_path))
                    if phash:
                        existing_hashes[str(file_path)] = phash
                except Exception:
                    continue
        
        # Find similar images
        similar_images = []
        max_distance = int((1 - similarity_threshold) * 64)
        
        for file_path, phash in existing_hashes.items():
            distance = self._hamming_distance(new_phash, phash)
            similarity = 1 - (distance / 64.0)  # Normalize to 0-1
            
            if similarity >= similarity_threshold:
                similar_images.append((file_path, similarity))
        
        # Sort by similarity (descending)
        similar_images.sort(key=lambda x: x[1], reverse=True)
        
        return similar_images
    
    def get_duplicate_statistics(self, duplicates: Dict[str, List[str]]) -> Dict[str, int]:
        """
        Get statistics about duplicate detection results.
        
        Args:
            duplicates: Dictionary from duplicate detection methods
            
        Returns:
            Dictionary with statistics
        """
        stats = {
            'total_groups': len(duplicates),
            'total_duplicate_files': 0,
            'largest_group_size': 0,
            'average_group_size': 0
        }
        
        if duplicates:
            total_files = sum(len(files) for files in duplicates.values())
            stats['total_duplicate_files'] = total_files
            stats['largest_group_size'] = max(len(files) for files in duplicates.values())
            stats['average_group_size'] = total_files / len(duplicates)
        
        return stats