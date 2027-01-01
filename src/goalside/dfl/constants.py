"""The DFL open data's credit, where it is published, its frame rate and its non-club team IDs."""

CREDIT = (
    "Data: Deutsche Fußball Liga (DFL), CC BY 4.0, from Bassek et al., An integrated dataset "
    "of spatiotemporal and event data in elite soccer, Scientific Data 12, 195 (2025), "
    "doi:10.1038/s41597-025-04505-y"
)

# The dataset's figshare page, from which the 21 files are downloaded by hand: figshare's
# download host refuses scripts.
FIGSHARE_ARTICLE_URL = (
    "https://springernature.figshare.com/articles/dataset/"
    "An_integrated_dataset_of_spatiotemporal_and_event_data_in_elite_soccer/28196177"
)

# Position frames are numbered at this rate, and each frame's T is 40 ms after the last.
POSITIONS_FPS = 25

# The TeamId of the ball's frame sets and of the referees'; every other TeamId is a club's.
BALL_TEAM_ID = "BALL"
REFEREE_TEAM_ID = "referee"
