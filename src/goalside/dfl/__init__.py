"""Converters, table schemas and scan functions for the DFL's open data.

The IDSSE dataset holds the DFL's official position data, match information and
events for seven matches of the 2022/23 Bundesliga and 2. Bundesliga, published
on figshare under CC BY 4.0. ``dfl.match_information`` converts the match
information and ``dfl.positions`` the position data; the events are not yet
converted. figshare's download host refuses scripts, so the files are
downloaded by hand into ``<data_dir>/dfl/source/``, or passed to a converter as
``source``, and converted tables are written to ``<data_dir>/dfl/tables/``.
The DFL and the dataset's paper must be credited in anything published from the
data, and every written Parquet file carries ``CREDIT`` in its footer.
"""
