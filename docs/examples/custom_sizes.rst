Custom Sizes and Variants
=========================

This guide demonstrates how to create custom avatar sizes and variants with Avatarize.

Basic Custom Sizes
------------------

Create avatars with specific dimensions:

.. code-block:: python

   from avatarize.core import AvatarCreator

   def create_custom_sizes(source_image, output_dir):
       creator = AvatarCreator()
       
       # Define custom sizes
       custom_sizes = [
           32,    # Small icon
           64,    # Standard icon
           128,   # Medium avatar
           256,   # Large avatar
           512,   # Profile picture
           1024   # High resolution
       ]
       
       variants, source_hash = creator.create_variants(
           source_image, 
           output_dir,
           sizes=custom_sizes
       )
       
       print(f"Created {len(variants)} variants:")
       for variant in variants:
           print(f"  - {variant['size']}x{variant['size']}: {variant['path']}")
       
       return variants, source_hash

Aspect Ratio Preservation
-------------------------

Create variants with specific aspect ratios:

.. code-block:: python

   def create_aspect_ratio_variants(source_image, output_dir):
       creator = AvatarCreator()
       
       # Define sizes with different aspect ratios
       aspect_ratios = [
           (64, 64),     # Square
           (128, 64),    # Wide
           (64, 128),    # Tall
           (256, 128),   # Banner
           (128, 256)    # Portrait
       ]
       
       variants = []
       for width, height in aspect_ratios:
           try:
               variant = creator.create_variant(
                   source_image,
                   output_dir,
                   width=width,
                   height=height,
                   preserve_aspect_ratio=True
               )
               variants.append(variant)
               print(f"Created {width}x{height} variant")
               
           except Exception as e:
               print(f"Failed to create {width}x{height}: {e}")
       
       return variants

Progressive Sizes
-----------------

Create progressively larger variants:

.. code-block:: python

   def create_progressive_sizes(source_image, output_dir, base_size=16, steps=8):
       creator = AvatarCreator()
       
       # Create sizes that double each time
       sizes = [base_size * (2 ** i) for i in range(steps)]
       
       variants, source_hash = creator.create_variants(
           source_image,
           output_dir,
           sizes=sizes
       )
       
       print("Created progressive sizes:")
       for variant in sorted(variants, key=lambda x: x['size']):
           print(f"  - {variant['size']}px")
       
       return variants, source_hash

Custom Naming Patterns
----------------------

Use custom naming for output files:

.. code-block:: python

   def create_custom_named_variants(source_image, output_dir):
       creator = AvatarCreator()
       
       sizes = [64, 128, 256]
       naming_patterns = {
           64: "icon_small",
           128: "icon_medium", 
           256: "icon_large"
       }
       
       variants = []
       for size in sizes:
           variant = creator.create_variant(
               source_image,
               output_dir,
               size=size,
               filename_prefix=naming_patterns[size]
           )
           variants.append(variant)
       
       return variants

Quality Settings
----------------

Adjust image quality for different use cases:

.. code-block:: python

   def create_quality_variants(source_image, output_dir):
       creator = AvatarCreator()
       
       quality_settings = [
           {'size': 64, 'quality': 85, 'format': 'JPEG'},   # Web use
           {'size': 128, 'quality': 90, 'format': 'JPEG'},  # Better quality
           {'size': 256, 'quality': 95, 'format': 'JPEG'},  # High quality
           {'size': 512, 'quality': 100, 'format': 'PNG'}   # Lossless
       ]
       
       variants = []
       for settings in quality_settings:
           variant = creator.create_variant(
               source_image,
               output_dir,
               size=settings['size'],
               quality=settings['quality'],
               format=settings['format']
           )
           variants.append(variant)
       
       return variants

Multiple Format Output
----------------------

Create variants in different formats:

.. code-block:: python

   def create_multiformat_variants(source_image, output_dir):
       creator = AvatarCreator()
       
       format_configs = [
           {'size': 64, 'format': 'JPEG', 'suffix': 'jpg'},
           {'size': 64, 'format': 'PNG', 'suffix': 'png'},
           {'size': 64, 'format': 'WEBP', 'suffix': 'webp'},
           {'size': 128, 'format': 'JPEG', 'suffix': 'jpg'},
           {'size': 128, 'format': 'PNG', 'suffix': 'png'},
           {'size': 128, 'format': 'WEBP', 'suffix': 'webp'}
       ]
       
       variants = []
       for config in format_configs:
           variant = creator.create_variant(
               source_image,
               output_dir,
               size=config['size'],
               format=config['format'],
               filename_suffix=config['suffix']
           )
           variants.append(variant)
       
       return variants

