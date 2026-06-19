#!/usr/bin/env python3
"""
OSM Land Use Grid Model
Author: HAMAILI Ahmed-Imad

This module converts OpenStreetMap extracts into a Lambert 93 grid.
Each grid cell receives an occupation coefficient for each land-use type.
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, MutableMapping, Optional, Tuple

from pyproj import Transformer
from shapely.geometry import Polygon, box
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union


LandUseGrid = Dict[Tuple[int, int], Dict[str, float]]


DEFAULT_LANDUSE_FILES: Mapping[str, str] = {
    "residential": "residential.osm",
    "school": "schools2.osm",
    "public services": "public.osm",
    "leisure": "leisure.osm",
    "industry": "industries.osm",
    "retail": "retail.osm",
    "train stations": "trainstation.osm",
}


@dataclass(frozen=True)
class LandUseInput:
    """Description of one OSM input file and the land-use label assigned to it."""

    label: str
    path: Path


@dataclass
class GenerationSummary:
    """Small execution summary written to the console and to the results folder."""

    cell_size: float
    min_x: float
    min_y: float
    max_x: float
    max_y: float
    occupied_cells: int
    polygon_count_by_type: Dict[str, int]
    row_count_by_type: Dict[str, int]
    coefficient_sum_by_type: Dict[str, float]


class LandUseGridGenerator:
    """Generate a 25 m Lambert 93 land-use grid from category-based OSM files."""

    def __init__(self, cell_size: float = 25.0) -> None:
        if cell_size <= 0:
            raise ValueError("cell_size must be greater than zero")

        self.cell_size = float(cell_size)
        self.transformer = Transformer.from_crs("EPSG:4326", "EPSG:2154", always_xy=True)

    def parse_osm_polygons(self, input_file: Path) -> List[BaseGeometry]:
        """Read closed OSM ways from one file and convert them to Lambert 93 polygons."""
        if not input_file.exists():
            raise FileNotFoundError(f"OSM input file not found: {input_file}")

        tree = ET.parse(input_file)
        root = tree.getroot()

        # Store all OSM nodes as Lambert 93 coordinates.
        nodes: Dict[str, Tuple[float, float]] = {}
        for node in root.findall(".//node"):
            node_id = node.get("id")
            lon = node.get("lon")
            lat = node.get("lat")
            if node_id is None or lon is None or lat is None:
                continue

            try:
                x, y = self.transformer.transform(float(lon), float(lat))
            except ValueError:
                continue

            nodes[node_id] = (x, y)

        polygons: List[BaseGeometry] = []

        # Each input file already represents one category. The parser therefore
        # keeps closed ways even when the OSM tags are not perfectly normalized.
        for way in root.findall(".//way"):
            refs = [nd.get("ref") for nd in way.findall("./nd")]
            refs = [ref for ref in refs if ref is not None]

            if len(refs) < 4:
                continue

            coordinates = [nodes[ref] for ref in refs if ref in nodes]
            if len(coordinates) < 4:
                continue

            # OSM closed ways usually repeat the first node id as the last reference.
            # Some exports repeat the first coordinate with a different node id, so the
            # coordinate list is checked too.
            if refs[0] != refs[-1] and coordinates[0] != coordinates[-1]:
                continue

            if coordinates[0] != coordinates[-1]:
                coordinates.append(coordinates[0])

            polygon = Polygon(coordinates)
            if polygon.is_empty:
                continue

            if not polygon.is_valid:
                polygon = polygon.buffer(0)

            if polygon.is_valid and not polygon.is_empty and polygon.area > 0:
                polygons.append(polygon)

        return polygons

    def build_grid(self, inputs: Iterable[LandUseInput]) -> Tuple[LandUseGrid, GenerationSummary]:
        """Build the full land-use grid from all configured OSM files."""
        polygons_by_type: Dict[str, List[BaseGeometry]] = {}
        polygon_count_by_type: Dict[str, int] = {}

        for item in inputs:
            print(f"Reading {item.label}: {item.path}")
            polygons = self.parse_osm_polygons(item.path)
            if not polygons:
                print(f"  No closed polygon found for {item.label}")
                continue

            # Merging per category reduces repeated intersection work.
            merged = unary_union(polygons)
            polygons_by_type[item.label] = [merged]
            polygon_count_by_type[item.label] = len(polygons)
            print(f"  {len(polygons)} polygons found")

        if not polygons_by_type:
            raise RuntimeError("No valid polygon found in the provided OSM files")

        all_bounds = [geometry.bounds for geometries in polygons_by_type.values() for geometry in geometries]
        min_x = min(bounds[0] for bounds in all_bounds)
        min_y = min(bounds[1] for bounds in all_bounds)
        max_x = max(bounds[2] for bounds in all_bounds)
        max_y = max(bounds[3] for bounds in all_bounds)

        grid: LandUseGrid = {}

        for landuse_type, geometries in polygons_by_type.items():
            for geometry in geometries:
                self._write_geometry_to_grid(grid, geometry, landuse_type, min_x, min_y)

        row_count_by_type: Dict[str, int] = {}
        coefficient_sum_by_type: Dict[str, float] = {}

        for landuses in grid.values():
            for landuse_type, coefficient in landuses.items():
                row_count_by_type[landuse_type] = row_count_by_type.get(landuse_type, 0) + 1
                coefficient_sum_by_type[landuse_type] = coefficient_sum_by_type.get(landuse_type, 0.0) + coefficient

        summary = GenerationSummary(
            cell_size=self.cell_size,
            min_x=min_x,
            min_y=min_y,
            max_x=max_x,
            max_y=max_y,
            occupied_cells=len(grid),
            polygon_count_by_type=polygon_count_by_type,
            row_count_by_type=row_count_by_type,
            coefficient_sum_by_type=coefficient_sum_by_type,
        )

        return grid, summary

    def _write_geometry_to_grid(
        self,
        grid: LandUseGrid,
        geometry: BaseGeometry,
        landuse_type: str,
        origin_x: float,
        origin_y: float,
    ) -> None:
        """Accumulate one geometry into every intersecting grid cell."""
        min_x, min_y, max_x, max_y = geometry.bounds

        min_i = math.floor((min_x - origin_x) / self.cell_size)
        max_i = math.floor((max_x - origin_x) / self.cell_size)
        min_j = math.floor((min_y - origin_y) / self.cell_size)
        max_j = math.floor((max_y - origin_y) / self.cell_size)

        cell_area = self.cell_size * self.cell_size

        for i in range(min_i, max_i + 1):
            for j in range(min_j, max_j + 1):
                cell_min_x = origin_x + i * self.cell_size
                cell_min_y = origin_y + j * self.cell_size
                cell = box(
                    cell_min_x,
                    cell_min_y,
                    cell_min_x + self.cell_size,
                    cell_min_y + self.cell_size,
                )

                intersection = geometry.intersection(cell)
                if intersection.is_empty:
                    continue

                coefficient = intersection.area / cell_area
                if coefficient <= 0:
                    continue

                cell_key = (i, j)
                if cell_key not in grid:
                    grid[cell_key] = {}

                current_value = grid[cell_key].get(landuse_type, 0.0)
                grid[cell_key][landuse_type] = min(1.0, current_value + coefficient)


def load_inputs(input_dir: Path, file_mapping: Mapping[str, str]) -> List[LandUseInput]:
    """Create the list of input files expected by the generator."""
    inputs: List[LandUseInput] = []
    missing_files: List[Path] = []

    for label, file_name in file_mapping.items():
        path = input_dir / file_name
        if path.exists():
            inputs.append(LandUseInput(label=label, path=path))
        else:
            missing_files.append(path)

    if missing_files:
        print("Missing OSM files:")
        for path in missing_files:
            print(f"  - {path}")

    if not inputs:
        raise FileNotFoundError(f"No configured OSM file found in {input_dir}")

    return inputs


def export_grid(grid: LandUseGrid, summary: GenerationSummary, output_file: Path) -> None:
    """Write the land-use grid to the required text format."""
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with output_file.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([summary.min_x, summary.min_y, len(grid), int(summary.cell_size)])

        for i, j in sorted(grid.keys()):
            for landuse_type in sorted(grid[(i, j)].keys()):
                writer.writerow([i, j, landuse_type, f"{grid[(i, j)][landuse_type]:.6f}"])


def export_summary(summary: GenerationSummary, output_file: Path) -> None:
    """Write a compact CSV summary for the README and result charts."""
    output_file.parent.mkdir(parents=True, exist_ok=True)

    labels = sorted(set(summary.polygon_count_by_type) | set(summary.row_count_by_type))

    with output_file.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["landuse_type", "polygon_count", "grid_rows", "coefficient_sum"])
        for label in labels:
            writer.writerow([
                label,
                summary.polygon_count_by_type.get(label, 0),
                summary.row_count_by_type.get(label, 0),
                f"{summary.coefficient_sum_by_type.get(label, 0.0):.6f}",
            ])


def build_argument_parser() -> argparse.ArgumentParser:
    """Create the command-line interface."""
    parser = argparse.ArgumentParser(
        description="Convert OSM land-use extracts into a Lambert 93 occupation grid.",
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path("data/osm"),
        help="Directory containing the OSM input files.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("results/landuse_grid.txt"),
        help="Path of the generated grid file.",
    )
    parser.add_argument(
        "--summary",
        type=Path,
        default=Path("results/landuse_summary.csv"),
        help="Path of the generated summary CSV file.",
    )
    parser.add_argument(
        "--cell-size",
        type=float,
        default=25.0,
        help="Grid cell size in meters.",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """Run the generator from the command line."""
    args = build_argument_parser().parse_args(argv)

    try:
        inputs = load_inputs(args.input_dir, DEFAULT_LANDUSE_FILES)
        generator = LandUseGridGenerator(cell_size=args.cell_size)
        grid, summary = generator.build_grid(inputs)

        export_grid(grid, summary, args.output)
        export_summary(summary, args.summary)

        print("\nGeneration completed")
        print(f"Occupied cells: {summary.occupied_cells}")
        print(f"Grid output: {args.output}")
        print(f"Summary output: {args.summary}")
        return 0
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
