# Bangladesh crop–climate dataset: build code

Code that builds the dataset described in *A Multi-Decadal Subnational Crop-Climate Dataset for Machine Learning-Based Yield Prediction in Bangladesh* (Ifty, Ifaz and Shikder).

- **Code DOI:** https://doi.org/10.5281/zenodo.24683701 (release v1.0.0).
- **Dataset:** Mendeley Data, https://doi.org/10.17632/wssjvmg3pb. The data files, metadata and validation outputs are there, not in this repository.
- **Coverage:** area and production of Aus, Aman and Boro rice, jute and potato.
  - 64 districts from 2004-2006 to 2025.
  - 23 former districts from 1983 to 2025.
- **Sources:** values are extracted from the PDF publications of the Bangladesh Bureau of Statistics (BBS), with the edition, table and page of every value.
- **Linked layers:** crop-season climate from CRU TS 4.10, CHIRPS v3.0 and ERA5-Land, and MODIS vegetation indices.

## What the code does

`scripts/run_all.py` runs every step in order:

| Step | Script |
|---|---|
| Download the BBS PDFs and check their SHA-256 checksums | `fetch_sources.py` |
| Read and correct the *45 Years Agriculture Statistics of Major Crops* tables | `extract45.py`, `checks45.py`, `build45.py` |
| Read the Yearbook editions 2012-2025 and choose one value per district and year | `extract_yb.py`, `merge_yb.py` |
| Write the district and former-district crop panels | `assemble.py` |
| Build the climate and vegetation layers | `climate_layer.py` (CRU TS), `climate_extra.py` (CHIRPS, ERA5-Land), `vegetation_layer.py` (MODIS) |
| Run the validation | `validate_new.py`, `validate_climate_new.py`, `validate_satellite.py`, `validate_gridded.py` |
| Fit the baseline yield models | `benchmark.py` |
| Write the package, figures, number macros, Croissant metadata and checksums | `package.py`, `make_figures.py`, `fig_workflow.py`, `make_numbers.py`, `make_croissant.py` |

## Running it

1. Set up the environment. You need Python 3.14 and poppler (`pdftotext` 26.11):
   ```
   python -m venv .venv && .venv/bin/pip install -r requirements.txt
   ```
2. Download the external inputs. Each script is resumable:
   ```
   .venv/bin/python scripts/fetch_external.py . downloads    # CRU TS, GSOD, FAOSTAT, USDA, GDHY, geoBoundaries, OCHA,
                                                             # Sentinel-1 rice maps, AsiaRiceYield4km, SPAM 2010
   .venv/bin/python scripts/fetch_chirps.py downloads        # CHIRPS v3.0 monthly and pentadal, Bangladesh window
   .venv/bin/python scripts/fetch_era5land.py downloads      # ERA5-Land; needs a free Copernicus CDS account and ~/.cdsapirc
   .venv/bin/python scripts/fetch_modis.py downloads         # MODIS MOD13A1 v061 from Microsoft Planetary Computer
   ```
3. Build everything:
   ```
   .venv/bin/python scripts/run_all.py package work downloads
   ```
   `package/` must contain `metadata/sources.csv` and `metadata/gsod_stations.csv`; copies are in `metadata/` here. A rebuild in an empty folder reproduces the published data, metadata and validation files byte for byte.

## Licence

The code is under the MIT licence. The dataset is under CC BY 4.0, except the CRU TS files, which are under the Open Database License. Please cite the dataset, the BBS publications and the source of each climate or vegetation layer you use.
