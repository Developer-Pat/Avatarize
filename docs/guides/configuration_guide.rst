Configuration Guide
===================

This guide covers configuration options and settings for Avatarize.

Configuration Files
-------------------

Avatarize supports multiple configuration file formats:

**JSON Configuration**
.. code-block:: json

   {
     "default_sizes": [64, 128, 256],
     "quality": 85,
     "format": "JPEG",
     "database": {
       "url": "avatars.db",
       "type": "sqlite"
     },
     "output": {
       "directory": "./output",
       "naming_pattern": "{size}_{hash}.{ext}"
     }
   }

**YAML Configuration**
.. code-block:: yaml

   default_sizes: [64, 128, 256]
   quality: 85
   format: JPEG
   database:
     url: avatars.db
     type: sqlite
   output:
     directory: ./output
     naming_pattern: "{size}_{hash}.{ext}"

**Environment Variables**
.. code-block:: bash

   export AVATARIZE_DATABASE_URL="avatars.db"
   export AVATARIZE_DEFAULT_SIZES="64,128,256"
   export AVATARIZE_QUALITY="85"

Configuration Loading
---------------------

Load configuration from different sources:

.. code-block:: python

   from avatarize.config import Config

   # Load from JSON file
   config = Config.load("config.json")

   # Load from YAML file
   config = Config.load("config.yaml")

   # Load from environment variables
   config = Config.load_from_env()

   # Load with defaults
   config = Config.load_with_defaults("config.json", {
       'default_sizes': [64, 128, 256],
       'quality': 85
   })

Core Configuration Options
--------------------------

**Image Processing Options**
.. code-block:: python

   image_config = {
       'default_sizes': [64, 128, 256],      # Default variant sizes
       'quality': 85,                        # Image quality (1-100)
       'format': 'JPEG',                     # Output format
       'preserve_aspect_ratio': True,        # Maintain aspect ratio
       'optimize': True,                     # Enable optimization
       'progressive': False,                 # Progressive JPEG
       'subsampling': 0,                     # Chroma subsampling
       'dpi': 72,                           # Output DPI
       'background_color': '#FFFFFF',        # Background color
       'crop_to_square': True               # Crop to square
   }

**Database Configuration**
.. code-block:: python

   db_config = {
       'url': 'avatars.db',                  # Database URL
       'type': 'sqlite',                     # Database type
       'schema': {                           # Custom schema
           'table_name': 'avatars',
           'columns': {
               'id': 'INTEGER PRIMARY KEY',
               'source_hash': 'TEXT UNIQUE',
               'variants': 'JSON'
           }
       },
       'pool_config': {                      # Connection pooling
           'pool_size': 10,
           'max_overflow': 20,
           'pool_recycle': 3600
       }
   }

**Output Configuration**
.. code-block:: python

   output_config = {
       'directory': './output',              # Output directory
       'naming_pattern': '{size}_{hash}.{ext}',  # File naming
       'create_subdirectories': True,        # Create size subdirectories
       'overwrite_existing': False,          # Overwrite existing files
       'preserve_metadata': True            # Preserve EXIF metadata
   }

**CLI Configuration**
.. code-block:: python

   cli_config = {
       'verbose': False,                     # Verbose output
       'progress': True,                     # Show progress bars
       'color': True,                        # Colored output
       'log_level': 'INFO',                  # Logging level
       'log_file': 'avatarize.log'          # Log file path
   }

Advanced Configuration
----------------------

**Custom Processing Pipeline**
.. code-block:: python

   pipeline_config = {
       'pre_processors': [
           {
               'name': 'normalize',
               'enabled': True,
               'params': {'method': 'histogram'}
           },
           {
               'name': 'sharpen',
               'enabled': False,
               'params': {'radius': 1, 'percent': 150}
           }
       ],
       'post_processors': [
           {
               'name': 'watermark',
               'enabled': False,
               'params': {'text': 'Avatarize', 'position': 'bottom-right'}
           }
       ]
   }

**Performance Configuration**
.. code-block:: python

   performance_config = {
       'max_workers': 4,                     # Parallel processing workers
       'batch_size': 100,                    # Batch processing size
       'memory_limit_mb': 1024,              # Memory limit
       'cache_enabled': True,                # Enable caching
       'cache_dir': './cache',               # Cache directory
       'cache_ttl': 3600                     # Cache TTL in seconds
   }

