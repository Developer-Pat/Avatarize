"""
Command-line interface for avatarize.

This module provides CLI commands for creating, managing,
and exporting avatars from the command line.
"""

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from ..core.creator import AvatarCreator
from ..database.base import DatabaseAdapterFactory
from ..importers.file_importer import FileImporter
from ..exporters.file_exporter import FileExporter
from ..importers.db_importer import DatabaseImporter
from ..exporters.db_exporter import DatabaseExporter
from ..utils.duplicate_detector import DuplicateDetector
from ..utils.logging_config import LoggingConfig, ErrorHandler


# Configure logging
logger = LoggingConfig.get_logger(__name__)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Avatarize - Avatar management and generation tool",
        prog="avatarize"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Create command
    create_parser = subparsers.add_parser("create", help="Create avatar variants from source image")
    create_parser.add_argument("source_image", help="Path to source image file")
    create_parser.add_argument("--output-dir", "-o", default="./output", 
                             help="Output directory for avatar variants")
    create_parser.add_argument("--format", "-f", choices=["JPEG", "PNG", "WEBP"], 
                             default="JPEG", help="Output image format")
    create_parser.add_argument("--quality", "-q", type=int, default=85,
                             help="JPEG quality (1-100)")
    
    # Import command
    import_parser = subparsers.add_parser("import", help="Import images into avatar database")
    import_parser.add_argument("source", help="Source directory or file")
    import_parser.add_argument("--database", "-d", default="avatars.db",
                             help="Database connection string or file path")
    import_parser.add_argument("--skip-duplicates", action="store_true",
                             help="Skip duplicate images")
    import_parser.add_argument("--recursive", "-r", action="store_true",
                             help="Recursively scan directories")
    
    # Export command
    export_parser = subparsers.add_parser("export", help="Export avatars from database")
    export_parser.add_argument("--database", "-d", default="avatars.db",
                             help="Database connection string or file path")
    export_parser.add_argument("--output-dir", "-o", default="./export",
                             help="Output directory")
    export_parser.add_argument("--avatar-id", type=int,
                             help="Export specific avatar by ID")
    export_parser.add_argument("--size", choices=["tiny", "small", "medium", "large", "xlarge", "xxlarge", "hd"],
                             help="Export specific size only")
    
    # Detect duplicates command
    dup_parser = subparsers.add_parser("detect-duplicates", help="Detect duplicate images")
    dup_parser.add_argument("directory", help="Directory to scan for duplicates")
    dup_parser.add_argument("--method", choices=["hash", "perceptual"], default="hash",
                          help="Duplicate detection method")
    dup_parser.add_argument("--similarity", type=float, default=0.95,
                          help="Similarity threshold for perceptual hashing")
    
    # List command
    list_parser = subparsers.add_parser("list", help="List avatars in database")
    list_parser.add_argument("--database", "-d", default="avatars.db",
                           help="Database connection string or file path")
    list_parser.add_argument("--limit", type=int, default=50,
                           help="Maximum number of avatars to list")
    
    # Stats command
    stats_parser = subparsers.add_parser("stats", help="Show database statistics")
    stats_parser.add_argument("--database", "-d", default="avatars.db",
                            help="Database connection string or file path")
    
    # Database import command
    db_import_parser = subparsers.add_parser("db-import", help="Import avatars from another database")
    db_import_parser.add_argument("source_db", help="Source database connection string")
    db_import_parser.add_argument("target_db", help="Target database connection string")
    db_import_parser.add_argument("--batch-size", type=int, default=100,
                                help="Batch size for import operations")
    db_import_parser.add_argument("--avatar-ids", type=int, nargs="+",
                                help="Specific avatar IDs to import")
    
    # Database export command
    db_export_parser = subparsers.add_parser("db-export", help="Export avatars to another database")
    db_export_parser.add_argument("source_db", help="Source database connection string")
    db_export_parser.add_argument("target_db", help="Target database connection string")
    db_export_parser.add_argument("--batch-size", type=int, default=100,
                                help="Batch size for export operations")
    db_export_parser.add_argument("--avatar-ids", type=int, nargs="+",
                                help="Specific avatar IDs to export")
    db_export_parser.add_argument("--size", choices=["tiny", "small", "medium", "large", "xlarge", "xxlarge", "hd"],
                                help="Export specific size only")

    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    try:
        if args.command == "create":
            return handle_create(args)
        elif args.command == "import":
            return handle_import(args)
        elif args.command == "export":
            return handle_export(args)
        elif args.command == "detect-duplicates":
            return handle_detect_duplicates(args)
        elif args.command == "list":
            return handle_list(args)
        elif args.command == "stats":
            return handle_stats(args)
        elif args.command == "db-import":
            return handle_db_import(args)
        elif args.command == "db-export":
            return handle_db_export(args)
        else:
            print(f"Unknown command: {args.command}")
            return 1
            
    except Exception as e:
        logger.error(f"Command execution failed: {e}")
        print(f"Error: {e}")
        return 1


