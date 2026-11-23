
"""
Download the official Stack Overflow Developer Survey 2026 datasets.

The CSV files are stored locally in the data/ directory
and are not committed to GitHub.
"""

from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError, HTTPError
import shutil
import argparse


# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"

# Official Stack Overflow 2026 download URLs
FILES = {
    "survey_results_public.csv": (
        "https://media.githubusercontent.com/media/StackExchange/"
        "Survey/main/packages/archive/2026/survey_results_public.csv"
    ),
    "survey_results_schema.csv": (
        "https://media.githubusercontent.com/media/StackExchange/"
        "Survey/main/packages/archive/2026/survey_results_schema.csv"
    ),
}


def download_file(filename, url, force=False):
    """Download a file if it does not already exist."""

    destination = DATA_DIR / filename

    # Skip existing files unless force is enabled
    if destination.exists() and destination.stat().st_size > 0 and not force:
        print(f"[SKIP] {filename} already exists.")
        return

    temporary_file = destination.with_suffix(destination.suffix + ".part")

    print(f"[DOWNLOAD] {filename}...")

    try:
        with urlopen(url, timeout=60) as response:
            if response.status != 200:
                raise RuntimeError(f"HTTP error: {response.status}")

            with open(temporary_file, "wb") as output:
                shutil.copyfileobj(response, output)

        # Replace destination only after successful download
        temporary_file.replace(destination)

        size_mb = destination.stat().st_size / (1024 * 1024)
        print(f"[OK] {filename} downloaded ({size_mb:.2f} MB).")

    except (HTTPError, URLError, OSError, RuntimeError) as error:
        if temporary_file.exists():
            temporary_file.unlink()

        raise RuntimeError(
            f"Could not download {filename}: {error}"
        ) from error


def main():
    parser = argparse.ArgumentParser(
        description="Download Stack Overflow Survey 2026 datasets."
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Download files again, even if they already exist."
    )
    args = parser.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    print("Stack Overflow Developer Survey 2026")
    print("------------------------------------")

    for filename, url in FILES.items():
        download_file(filename, url, force=args.force)

    print("\nAll datasets are ready!")


if __name__ == "__main__":
    main()

