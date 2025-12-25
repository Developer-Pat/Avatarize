"""
Basic Usage Examples for Avatarize

This module demonstrates basic usage of Avatarize for creating avatars,
managing them in databases, and performing common operations.
"""

import os
from pathlib import Path
from avatarize.core import AvatarCreator
from avatarize.database import DatabaseAdapterFactory
from avatarize.importers.file_importer import FileImporter
from avatarize.exporters.file_exporter import FileExporter


def example_create_avatars():
    """
    Example: Create avatar variants from a source image.
    
    This demonstrates the basic avatar creation functionality.
    """
    print("=== Example: Creating Avatar Variants ===")
    
    # Create avatar creator with custom settings
    creator = AvatarCreator(
        output_format='JPEG',
        quality=85,
        optimize=True
    )
    
    # Create variants from source image
    source_image = "path/to/your/source/image.jpg"  # Replace with actual path
    output_dir = "./avatar_output"
    
    try:
        variants, source_hash = creator.create_variants(source_image, output_dir)
        
        print(f"Created {len(variants)} avatar variants:")
        for size_name in variants.keys():
            print(f"  - {size_name}")
        print(f"Source image hash: {source_hash}")
        print(f"Output directory: {output_dir}")
        
    except FileNotFoundError:
        print("Source image not found. Please provide a valid image path.")
    except Exception as e:
        print(f"Error creating avatars: {e}")


def example_database_operations():
    """
    Example: Store and retrieve avatars from database.
    
    This demonstrates database integration with SQLite.
    """
    print("\n=== Example: Database Operations ===")
    
    # Create database adapter
    db_path = "example_avatars.db"
    db = DatabaseAdapterFactory.create_adapter(db_path)
    
    # Ensure tables exist
    db.ensure_tables()
    
    # Create file importer
    creator = AvatarCreator()
    importer = FileImporter(creator, db)
    
    # Import a single image
    image_path = "path/to/your/image.jpg"  # Replace with actual path
    
    try:
        success = importer.import_file(image_path, skip_duplicates=True)
        
        if success:
            print(f"Successfully imported: {image_path}")
            
            # List avatars in database
            avatars = db.list_avatars(limit=5)
            print(f"Avatars in database: {len(avatars)}")
            
            # Get database statistics
            stats = db.get_database_stats()
            print(f"Database stats: {stats}")
        else:
            print(f"Duplicate image skipped: {image_path}")
            
    except Exception as e:
        print(f"Error during database operations: {e}")
    
    # Clean up
    if os.path.exists(db_path):
        os.remove(db_path)


def example_export_avatars():
    """
    Example: Export avatars from database to files.
    
    This demonstrates exporting functionality.
    """
    print("\n=== Example: Exporting Avatars ===")
    
    # Setup: Create database with some avatars first
    db_path = "export_example.db"
    db = DatabaseAdapterFactory.create_adapter(db_path)
    db.ensure_tables()
    
    creator = AvatarCreator()
    importer = FileImporter(creator, db)
    
    # Import a test image (you would need an actual image file)
    # importer.import_file("test_image.jpg")
    
    # Create exporter
    exporter = FileExporter(db)
    export_dir = "./export_output"
    
    try:
        # Export all avatars
        stats = exporter.export_all_avatars(export_dir)
        
        print("Export completed:")
        print(f"  Total avatars: {stats['total_avatars']}")
        print(f"  Exported: {stats['exported']}")
        print(f"  Errors: {stats['errors']}")
        
    except Exception as e:
        print(f"Error during export: {e}")
    
    # Clean up
    if os.path.exists(db_path):
        os.remove(db_path)
    if os.path.exists(export_dir):
        import shutil
        shutil.rmtree(export_dir)


def example_custom_sizes():
    """
    Example: Create avatars with custom sizes.
    
    This demonstrates using custom avatar dimensions.
    """
    print("\n=== Example: Custom Avatar Sizes ===")
    
    # Define custom sizes
    custom_sizes = {
        'profile': (150, 150),      # Square profile picture
        'banner': (300, 100),       # Banner style
        'thumbnail': (75, 75),      # Small thumbnail
        'large_profile': (300, 300) # Large profile
    }
    
    creator = AvatarCreator(
        sizes=custom_sizes,
        output_format='PNG',
        quality=90
    )
    
    source_image = "path/to/your/source/image.jpg"  # Replace with actual path
    output_dir = "./custom_sizes_output"
    
    try:
        variants, source_hash = creator.create_variants(source_image, output_dir)
        
        print(f"Created {len(variants)} custom avatar variants:")
        for size_name, dimensions in custom_sizes.items():
            print(f"  - {size_name}: {dimensions[0]}x{dimensions[1]}")
            
    except Exception as e:
        print(f"Error creating custom avatars: {e}")


if __name__ == "__main__":
    # Run examples
    example_create_avatars()
    example_database_operations()
    example_export_avatars()
    example_custom_sizes()
    
    print("\n=== Examples Completed ===")
    print("Note: Replace 'path/to/your/source/image.jpg' with actual image paths to run these examples.")