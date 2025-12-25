# Avatarize

A Python package for managing and generating avatars with multi-database support.

[![Python Version](https://img.shields.io/badge/python-3.14+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Documentation](https://img.shields.io/badge/docs-latest-brightgreen.svg)](https://avatarize.readthedocs.io/)

## Description

Avatarize is a comprehensive Python package designed to help manage and generate avatar images programmatically. This package provides tools for creating, manipulating, and managing avatar images and data across multiple database backends with enterprise-grade features.

## ✨ Features

### Core Avatar Management
- **Multi-size Variants**: Create avatar variants from 16x16 to 1024x1024
- **Duplicate Detection**: Prevent processing identical images using SHA-256 and perceptual hashing
- **Format Support**: JPEG, PNG, and WebP formats with optimization
- **Batch Processing**: Efficient bulk operations for large datasets

### Multi-Database Support
- **SQLite**: Default database for development and testing
- **PostgreSQL**: Production-ready database with optimized performance
- **Database Adapter Interface**: Unified API for all database operations
- **Database Migration**: Easy data transfer between different database systems

### Advanced Operations
- **Async Support**: Non-blocking operations for improved performance
- **Progress Tracking**: Real-time progress monitoring for long operations
- **Error Handling**: Comprehensive logging and error recovery
- **CLI Interface**: Full command-line support for all operations

## 🚀 Quick Start

### Installation

```bash
# Using pip
pip install avatarize

# Using uv (recommended)
uv add avatarize

# With PostgreSQL support
uv add avatarize psycopg[binary]
```

### Basic Usage

#### Command Line Interface

```bash
# Create avatar variants from source image
avatarize create image.jpg --output-dir ./avatars

# Import images into database
avatarize import ./images --database avatars.db

# Export avatars from database
avatarize export --database avatars.db --output-dir ./export

# Detect duplicate images
avatarize detect-duplicates ./images --method perceptual

# Database migration
avatarize db-import source.db target.db
```

#### Python API

```python
from avatarize.core import AvatarCreator
from avatarize.database import DatabaseAdapterFactory

# Create avatar variants
creator = AvatarCreator()
variants, source_hash = creator.create_variants("source.jpg", "./output")

# Store in database
db = DatabaseAdapterFactory.create_adapter("avatars.db")
db.ensure_tables()

# Import images
from avatarize.importers.file_importer import FileImporter
importer = FileImporter(creator, db)
importer.import_file("image.jpg")
```

## 📚 Comprehensive Examples

### Custom Avatar Sizes

```python
from avatarize.core import AvatarCreator

# Define custom sizes
custom_sizes = {
    'favicon': (16, 16),
    'thumbnail': (50, 50),
    'profile': (150, 150),
    'banner': (300, 100),
    'highres': (512, 512)
}

creator = AvatarCreator(sizes=custom_sizes, output_format='WEBP')
variants, source_hash = creator.create_variants("photo.jpg", "./custom_avatars")
```

### Database Integration

```python
from avatarize.database import DatabaseAdapterFactory
from avatarize.importers.file_importer import FileImporter

# Use PostgreSQL for production
db = DatabaseAdapterFactory.create_adapter(
    "postgresql://user:pass@localhost/avatarize"
)

# Batch import directory
creator = AvatarCreator()
importer = FileImporter(creator, db)
stats = importer.import_directory("./user_images", skip_duplicates=True)

print(f"Imported: {stats['imported']}, Duplicates: {stats['duplicates_skipped']}")
```

### Async Operations

```python
import asyncio
from avatarize.core.async_creator import AsyncAvatarCreator

async def process_avatars_async():
    async with AsyncAvatarCreator() as creator:
        # Process single image
        variants, source_hash = await creator.create_variants_async("image.jpg")
        
        # Process multiple images concurrently
        results = await creator.create_variants_batch_async(["img1.jpg", "img2.jpg"])
        return results

# Run async function
results = asyncio.run(process_avatars_async())
```

### Web Application Integration

```python
from flask import Flask, request, send_file
from avatarize.core import AvatarCreator
from avatarize.database import DatabaseAdapterFactory
import io

app = Flask(__name__)
db = DatabaseAdapterFactory.create_adapter("web_avatars.db")

@app.route('/upload', methods=['POST'])
def upload_avatar():
    file = request.files['avatar']
    if file:
        # Create avatar variants
        creator = AvatarCreator()
        variants, source_hash = creator.create_variants(file.stream)
        
        # Store in database and return avatar URLs
        return {
            "message": "Avatar created successfully",
            "variants": list(variants.keys()),
            "hash": source_hash
        }

@app.route('/avatar/<avatar_id>/<size>')
def get_avatar(avatar_id, size):
    avatar_variant = db.get_avatar_variant(int(avatar_id), size)
    if avatar_variant:
        return send_file(
            io.BytesIO(avatar_variant.image_data),
            mimetype=f'image/{avatar_variant.format.lower()}'
        )
    return {"error": "Avatar not found"}, 404
```

## 🗃️ Database Support

### SQLite (Default)
- File-based storage
- Zero configuration
- Perfect for development and testing

### PostgreSQL
- Production-ready
- Connection pooling
- Advanced indexing and performance

### Usage Examples

```python
# SQLite file database
sqlite_db = DatabaseAdapterFactory.create_adapter("avatars.db")

# SQLite in-memory database
memory_db = DatabaseAdapterFactory.create_adapter(":memory:")

# PostgreSQL database
postgres_db = DatabaseAdapterFactory.create_adapter(
    "postgresql://user:password@localhost/avatarize"
)

# Create adapter by type
db = DatabaseAdapterFactory.create_adapter_by_type(
    "postgresql", 
    host="localhost", 
    database="avatarize",
    user="user", 
    password="password"
)
```

## 🔧 CLI Commands

### Core Commands
- `create` - Create avatar variants from source image
- `import` - Import images into avatar database  
- `export` - Export avatars from database to files
- `detect-duplicates` - Detect duplicate images in directory
- `list` - List avatars in database
- `stats` - Show database statistics

### Database Integration Commands
- `db-import` - Import avatars from another database
- `db-export` - Export avatars to another database

### Advanced Usage Examples

```bash
# Create high-quality WebP avatars
avatarize create photo.jpg --format WEBP --quality 90 --output-dir ./webp_avatars

# Import with duplicate skipping
avatarize import ./user_photos --database production.db --skip-duplicates --recursive

# Export specific size only
avatarize export --database avatars.db --size medium --output-dir ./medium_avatars

# Database migration with batch processing
avatarize db-import old.db new.db --batch-size 50
```

## 🚀 Performance Optimization

### Batch Processing
```python
# Process images in batches for memory efficiency
batch_size = 10
total_images = process_large_dataset(images, batch_size=batch_size)
```

### Async Operations
```python
# Use async for I/O-bound operations
async with AsyncAvatarCreator() as creator:
    await creator.create_variants_batch_async(image_paths)
```

### Memory Management
```python
# Process with explicit garbage collection
import gc
for batch in process_in_batches(images, batch_size=5):
    process_batch(batch)
    gc.collect()  # Free memory after each batch
```

## 📖 Documentation

- **[Full Documentation](https://avatarize.readthedocs.io/)** - Complete API reference and guides
- **[Examples Directory](./examples/)** - Ready-to-use code examples
- **[API Reference](./docs/api/)** - Detailed module documentation
- **[User Guides](./docs/guides/)** - Step-by-step tutorials

### Key Documentation Sections
- [Installation Guide](./docs/guides/installation.rst)
- [Quick Start Guide](./docs/guides/quick_start.rst) 
- [CLI Guide](./docs/guides/cli_guide.rst)
- [Performance Guide](./docs/guides/performance_guide.rst)
- [Troubleshooting Guide](./docs/guides/troubleshooting_guide.rst)

## 🧪 Testing

Avatarize includes comprehensive test coverage:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=avatarize

# Run specific test modules
pytest tests/test_comprehensive.py -v
pytest tests/integration/ -v
```

### Test Structure
- **Unit Tests**: Core functionality testing
- **Integration Tests**: Database and cross-module testing
- **Performance Tests**: Benchmarking and optimization validation
- **Error Scenario Tests**: Comprehensive error handling validation

## 🛠️ Development

### Setup Development Environment

```bash
git clone https://github.com/your-username/avatarize.git
cd avatarize
uv sync
uv add --dev pytest black isort flake8 mypy
```

### Code Quality

```bash
# Format code
black src tests
isort src tests

# Lint code
flake8 src tests

# Type checking
mypy src

# Run tests
pytest
```

### Contributing
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Ensure code quality checks pass
6. Submit a pull request

## 📊 Performance Benchmarks

Avatarize is optimized for performance:

- **Image Processing**: < 1 second per image (average)
- **Memory Usage**: < 100MB per batch of 10 images
- **Database Operations**: Efficient batch processing
- **Concurrent Processing**: Async support for high throughput

## 🔄 Migration Between Databases

```python
from avatarize.importers.db_importer import DatabaseImporter

# Migrate from SQLite to PostgreSQL
source_db = DatabaseAdapterFactory.create_adapter("old.db")
target_db = DatabaseAdapterFactory.create_adapter("postgresql://...")

importer = DatabaseImporter(target_db)
stats = importer.import_batch({'connection_string': 'old.db'})

print(f"Migration completed: {stats['imported']} avatars migrated")
```

## 🐛 Troubleshooting

### Common Issues

**Pillow installation fails**
```bash
# Ubuntu/Debian
sudo apt install libjpeg-dev zlib1g-dev

# macOS  
brew install jpeg zlib
```

**PostgreSQL adapter not available**
```bash
pip install psycopg[binary]
```

**Memory issues with large datasets**
```python
# Use smaller batch sizes
AvatarCreator().create_variants_batch(images, batch_size=5)
```

### Getting Help
- Check the [Troubleshooting Guide](./docs/guides/troubleshooting_guide.rst)
- Review [API Documentation](./docs/api/)
- Open an issue on GitHub

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guide](./docs/guides/contribution_guide.rst) for details.

## 📞 Support

- **Documentation**: [https://avatarize.readthedocs.io/](https://avatarize.readthedocs.io/)
- **Issues**: [GitHub Issues](https://github.com/your-username/avatarize/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-username/avatarize/discussions)

---

**Avatarize** - Professional avatar management made simple. 🎯