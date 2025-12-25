"""
Hashing utilities for duplicate detection.

This module provides functions for calculating file hashes
and detecting duplicate images.
"""

import hashlib
from pathlib import Path
from typing import Optional, Set


class HashUtils:
    """
    Utility class for hash calculation and duplicate detection.
    
    Available methods:
    - calculate_file_hash: Calculate hash of a file
    - calculate_bytes_hash: Calculate hash of bytes data
    - is_duplicate_file: Check if file is duplicate based on known hashes
    - scan_directory_for_duplicates: Scan directory for duplicate files
    - get_file_size: Get file size in bytes
    - format_hash: Format hash string for readability
    """
    
    @staticmethod
    def calculate_file_hash(file_path: str, algorithm: str = 'sha256') -> str:
        """
        Calculate hash of a file.
        
        Args:
            file_path: Path to file
            algorithm: Hash algorithm ('md5', 'sha1', 'sha256')
            
        Returns:
            Hexadecimal hash string
        """
        valid_algorithms = ['md5', 'sha1', 'sha256']
        if algorithm not in valid_algorithms:
            raise ValueError(f"Invalid algorithm: {algorithm}. Must be one of {valid_algorithms}")
        
        hash_func = getattr(hashlib, algorithm)()
        
        with open(file_path, 'rb') as f:
            # Read file in chunks to handle large files
            for chunk in iter(lambda: f.read(4096), b""):
                hash_func.update(chunk)
        
        return hash_func.hexdigest()
    
    @staticmethod
    def calculate_bytes_hash(data: bytes, algorithm: str = 'sha256') -> str:
        """
        Calculate hash of bytes data.
        
        Args:
            data: Bytes data to hash
            algorithm: Hash algorithm ('md5', 'sha1', 'sha256')
            
        Returns:
            Hexadecimal hash string
        """
        valid_algorithms = ['md5', 'sha1', 'sha256']
        if algorithm not in valid_algorithms:
            raise ValueError(f"Invalid algorithm: {algorithm}. Must be one of {valid_algorithms}")
        
        hash_func = getattr(hashlib, algorithm)()
        hash_func.update(data)
        return hash_func.hexdigest()
    
    @staticmethod
    def is_duplicate_file(file_path: str, known_hashes: Set[str], algorithm: str = 'sha256') -> bool:
        """
        Check if a file is a duplicate based on known hashes.
        
        Args:
            file_path: Path to file to check
            known_hashes: Set of known file hashes
            algorithm: Hash algorithm to use
            
        Returns:
            True if file is a duplicate
        """
        if not Path(file_path).exists():
            return False
        
        file_hash = HashUtils.calculate_file_hash(file_path, algorithm)
        return file_hash in known_hashes
    
    @staticmethod
    def scan_directory_for_duplicates(
        directory: str,
        algorithm: str = 'sha256',
        file_patterns: Optional[list] = None
    ) -> dict:
        """
        Scan directory for duplicate files.
        
        Args:
            directory: Directory to scan
            algorithm: Hash algorithm to use
            file_patterns: List of file extensions to include (e.g., ['.jpg', '.png'])
                          If None, includes all files
            
        Returns:
            Dictionary mapping hashes to lists of file paths
        """
        dir_path = Path(directory)
        if not dir_path.exists() or not dir_path.is_dir():
            raise ValueError(f"Invalid directory: {directory}")
        
        hash_map = {}
        
        # Default file patterns for images
        if file_patterns is None:
            file_patterns = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']
        
        # Scan directory
        for file_path in dir_path.rglob('*'):
            if file_path.is_file() and file_path.suffix.lower() in file_patterns:
                try:
                    file_hash = HashUtils.calculate_file_hash(str(file_path), algorithm)
                    
                    if file_hash not in hash_map:
                        hash_map[file_hash] = []
                    
                    hash_map[file_hash].append(str(file_path))
                    
                except (IOError, OSError) as e:
                    # Skip files that can't be read
                    continue
        
        # Filter to only duplicates (hashes with multiple files)
        duplicates = {hash_val: files for hash_val, files in hash_map.items() if len(files) > 1}
        
        return duplicates
    
    @staticmethod
    def get_file_size(file_path: str) -> int:
        """
        Get file size in bytes.
        
        Args:
            file_path: Path to file
            
        Returns:
            File size in bytes
        """
        return Path(file_path).stat().st_size
    
    @staticmethod
    def format_hash(hash_string: str, group_size: int = 8, separator: str = ' ') -> str:
        """
        Format hash string for better readability.
        
        Args:
            hash_string: Original hash string
            group_size: Number of characters per group
            separator: Separator between groups
            
        Returns:
            Formatted hash string
        """
        return separator.join(
            hash_string[i:i + group_size] 
            for i in range(0, len(hash_string), group_size)
        )