# Recipes

Worked answers to questions about SkillCorner's open data, each with the code that answers it and how to read the result. Every recipe's code runs in the package's tests, against the published files, so it works with the version of `goalside` it ships with.

The files are numbered in a reading order: the tables first, then tracking on the pitch, players' movement, team shape, body pose, pose and movement together, and finally a search of a whole match for one pose. Each file stands on its own, so any one can be read first.

Most recipes use match 1925299 (Brisbane Roar v Perth Glory, 2024-12-21), one of the two matches with full body pose. Each file says what it needs: the small files (about 5 MB per match), a match's tracking (about 100 MB), or a full body pose match (a 600 MB archive). Recipes that draw need the `plot` extra (`pip install goalside[plot]`), and those that draw a pitch need [mplsoccer](https://mplsoccer.readthedocs.io/).

## [1. Working with the tables](1-working-with-the-tables.md)
Small files.

- [Load a match](1-working-with-the-tables.md#load-a-match): download, convert and validate one match.
- [Players and their events](1-working-with-the-tables.md#players-and-their-events): who shot, and who passed most, with their shirt numbers and roles.
- [Reading only what you need](1-working-with-the-tables.md#reading-only-what-you-need): one match, a few columns, and what a lazy query reads.
- [Checking Parquet](1-working-with-the-tables.md#checking-parquet): is a folder written by another tool a valid `skillcorner.dynamic_events` v1, and which versions wrote a file?

## [2. On the pitch](2-on-the-pitch.md)
A match's tracking.

- [Positions at a pass](2-on-the-pitch.md#positions-at-a-pass): every player's position as a pass is played, drawn on a pitch.
- [An animated clip](2-on-the-pitch.md#an-animated-clip): the five seconds before a shot, as a GIF.

## [3. Top speed and sprints](3-top-speed-and-sprints.md)
A match's tracking. Each player's fastest second, and their sprints over 25 km/h.

## [4. Team shape by phase](4-team-shape-by-phase.md)
A match's tracking. How wide and how long each team is while building up, checked against SkillCorner's own measure.

## [5. Body pose](5-body-pose.md)
Small files: the 309-frame pose sample.

- [A shot in body pose](5-body-pose.md#a-shot-in-body-pose): J. Brazete's shot, as a 3D skeleton and as a sequence in his facing frame.
- [Who has pose in a frame](5-body-pose.md#who-has-pose-in-a-frame): the players on the pitch without resolved joints.

## [6. Facing and moving](6-facing-and-moving.md)
A full body pose match. Combines the movement of recipe 3 with the pose of recipe 5.

- [Moving against the way you face](6-facing-and-moving.md#moving-against-the-way-you-face): how often players move away from the way their hips, shoulders or head face, by speed.
- [Sideways and backwards](6-facing-and-moving.md#sideways-and-backwards): each player's metres moving sideways and backwards relative to their hips, and the longest backpedals.

## [7. Similar moments](7-similar-moments.md)
A full body pose match. The moments in a match when a player's body was shaped most like J. Brazete's as he shot, and which of them were passes or shots.

Figures in these recipes are drawn from SkillCorner's open data, which must be credited in anything published from it. `make_figures.py` redraws them from the recipes' own code.
