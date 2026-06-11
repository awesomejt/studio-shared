"""studio-core: shared subsystems and canonical vocabulary for Creator Studio apps.

This package holds the code that must behave identically across studio-courses,
studio-playlists and studio-videos. It contains no domain knowledge (the words
"course", "playlist", "video" never appear in code here) and owns no database —
factories shape the *consumer's* tables.
"""

from __future__ import annotations

from . import enums, orgs

__version__ = "0.1.0"

__all__ = ["__version__", "enums", "orgs"]
