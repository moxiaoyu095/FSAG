"""Database metadata placeholders.

The current MVP is fileless and does not require a live ORM. This module
exists so the package remains importable and can grow into a persisted app.
"""

from dataclasses import dataclass


@dataclass(slots=True)
class DbPlaceholder:
    name: str = "not-configured"
