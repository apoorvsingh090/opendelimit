"""Skip GIS-stack tests cleanly when geopandas is not installed.

CI installs the full stack (`pip install -e '.[dev,ensemble]'`) and runs
everything; a bare local checkout without geopandas/shapely/pyogrio
should still be able to run the pure-Python tests (test_config,
test_population) instead of dying at collection.
"""

import importlib.util

if importlib.util.find_spec("geopandas") is None:
    collect_ignore = [
        "test_build_integration.py",
        "test_ensemble.py",
        "test_graph.py",
        "test_joins.py",
        "test_national.py",
        "test_rules.py",
        "test_rules_cli.py",
        "test_shrug.py",
    ]
