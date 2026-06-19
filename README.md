# OSM Land Use Grid Model

**Author:** HAMAILI Ahmed-Imad

Python program for building a 25 m land-use grid from OpenStreetMap extracts. The input data is split by land-use category, converted from WGS84 to Lambert 93, intersected with a regular grid, then exported as a text file containing occupation coefficients per cell.

The project was cleaned from several working scripts. The final version is based on the last GDAL-oriented script (`GIS2.py`) and was rewritten into a clearer Python package with English comments, command-line scripts, a small sample dataset and result documentation.

## What the program does

![Processing flow](docs/figures/processing-flow.png)

The program reads OSM files such as `residential.osm`, `schools2.osm`, `public.osm`, `leisure.osm`, `industries.osm`, `retail.osm` and `trainstation.osm`. Each file represents one land-use category.

For every closed OSM polygon, the program:

1. reads the polygon coordinates in WGS84 (`EPSG:4326`),
2. converts them to Lambert 93 (`EPSG:2154`),
3. creates a 25 m square grid covering the whole dataset,
4. computes the intersection between each polygon and each touched grid cell,
5. writes one output row per occupied cell and land-use type.

The occupation coefficient is the part of a 25 m cell covered by a land-use polygon.

![Coefficient explanation](docs/figures/coefficient-explanation.png)

## Repository layout

```txt
.
|-- README.md
|-- requirements.txt
|-- src/
|   `-- osm_landuse_grid/
|       |-- __init__.py
|       `-- generator.py
|-- scripts/
|   |-- run_sample.py
|   |-- run_full_dataset.py
|   |-- run_sample.bat
|   `-- run_full_dataset.bat
|-- data/
|   |-- osm/
|   `-- sample_osm/
|-- results/
|-- docs/
|   |-- figures/
|   `-- report/
`-- .gitignore
```

## Input files

The full dataset must be placed in `data/osm/` with these file names:

```txt
residential.osm
schools2.osm
public.osm
leisure.osm
industries.osm
retail.osm
trainstation.osm
```

The full OSM extracts are not stored in this repository because they are large and can change depending on the exported area. A small sample dataset is provided in `data/sample_osm/` so the program can be tested immediately.

## Output format

The generated file starts with one header line:

```txt
min_x,min_y,occupied_cell_count,cell_size
```

Then each row uses this format:

```txt
i,j,landuse_type,coefficient
```

Example:

```txt
0,612,residential,0.247315
0,614,residential,0.159429
0,615,residential,0.121896
```

Meaning:

- `i`, `j`: grid cell coordinates,
- `landuse_type`: category assigned to the polygon source file,
- `coefficient`: proportion of the 25 m cell covered by this land-use type.

A coefficient close to `1.0` means the cell is almost fully covered. A lower coefficient means only part of the cell intersects the polygon.

## Install

Create a Python environment and install the dependencies:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

On Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run the sample dataset

Windows:

```bat
scripts\run_sample.bat
```

Linux/macOS:

```bash
export PYTHONPATH=src
python scripts/run_sample.py
```

This writes:

```txt
results/sample_landuse_grid.txt
results/sample_landuse_summary.csv
```

## Run the full dataset

Put the full OSM extracts in `data/osm/`, then run:

Windows:

```bat
scripts\run_full_dataset.bat
```

Linux/macOS:

```bash
export PYTHONPATH=src
python scripts/run_full_dataset.py
```

Default output:

```txt
results/landuse_grid.txt
results/landuse_summary.csv
```

The same program can also be called directly:

```bash
export PYTHONPATH=src
python -m osm_landuse_grid.generator --input-dir data/osm --output results/landuse_grid.txt --cell-size 25
```

## Full dataset result summary

The original run produced a grid header with:

```txt
min_x=978642.0454128844
min_y=6711451.268749816
occupied_cells=111119
cell_size=25
```

The exported grid contained 113,995 lines, because some cells contain more than one land-use type.

![Full dataset rows](docs/figures/full-dataset-grid-rows.png)

![Full dataset coefficient sum](docs/figures/full-dataset-coefficient-sum.png)

Summary table:

| Land-use type | Grid rows | Sum of occupation coefficients |
|---|---:|---:|
| industry | 8,801 | 4,173.168615 |
| leisure | 7,075 | 4,678.299347 |
| public services | 124 | 24.328357 |
| residential | 94,857 | 15,801.414150 |
| retail | 2,158 | 846.823445 |
| school | 951 | 244.526340 |
| train stations | 28 | 4.709548 |

## Report

A PDF version of the original report is included here:

[Land Use Grid Model report](docs/report/land-use-grid-model-report.pdf)

## Notes on the cleaned version

Several files in the original folder were intermediate attempts. The cleaned project keeps the last useful implementation idea and reorganizes it into a simpler structure:

- old exploratory scripts were removed,
- comments and docstrings were rewritten in English,
- the main script was moved to `src/osm_landuse_grid/generator.py`,
- sample data was added for quick testing,
- generated full outputs and large raw OSM extracts were kept out of Git,
- the result summary and figures were kept for documentation.

## GitHub description

```txt
Python tool that converts OSM land-use extracts into a 25 m Lambert 93 grid with per-cell occupation coefficients.
```

## Suggested topics

```txt
python
openstreetmap
gis
lambert93
land-use
geospatial
shapely
pyproj
grid-model
```
