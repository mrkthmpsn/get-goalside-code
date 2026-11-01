"""SkillCorner's data credit, ``opendata``'s URLs, frame rates and body pose joints."""

CREDIT = "Data: SkillCorner open data (https://github.com/SkillCorner/opendata)"

OPENDATA_RAW_URL = "https://raw.githubusercontent.com/SkillCorner/opendata/master"

# GitHub serves files stored in Git LFS from this host; the raw URL returns their pointer.
OPENDATA_MEDIA_URL = "https://media.githubusercontent.com/media/SkillCorner/opendata/master"

# Tracking, Dynamic Events and phases of play frames are numbered at this rate.
TRACKING_FPS = 10

# Body pose frames are numbered at this rate, so pose frame = 2.5 × tracking frame.
POSE_FPS = 25

# The 29 joints of SkillCorner's body pose, in the order data/bodypose/README.md lists them.
# l and r are the player's own left and right.
POSE_JOINTS = (
    "nose", "neck", "lEye", "rEye", "lEar", "rEar",
    "lShoulder", "rShoulder", "lElbow", "rElbow", "lWrist", "rWrist",
    "lThumb", "rThumb", "lPinky", "rPinky",
    "midHip", "lHip", "rHip", "lKnee", "rKnee", "lAnkle", "rAnkle",
    "lHeel", "rHeel", "lBigToe", "rBigToe", "lSmallToe", "rSmallToe",
)