def handle_create(args) -> int:
    """Handle create command."""
    source_path = Path(args.source_image)
    if not source_path.exists():
        print(f"Error: Source image not found: {args.source_image}")
        return 1
    
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Create avatar variants
    creator = AvatarCreator(output_format=args.format, quality=args.quality)
    
    try:
        variants, source_hash = creator.create_variants(str(source_path), str(output_dir))
        print(f"Created {len(variants)} avatar variants:")
        for size_name in variants.keys():
            print(f"  - {size_name}")
        print(f"Output directory: {output_dir}")
        return 0
        
    except Exception as e:
        print(f"Error creating avatar variants: {e}")
        return 1


def handle_import(args) -> int:
    """Handle import command."""
    source_path = Path(args.source)
    if not source_path.exists():
        print(f"Error: Source not found: {args.source}")
        return 1
    
    # Initialize components
    creator = AvatarCreator()
    db_adapter = DatabaseAdapterFactory.create_adapter(args.database)
    importer = FileImporter(creator, db_adapter)
    
    try:
        if source_path.is_file():
            # Import single file
            success = importer.import_file(str(source_path), args.skip_duplicates)
            if success:
                print(f"Imported: {source_path}")
                return 0
            else:
                print(f"Skipped duplicate: {source_path}")
                return 0
                
        elif source_path.is_dir():
            # Import directory
            stats = importer.import_directory(
                str(source_path),
                skip_duplicates=args.skip_duplicates
            )
            
            print("Import completed:")
            print(f"  Total files: {stats['total_files']}")
            print(f"  Imported: {stats['imported']}")
            print(f"  Duplicates skipped: {stats['duplicates_skipped']}")
            print(f"  Errors: {stats['errors']}")
            
            if stats['error_files']:
                print("  Error files:")
                for error_file in stats['error_files'][:5]:  # Show first 5 errors
                    print(f"    - {error_file}")
                if len(stats['error_files']) > 5:
                    print(f"    ... and {len(stats['error_files']) - 5} more")
            
            return 0 if stats['errors'] == 0 else 1
            
    except Exception as e:
        print(f"Error during import: {e}")
        return 1


def handle_export(args) -> int:
    """Handle export command."""
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    db_adapter = DatabaseAdapterFactory.create_adapter(args.database)
    exporter = FileExporter(db_adapter)
    
    try:
        if args.avatar_id:
            # Export specific avatar
            success = exporter.export_avatar(args.avatar_id, str(output_dir))
            return 0 if success else 1
            
        elif args.size:
            # Export all avatars of specific size
            stats = exporter.export_by_size(args.size, str(output_dir))
            print(f"Exported {stats['exported']} avatars of size '{args.size}'")
            return 0 if stats['errors'] == 0 else 1
            
        else:
            # Export all avatars
            stats = exporter.export_all_avatars(str(output_dir))
            print("Export completed:")
            print(f"  Total avatars: {stats['total_avatars']}")
            print(f"  Exported: {stats['exported']}")
            print(f"  Errors: {stats['errors']}")
            return 0 if stats['errors'] == 0 else 1
            
    except Exception as e:
        print(f"Error during export: {e}")
        return 1


def handle_detect_duplicates(args) -> int:
    """Handle detect-duplicates command."""
    directory = Path(args.directory)
    if not directory.exists() or not directory.is_dir():
        print(f"Error: Directory not found: {args.directory}")
        return 1
    
    detector = DuplicateDetector()
    
    try:
        if args.method == "hash":
            duplicates = detector.detect_duplicates_by_hash(str(directory))
        else:
            duplicates = detector.detect_duplicates_by_perceptual_hash(
                str(directory), args.similarity
            )
        
        stats = detector.get_duplicate_statistics(duplicates)
        
        print("Duplicate detection results:")
        print(f"  Total duplicate groups: {stats['total_groups']}")
        print(f"  Total duplicate files: {stats['total_duplicate_files']}")
        print(f"  Largest group size: {stats['largest_group_size']}")
        print(f"  Average group size: {stats['average_group_size']:.2f}")
        
        if duplicates:
            print("\nDuplicate groups:")
            for group_id, files in list(duplicates.items())[:10]:  # Show first 10 groups
                print(f"  {group_id} ({len(files)} files):")
                for file_path in files[:3]:  # Show first 3 files per group
                    print(f"    - {file_path}")
                if len(files) > 3:
                    print(f"    ... and {len(files) - 3} more")
            if len(duplicates) > 10:
                print(f"  ... and {len(duplicates) - 10} more groups")
        
        return 0
        
    except Exception as e:
        print(f"Error during duplicate detection: {e}")
        return 1