**Security Configuration**
.. code-block:: python

   security_config = {
       'allowed_formats': ['JPEG', 'PNG', 'WEBP'],  # Allowed formats
       'max_file_size_mb': 10,               # Maximum file size
       'max_dimension': 4096,                # Maximum image dimension
       'scan_for_malware': False,            # Malware scanning
       'validate_images': True               # Image validation
   }

Configuration Validation
------------------------

Validate configuration settings:

.. code-block:: python

   from avatarize.config import ConfigValidator

   validator = ConfigValidator()
   
   # Validate configuration
   is_valid, errors = validator.validate(config)
   
   if not is_valid:
       for error in errors:
           print(f"Configuration error: {error}")
   
   # Get configuration schema
   schema = validator.get_schema()

Dynamic Configuration
---------------------

Update configuration at runtime:

.. code-block:: python

   # Update single setting
   config.set('quality', 90)
   
   # Update multiple settings
   config.update({
       'quality': 90,
       'format': 'PNG',
       'default_sizes': [128, 256, 512]
   })
   
   # Save updated configuration
   config.save('updated_config.json')

Configuration Templates
-----------------------

Use configuration templates:

.. code-block:: python

   from avatarize.config import ConfigTemplates

   templates = ConfigTemplates()
   
   # Get template for web use
   web_config = templates.get_template('web')
   
   # Get template for mobile app
   mobile_config = templates.get_template('mobile')
   
   # Get template for high quality
   hq_config = templates.get_template('high_quality')

Available templates:
- ``web``: Optimized for web use (smaller files)
- ``mobile``: Optimized for mobile apps
- ``high_quality``: Maximum quality settings
- ``performance``: Performance-optimized settings
- ``development``: Development environment settings

Environment-Specific Configuration
----------------------------------

Load environment-specific configurations:

.. code-block:: python

   # Development configuration
   dev_config = Config.load("config.dev.json")
   
   # Production configuration  
   prod_config = Config.load("config.prod.json")
   
   # Testing configuration
   test_config = Config.load("config.test.json")

Configuration Inheritance
-------------------------

Create hierarchical configurations:

.. code-block:: python

   # Base configuration
   base_config = Config.load("config.base.json")
   
   # Environment-specific overrides
   env_config = Config.load("config.prod.json")
   
   # Merge configurations (environment overrides base)
   final_config = base_config.merge(env_config)

Configuration Examples
----------------------

**Development Configuration**
.. code-block:: json

   {
     "default_sizes": [64, 128, 256],
     "quality": 85,
     "format": "JPEG",
     "database": {
       "url": "avatars_dev.db",
       "type": "sqlite"
     },
     "verbose": true,
     "log_level": "DEBUG"
   }

**Production Configuration**
.. code-block:: json

   {
     "default_sizes": [64, 128, 256, 512],
     "quality": 90,
     "format": "WEBP",
     "database": {
       "url": "postgresql://user:pass@localhost/avatars",
       "type": "postgresql",
       "pool_config": {
         "pool_size": 20,
         "max_overflow": 40
       }
     },
     "performance": {
       "max_workers": 8,
       "batch_size": 500
     },
     "verbose": false,
     "log_level": "INFO"
   }

**High Quality Configuration**
.. code-block:: json

   {
     "default_sizes": [128, 256, 512, 1024],
     "quality": 100,
     "format": "PNG",
     "preserve_metadata": true,
     "output": {
       "naming_pattern": "avatar_{size}px.{ext}",
       "create_subdirectories": true
     }
   }

Best Practices
--------------

1. **Use environment-specific configurations** for different deployments
2. **Validate configurations** before using them
3. **Use templates** for common use cases
4. **Document configuration options** for your team
5. **Use version control** for configuration files
6. **Test configurations** in staging environments
7. **Monitor configuration changes** in production
8. **Use secure storage** for sensitive configuration data
9. **Provide defaults** for all configuration options
10. **Use hierarchical configurations** for complex setups

For complete configuration reference, see the :doc:`API Reference </api/index>` section.