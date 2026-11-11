"""Shared test fixtures."""

import shutil
import zipfile
from pathlib import Path
from urllib.request import urlretrieve

import pytest


TEST_FILES = {
    "shapes/EUROPE_S_C1_ADM1.parquet": "https://zenodo.org/records/20765043/files/EUROPE_S_C1_ADM1.parquet?download=1",
    "shapes/EUROPE_L_C34_ADM1.parquet": "https://zenodo.org/records/20765043/files/EUROPE_L_C34_ADM1.parquet?download=1",
    "module_pv_wind_integration_test.zip": "https://surfdrive.surf.nl/public.php/dav/files/SPrSqw8c4B8HoKX/?accept=zip",
}


@pytest.fixture(scope="session")
def user_path() -> Path:
    """Download and unzip test files."""
    user_dir = Path("resources/user/")
    # If test suite has been downloaded, assume everything is OK.
    # Otherwise, re-download.
    for name, file_url in TEST_FILES.items():
        file_path = user_dir / name

        if file_path.exists():
            continue

        file_path.parent.mkdir(parents=True, exist_ok=True)

        urlretrieve(file_url, file_path)

        if file_path.suffix == ".zip":
            # Extract all files in the top-level directory `module_pv_wind_integration_test`
            # into user_dir.
            with zipfile.ZipFile(file_path) as zfile:
                zfile.extractall(user_dir)
            for path in (user_dir / file_path.stem).iterdir():
                shutil.move(path, user_dir / path.name)
            (user_dir / file_path.stem).rmdir()

    return user_dir
