Installation Guide
==================

This guide covers the installation of Avatarize in different environments.

Prerequisites
-------------

Before installing Avatarize, ensure you have:

- **Python 3.14+** (required)
- **pip** or **uv** (package manager)
- **Pillow** dependencies (system libraries for image processing)

System Requirements
-------------------

### Minimum Requirements
- Python 3.14+
- 512MB RAM
- 100MB disk space

### Recommended Requirements
- Python 3.14+
- 2GB RAM
- 1GB disk space
- Multi-core processor for better performance

Installation Methods
--------------------

### Method 1: Using pip (Recommended)

.. code-block:: bash

   pip install avatarize

### Method 2: Using uv (Fast and Reliable)

.. code-block:: bash

   uv add avatarize

### Method 3: From Source

.. code-block:: bash

   git clone https://github.com/your-username/avatarize.git
   cd avatarize
   uv sync

Optional Dependencies
---------------------

### PostgreSQL Support

For PostgreSQL database support:

.. code-block:: bash

   pip install avatarize[postgresql]
   # or
   uv add avatarize psycopg[binary]

### Development Dependencies

For development and testing:

.. code-block:: bash

   pip install avatarize[dev]
   # or
   uv add --dev pytest pytest-cov black isort flake8 mypy

Verification
------------

After installation, verify that Avatarize is properly installed:

.. code-block:: python

   python -c "import avatarize; print('Avatarize installed successfully!')"

You can also test the CLI:

.. code-block:: bash

   avatarize --help

Platform-Specific Instructions
------------------------------

### Linux (Ubuntu/Debian)

.. code-block:: bash

   # Install system dependencies
   sudo apt update
   sudo apt install python3-dev python3-pip libjpeg-dev zlib1g-dev

   # Install Avatarize
   pip install avatarize

### macOS

.. code-block:: bash

   # Install using Homebrew (optional)
   brew install python

   # Install Avatarize
   pip install avatarize

### Windows

.. code-block:: powershell

   # Ensure Python is installed and in PATH
   python --version

   # Install Avatarize
   pip install avatarize

Docker Installation
-------------------

### Using Docker

.. code-block:: bash

   # Pull the official image (when available)
   docker pull avatarize/avatarize:latest

   # Run as container
   docker run -v $(pwd):/data avatarize/avatarize create /data/image.jpg

### Docker Compose

Create a ``docker-compose.yml`` file:

.. code-block:: yaml

   version: '3.8'
   services:
     avatarize:
       image: avatarize/avatarize:latest
       volumes:
         - ./data:/data
       working_dir: /data

Development Installation
------------------------

For development work:

1. **Clone the repository**:

   .. code-block:: bash

      git clone https://github.com/your-username/avatarize.git
      cd avatarize

2. **Set up development environment**:

   .. code-block:: bash

      uv sync
      uv add --dev pytest black isort flake8 mypy

3. **Install in development mode**:

   .. code-block:: bash

      pip install -e .

4. **Run tests**:

   .. code-block:: bash

      pytest

Troubleshooting
---------------

### Common Issues

**Issue**: Pillow installation fails
**Solution**: Install system dependencies first

.. code-block:: bash

   # Ubuntu/Debian
   sudo apt install libjpeg-dev zlib1g-dev

   # macOS
   brew install jpeg zlib

   # Windows: Use pre-compiled wheels or install from conda-forge

**Issue**: PostgreSQL adapter not available
**Solution**: Install psycopg

.. code-block:: bash

   pip install psycopg[binary]

**Issue**: Permission errors
**Solution**: Use virtual environment or user install

.. code-block:: bash

   python -m venv venv
   source venv/bin/activate  # Linux/macOS
   # venv\Scripts\activate  # Windows
   pip install avatarize

Next Steps
----------

After successful installation:

1. Check out the :doc:`quick_start` guide
2. Explore the :doc:`cli_guide` for command-line usage
3. Review the :doc:`../api/index` for programmatic usage

Need Help?
----------

- Check the :doc:`troubleshooting_guide`
- Open an issue on GitHub
- Check the project documentation