"""
Django settings loader based on deployment mode
Automatically loads appropriate settings based on DEPLOY_MODE environment variable
"""

import os
import sys

# Get deployment mode, default to development mode
deploy_mode = os.environ.get('DEPLOY_MODE', 'dev').lower()

# Print current loaded configuration mode (for debugging)
print(f"Loading settings for mode: {deploy_mode}")

try:
    if deploy_mode == 'docker':
        # Docker container deployment mode
        from .docker import *
        print("✓ Successfully loaded Docker settings")

    elif deploy_mode == 'prod':
        # Production environment deployment mode (BT Panel)
        from .prod import *
        print("✓ Successfully loaded Production settings")

    elif deploy_mode == 'dev':
        # Development environment mode
        from .dev import *
        print("✓ Successfully loaded Development settings")

    else:
        # Default to development configuration
        from .dev import *
        print(f"⚠ Unknown DEPLOY_MODE '{deploy_mode}', using Development settings")

except ImportError as e:
    print(f"❌ Error loading settings for mode '{deploy_mode}': {e}")

    # Attempt to load default configuration
    try:
        from .default import *
        print("✓ Loaded default settings as fallback")
    except ImportError:
        # If default configuration also does not exist, provide more detailed error message
        print("❌ Could not load any settings. Please check your settings directory.")
        sys.exit(1)

# Verify necessary settings
if not SECRET_KEY or SECRET_KEY.startswith('django-insecure-'):
    print("⚠ WARNING: Using insecure default SECRET_KEY. Please set a secure SECRET_KEY in your environment variables.")