<!-- needs: tracking -->
# 2. On the pitch

These recipes draw match 1925299's tracking on a pitch, as one moment and as an animated clip. They need the match's tracking, about 100 MB, converted with `download_tracking` and `convert_tracking` from `goalside.skillcorner.tracking` after the steps in [Load a match](1-working-with-the-tables.md#load-a-match); the `plot` extra (`pip install goalside[plot]`); and mplsoccer (`pip install mplsoccer`), a library that draws football pitches. SkillCorner's pitch coordinates are in metres with the centre spot at (0, 0): x runs along the length of the pitch, from −52.5 at one goal line to 52.5 at the other on a 105 m pitch, and y runs across its width. The plot functions draw in these coordinates, and mplsoccer's `skillcorner` pitch type draws a pitch in them, sized from the match's `pitch_length` and `pitch_width`. `player_styles` reads each team's shirt and number colours from `skillcorner.matches` and each player's team and shirt number from `skillcorner.match_players`, and the plot functions use the result to draw each player.

## Positions at a pass

A pass is played at the `frame_end` of the player possession it ends, so the players' positions at the pass are the rows of `skillcorner.tracking` at that frame. This recipe draws A. Burke-Gilroy's pass to K. Jelacic, event `8_111`. The Dynamic Events data give coordinates as if the acting team always attacks towards positive x, so for a team attacking the other way both coordinates are negated relative to tracking, which uses one set of coordinates for the whole match. The `to_pitch_frame` function negates them back on those rows, after which the pass arrow lines up with the tracked players.

```python
import polars as pl
from mplsoccer import Pitch

from goalside.skillcorner.dynamic_events import scan_dynamic_events
from goalside.skillcorner.frames import DYNAMIC_EVENTS_COORDINATES, to_pitch_frame
from goalside.skillcorner.match import scan_match_players, scan_matches
from goalside.skillcorner.plot import player_styles, plot_events, plot_tracking_frame
from goalside.skillcorner.tracking import scan_tracking, scan_tracking_frames

in_match = pl.col("match_id") == 1925299
match = scan_matches().filter(in_match).collect().row(0, named=True)
styles = player_styles(match, scan_match_players().filter(in_match).collect())

events = to_pitch_frame(scan_dynamic_events().filter(in_match), DYNAMIC_EVENTS_COORDINATES)
the_pass = events.filter(pl.col("event_id") == "8_111").collect()
frame = the_pass["frame_end"][0]
players = scan_tracking().filter(in_match & (pl.col("frame") == frame)).collect()
ball = (
    scan_tracking_frames().filter(in_match & (pl.col("frame") == frame))
    .select("ball_data_x", "ball_data_y").collect().row(0)
)

pitch = Pitch(
    pitch_type="skillcorner",
    pitch_length=match["pitch_length"],
    pitch_width=match["pitch_width"],
    pitch_color="#c9d8bf",
    line_color="white",
)
figure, ax = pitch.draw(figsize=(10, 7))
plot_tracking_frame(ax, players, styles, ball=ball)
pass_line = (("x_end", "y_end"), ("player_targeted_x_pass", "player_targeted_y_pass"))
plot_events(ax, the_pass, start=pass_line[0], end=pass_line[1], colour="#2f5bd3")
figure.savefig("positions-at-a-pass.png", dpi=100)
```

![Every player's position as A. Burke-Gilroy passes to K. Jelacic, match 1925299](images/positions-at-a-pass.png)

*Data: SkillCorner open data.*

The arrow runs from the passer at the end of his possession (`x_end`, `y_end`) to the receiver at the moment of the pass (`player_targeted_x_pass`, `player_targeted_y_pass`). Each team is drawn in its kit colours from `match.json`. Players outside the camera's view, whose positions SkillCorner estimated, are drawn faded with a dashed edge, and the players the camera saw are drawn solid.

## An animated clip

The `animate_tracking` function steps through a run of `tracking_frames` rows, moving each player and the ball to that frame's positions and labelling the frame with its period, match clock and frame number. This recipe animates the 51 frames up to J. Brazete's shot, event `8_871`, which are the last five seconds of play before it, and saves them as a GIF.

```python
import polars as pl
from mplsoccer import Pitch

from goalside.skillcorner.dynamic_events import scan_dynamic_events
from goalside.skillcorner.match import scan_match_players, scan_matches
from goalside.skillcorner.plot import animate_tracking, player_styles
from goalside.skillcorner.tracking import scan_tracking, scan_tracking_frames

in_match = pl.col("match_id") == 1925299
match = scan_matches().filter(in_match).collect().row(0, named=True)
styles = player_styles(match, scan_match_players().filter(in_match).collect())

is_shot = in_match & (pl.col("event_id") == "8_871")
shot = scan_dynamic_events().filter(is_shot).collect().row(0, named=True)
in_clip = in_match & pl.col("frame").is_between(shot["frame_end"] - 50, shot["frame_end"])
frames = scan_tracking_frames().filter(in_clip).collect()
players = scan_tracking().filter(in_clip).collect()

pitch = Pitch(
    pitch_type="skillcorner",
    pitch_length=match["pitch_length"],
    pitch_width=match["pitch_width"],
    pitch_color="#c9d8bf",
    line_color="white",
)
figure, ax = pitch.draw(figsize=(8, 5.5))
animation = animate_tracking(ax, frames, players, styles)
animation.save("shot.gif", writer="pillow", fps=10, dpi=70)
```

![The five seconds of play before J. Brazete's shot, match 1925299](images/shot.gif)

*Data: SkillCorner open data.*

At `fps=10`, the frame rate of tracking, the clip plays in real time. Saving the GIF needs only Pillow, which matplotlib installs, and `animation.save("shot.mp4", fps=10)` saves a video where ffmpeg is installed. Markdown viewers such as GitHub's play a GIF where the page shows it, which is why this recipe saves one.