def handle_list(args) -> int:
    """Handle list command."""
    db_adapter = DatabaseAdapterFactory.create_adapter(args.database)
    
    try:
        avatars = db_adapter.list_avatars(limit=args.limit)
        
        print(f"Avatars in database (showing {len(avatars)} of {args.limit}):")
        for avatar in avatars:
            collection = db_adapter.get_avatar(avatar.id)
            variant_count = len(collection.variants) if collection else 0
            created_date = avatar.created_at.strftime('%Y-%m-%d') if hasattr(avatar.created_at, 'strftime') else str(avatar.created_at)[:10]
            print(f"  ID: {avatar.id:4d} | {avatar.original_filename:30s} | "
                  f"Variants: {variant_count:2d} | Created: {created_date}")
        
        return 0
        
    except Exception as e:
        logger.error(f"Error listing avatars: {e}")
        print(f"Error listing avatars: {e}")
        return 1


def handle_stats(args) -> int:
    """Handle stats command."""
    db_adapter = DatabaseAdapterFactory.create_adapter(args.database)
    
    try:
        stats = db_adapter.get_database_stats()
        
        print("Database Statistics:")
        print(f"  Total avatars: {stats['total_avatars']}")
        print(f"  Total variants: {stats['total_variants']}")
        print(f"  Total storage: {stats['total_storage_bytes']:,} bytes")
        print(f"  Average variants per avatar: {stats['avg_variants_per_avatar']:.2f}")
        
        # Show database-specific stats if available
        if 'database_size' in stats:
            print(f"  Database size: {stats['database_size']}")
        
        return 0
        
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        print(f"Error getting statistics: {e}")
        return 1


def handle_db_import(args) -> int:
    """Handle database import command."""
    try:
        # Create target database adapter
        target_db = DatabaseAdapterFactory.create_adapter(args.target_db)
        
        # Create database importer
        importer = DatabaseImporter(target_db)
        
        # Prepare source database parameters
        source_db_params = {'connection_string': args.source_db}
        
        # Perform import
        if args.avatar_ids:
            stats = importer.import_from_database(source_db_params, args.avatar_ids)
        else:
            stats = importer.import_batch(source_db_params, args.batch_size)
        
        # Display results
        print("Database Import Results:")
        print(f"  Total processed: {stats['total_processed']}")
        print(f"  Imported: {stats['imported']}")
        print(f"  Duplicates skipped: {stats['duplicates_skipped']}")
        print(f"  Errors: {stats['errors']}")
        
        if stats['errors'] > 0 and stats.get('error_details'):
            print(f"  Error details (first 5):")
            for error in stats['error_details'][:5]:
                print(f"    - {error}")
        
        return 0 if stats['errors'] == 0 else 1
        
    except Exception as e:
        logger.error(f"Database import failed: {e}")
        print(f"Error during database import: {e}")
        return 1


def handle_db_export(args) -> int:
    """Handle database export command."""
    try:
        # Create source database adapter
        source_db = DatabaseAdapterFactory.create_adapter(args.source_db)
        
        # Create database exporter
        exporter = DatabaseExporter(source_db)
        
        # Prepare target database parameters
        target_db_params = {'connection_string': args.target_db}
        
        # Perform export
        if args.size:
            stats = exporter.export_by_size(target_db_params, args.size)
        elif args.avatar_ids:
            stats = exporter.export_to_database(target_db_params, args.avatar_ids)
        else:
            stats = exporter.export_batch(target_db_params, args.batch_size)
        
        # Display results
        print("Database Export Results:")
        print(f"  Total processed: {stats['total_processed']}")
        print(f"  Exported: {stats['exported']}")
        print(f"  Duplicates skipped: {stats['duplicates_skipped']}")
        print(f"  Errors: {stats['errors']}")
        
        if stats['errors'] > 0 and stats.get('error_details'):
            print(f"  Error details (first 5):")
            for error in stats['error_details'][:5]:
                print(f"    - {error}")
        
        return 0 if stats['errors'] == 0 else 1
        
    except Exception as e:
        logger.error(f"Database export failed: {e}")
        print(f"Error during database export: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())