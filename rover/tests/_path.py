"""
Lets the test scripts import config.py, motors.py, etc. from the folder above.

When you run `python tests/motor_left.py`, Python only looks for imports in the
tests/ folder. Adding the parent folder to the search path fixes that.
Each test does `import _path` as its first import.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
