# media-catalog

`media-catalog` is a small offline Python 3.12 service for organizing a directory
of local photos. It checks image types, extracts dimensions, makes thumbnails,
and exports a deterministic JSON catalogue. It never uploads files or contacts
external services.

## Prerequisites

- Python **3.12**
- A Linux environment with the `file` system utility (used to identify MIME types)
- A local folder of `.png`, `.jpg` or `.jpeg` images

On Debian or Ubuntu, install the image inspection utility:

```bash
sudo apt-get update
sudo apt-get install -y file
```

## Set up

Create a virtual environment, activate it, and install the project's listed
Python dependencies:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run

The repository includes three small generated sample images that contain no
EXIF or personal metadata. To process them, run from the project root:

```bash
python -m media_catalog --input samples --output output
```

A successful run generates `output/catalog.json` and PNG thumbnails in
`output/thumbnails/`. Thumbnail paths in the catalogue are relative to the
**output directory** (e.g., `thumbnails/landscape.png.thumb.png`). Source images are
processed in filename order; thumbnails fit within 128 by 128 pixels without
cropping or enlargement. Thumbnail filenames retain the full source filename
with a `.thumb.png` suffix to avoid collisions. Only `.png`, `.jpg` and `.jpeg`
candidates are checked.
Files with unsupported MIME types or corrupt image data are skipped with a
warning; if no usable images remain, the command fails.

## Tests

The test suite uses pytest and creates temporary output folders:

```bash
python -m pytest tests/
```

## Container

```bash
docker build -t media-catalog .
docker run --rm media-catalog
```

The program does not require a network connection once all dependencies and
system packages have been installed.