Custom Processing Options
-------------------------

Apply custom processing to variants:

.. code-block:: python

   def create_processed_variants(source_image, output_dir):
       creator = AvatarCreator()
       
       processing_options = [
           {
               'size': 64,
               'grayscale': True,
               'filename_suffix': 'bw'
           },
           {
               'size': 64,
               'blur_radius': 2,
               'filename_suffix': 'blurred'
           },
           {
               'size': 128,
               'contrast': 1.5,
               'filename_suffix': 'high_contrast'
           },
           {
               'size': 128,
               'brightness': 1.2,
               'filename_suffix': 'bright'
           }
       ]
       
       variants = []
       for options in processing_options:
           variant = creator.create_variant(
               source_image,
               output_dir,
               **options
           )
           variants.append(variant)
       
       return variants

Size-Based Directory Structure
------------------------------

Organize output by size categories:

.. code-block:: python

   from pathlib import Path

   def create_sized_directories(source_image, base_output_dir):
       creator = AvatarCreator()
       
       size_categories = {
           'tiny': [16, 24, 32],
           'small': [48, 64],
           'medium': [96, 128],
           'large': [192, 256],
           'xlarge': [384, 512]
       }
       
       all_variants = []
       
       for category, sizes in size_categories.items():
           category_dir = Path(base_output_dir) / category
           category_dir.mkdir(parents=True, exist_ok=True)
           
           variants, source_hash = creator.create_variants(
               source_image,
               str(category_dir),
               sizes=sizes
           )
           
           all_variants.extend(variants)
           print(f"Created {len(variants)} variants in {category}/")
       
       return all_variants

Dynamic Size Calculation
------------------------

Calculate sizes based on source image:

.. code-block:: python

   from PIL import Image

   def create_dynamic_sizes(source_image, output_dir):
       creator = AvatarCreator()
       
       # Get source image dimensions
       with Image.open(source_image) as img:
           width, height = img.size
           min_dimension = min(width, height)
       
       # Calculate sizes relative to source
       relative_sizes = [
           int(min_dimension * 0.125),  # 1/8
           int(min_dimension * 0.25),   # 1/4
           int(min_dimension * 0.5),    # 1/2
           int(min_dimension * 0.75),   # 3/4
           min_dimension                # Original size
       ]
       
       # Filter to reasonable sizes
       max_size = 1024
       sizes = [min(size, max_size) for size in relative_sizes if size >= 16]
       
       variants, source_hash = creator.create_variants(
           source_image,
           output_dir,
           sizes=sizes
       )
       
       print(f"Created variants from source ({width}x{height}):")
       for variant in variants:
           print(f"  - {variant['size']}px")
       
       return variants, source_hash

Template-Based Variant Creation
-------------------------------

Use templates for consistent variant sets:

.. code-block:: python

   def create_template_variants(source_image, output_dir, template_name="web_standard"):
       creator = AvatarCreator()
       
       templates = {
           'web_standard': [16, 32, 64, 128, 256],
           'mobile_app': [48, 96, 192, 384],
           'social_media': [64, 128, 256, 512],
           'icon_set': [16, 24, 32, 48, 64, 128],
           'profile_pictures': [64, 128, 256, 512, 1024]
       }
       
       if template_name not in templates:
           raise ValueError(f"Unknown template: {template_name}")
       
       sizes = templates[template_name]
       variants, source_hash = creator.create_variants(
           source_image,
           output_dir,
           sizes=sizes
       )
       
       print(f"Created {template_name} template variants:")
       for variant in variants:
           print(f"  - {variant['size']}px")
       
       return variants, source_hash

# Usage examples
if __name__ == "__main__":
   # Create custom sizes
   variants = create_custom_sizes("source.jpg", "./output")
   
   # Create with aspect ratios
   variants = create_aspect_ratio_variants("source.jpg", "./output")
   
   # Create progressive sizes
   variants, source_hash = create_progressive_sizes("source.jpg", "./output")
   
   # Create with custom naming
   variants = create_custom_named_variants("source.jpg", "./output")