#!/usr/bin/env python3
"""Run the land-use generator on the small sample dataset."""

from osm_landuse_grid.generator import main


if __name__ == "__main__":
    raise SystemExit(
        main([
            "--input-dir",
            "data/sample_osm",
            "--output",
            "results/sample_landuse_grid.txt",
            "--summary",
            "results/sample_landuse_summary.csv",
        ])
    )
