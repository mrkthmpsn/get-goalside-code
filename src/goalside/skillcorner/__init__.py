"""Loaders, table schemas and event types for SkillCorner's open data.

Each data type has a module holding its download, conversion and scan
functions, such as ``skillcorner.dynamic_events``. Files download into
``<data_dir>/skillcorner/source/``, mirroring the ``data/`` folder of
SkillCorner's ``opendata`` repository, and converted tables are written to
``<data_dir>/skillcorner/tables/``. SkillCorner must be credited in anything
published from the data, and every written Parquet file carries ``CREDIT`` in
its footer.
"""
