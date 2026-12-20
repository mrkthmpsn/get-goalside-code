"""Loaders, table schemas and event types for StatsBomb's open data.

Each data type has a module holding its download, conversion and scan
functions: ``statsbomb.competitions``, ``statsbomb.matches`` and
``statsbomb.events``. Files download into
``<data_dir>/statsbomb/source/<commit>/``, mirroring the ``data/`` folder of
StatsBomb's ``open-data`` repository at that commit, and converted tables are
written to ``<data_dir>/statsbomb/tables/``. StatsBomb's user agreement
requires its logo on analysis published from the data, and every written
Parquet file carries ``CREDIT`` in its footer.
"""
