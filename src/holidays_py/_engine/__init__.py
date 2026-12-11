"""The rule registry, the method registry, and year resolution.

Importing this package registers every built-in and country-specific method.
"""

from holidays_py._engine import methods as _methods  # noqa: F401  (registers methods)
