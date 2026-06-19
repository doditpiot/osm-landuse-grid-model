#!/usr/bin/env python3
"""Run the land-use generator on the full OSM dataset placed in data/osm."""

from osm_landuse_grid.generator import main


if __name__ == "__main__":
    raise SystemExit(main())
