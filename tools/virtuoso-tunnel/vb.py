#!/usr/bin/env python
"""virtuoso-bridge CLI launcher (repo src via PYTHONPATH)."""
import sys
from virtuoso_bridge.cli import main

if __name__ == "__main__":
    sys.exit(main())
