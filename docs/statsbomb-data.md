# Notes on StatsBomb's open data

Properties of the files in StatsBomb's [`open-data`](https://github.com/hudl/open-data) repository that change what an analysis of the `statsbomb.*` tables finds, each with what it means for using the tables.

Figures described as covering 17 competition-seasons come from 2,844 matches: the Women's Super League 2018/19, 2019/20, 2020/21 and 2023/24; the Frauen-Bundesliga, Liga F and Serie A Women 2023/24; the NWSL 2023; the Women's World Cup 2023 and Women's Euro 2025; the men's World Cup 2022; the Premier League 2003/04 and 2015/16; and La Liga, Ligue 1, Serie A and the 1. Bundesliga 2015/16. Figures described as covering 340 matches come from 20 of each. The copy of the data they were measured on was not all from one commit, so a count may differ slightly from one made on the pinned commit.

## Terms of use

StatsBomb's [user agreement](https://github.com/hudl/open-data/blob/master/LICENSE.pdf) (last updated 8 September 2023) sets these conditions, among others:

- Published analysis must credit StatsBomb and use its logo (1.4). The logo is in StatsBomb's media pack, which the `open-data` README links to.
- The data may not be passed on to third parties (1.2.1).
- The data, and analysis derived from it, may not be commercially exploited (1.2.2).

**For the tables:** converted tables hold StatsBomb's data, so the agreement covers them too. To let someone else reproduce an analysis, give them the `goalside` version and the commit, which they can use to download and convert the same files.

## The published files change

StatsBomb updates matches that are already published. The data commit of 26 May 2026, the one `goalside` downloads by default, added 771 events files and changed 217 of the 2,844 in the 17 competition-seasons. It also moved the kick-off times of 49 of the 64 men's World Cup 2022 matches two hours earlier.

**For the tables:** `OPEN_DATA_COMMIT` in `goalside.statsbomb.constants` fixes the commit, and every download and convert function takes another as `commit`. Each commit's files have their own folder under `statsbomb/source/`, and the `source` key in a table's Parquet footer names the commit it came from. Converting a match again from another commit replaces its tables.

## Coverage of the converters

The columns, IDs and labels of the event tables come from the 17 competition-seasons. The repository has 4,235 events files at the pinned commit, and the other 1,391 have not been converted.

**For the tables:** the converters raise a `ValueError` that names any field, ID or label they do not recognise, so a match outside the 17 competition-seasons may fail to convert, and nothing is written for it.

## Locations follow the acting team

Every event's locations are given as if its own team attacks towards x = 120, on a pitch 120 long and 80 wide whatever the ground's real size. A shot and the save from it are therefore at opposite ends.

**For the tables:** to put an opponent's event in the same frame, use `(120 - x, 80 - y)`. Distances are in StatsBomb's units, which its specification calls yards, and equal yards on the ground only where the pitch is 120 by 80.

## Shots and the goalkeeper

In the 340 matches, every shot is linked through `related_events` to exactly one Goal Keeper event. The time from the shot to that event is the keeper event's `timestamp` minus the shot's, both measured from the start of the period to the millisecond.

A shot's `duration` measures the same time unless the shot is deflected. For all 3,016 on-target shots without `shot_deflected`, `timestamp + duration` lands on the keeper event. For 123 of the 129 deflected on-target shots it lands on the linked Block event, and for 5 on the keeper event.

**For the tables:** take a shot's time to the goalkeeper from the two timestamps, because `duration` stops at the block for most deflected shots.

## Links are often listed by one event only

Of the 1,729,512 links in the 340 matches' `related_events` lists, 499,826 are listed by only one of the two events.

**For the tables:** `statsbomb.related_events` holds the links as published, so a search for everything linked to an event needs to look in both `event_id` and `related_event_id`.

## Shot end heights

`shot_end_location_z` is published for every on-target shot in the 340 matches, and for 3,039 of the 5,666 others. StatsBomb's specification gives the posts as y = 36 and y = 44 and the crossbar as 2.67.

## Flags are published only when true

A flag such as `shot_first_time` or `under_pressure` is in the files only when it is true: all 67,037 flag values inside the event-type fields of the 340 matches are `true`.

**For the tables:** flags hold true or null. Use `fill_null(False)` before counting or negating one, since in Polars `~pl.col("shot_deflected")` is null wherever the flag is.

## Fields missing from the specification

The files hold fields that StatsBomb's events specification (v4.0.0) does not list, such as `shot.one_on_one`, `shot.redirect` and `pass.aerial_won`. Many repeat a label as a flag, as `shot.saved_to_post` does for the outcome Saved to Post. The position with ID 0, Substitute, is also missing from it; it is on events of players on the bench, such as a card.

**For the tables:** these columns are kept, and their descriptions in [docs/schemas/](schemas/) say "Not in the specification".

## Older data versions

`metadata_data_version` in `statsbomb.matches` gives the version of StatsBomb's collection that a match follows, and `metadata_shot_fidelity_version` and `metadata_xy_fidelity_version` the precision of its locations, where 2 is the higher. They are null on matches published without them. Match 19714 (Women's Super League 2018/19) follows version 1.0.3 and has whole-number freeze frame locations, where 3910736 (Liga F 2023/24) has them to a tenth of a unit.

**For the tables:** check the fidelity versions before comparing fine differences in location between competition-seasons.
