"""SkillCorner's data credit, the ``opendata`` repository's URLs, and frame rates."""

CREDIT = "Data: SkillCorner open data (https://github.com/SkillCorner/opendata)"

OPENDATA_RAW_URL = "https://raw.githubusercontent.com/SkillCorner/opendata/master"

# GitHub serves files stored in Git LFS from this host; the raw URL returns their pointer.
OPENDATA_MEDIA_URL = "https://media.githubusercontent.com/media/SkillCorner/opendata/master"

# Tracking, dynamic events and phases of play frames are numbered at this rate.
TRACKING_FPS = 10
