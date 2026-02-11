#!/usr/bin/env python3
"""Development launcher for mediahelper."""

import sys
from pathlib import Path

# Add project root to path so we can import the package
sys.path.insert(0, str(Path(__file__).parent))

from mediahelper.cli import main

main()
