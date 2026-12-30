"""Acquire the public reference kernels and coarse global LOLA shape grid."""

import argparse
import hashlib
import os
from http.client import HTTPException
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from astropy.config.paths import get_cache_dir
from astropy.utils import iers

from .progress import report

NAIF = "https://naif.jpl.nasa.gov/pub/naif/generic_kernels/"
LOLA = "https://pds-geosciences.wustl.edu/lro/lro-l-lola-3-rdr-v1/lrolol_1xxx/data/lola_gdr/cylindrical/img/"
LOLA_MIRROR = "https://imbrium.mit.edu/DATA/LOLA_GDR/CYLINDRICAL/IMG/"
FILES = {
    NAIF
    + "spk/planets/de440s.bsp": "c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2",
    NAIF
    + "pck/moon_pa_de440_200625.bpc": "60cd55aa401ea2ea97360636f567554bfe4e37bb829f901b4460a455dfaf783f",
    NAIF
    + "fk/satellites/moon_de440_250416.tf": "a47c71e9c9f33796bdafb2c9d69a7ee447b6016ecad80f71cd6f3e479f9cf768",
    LOLA
    + "ldem_16.img": "a511e40d7a3ea3275945b4da2a1df377133264fab0be94b7434b1cf8907254cb",
    LOLA
    + "ldem_16.lbl": "9aef29463ccc6ed3a3fbe0df3ecd830a99c69e16b564f455507dee2697096579",
}


KERNELS = ["de440s.bsp", "moon_pa_de440_200625.bpc", "moon_de440_250416.tf"]


def astronomy_inputs(directory):
    """Prepare and fingerprint the kernels and bundled IERS data used in offline mode."""
    paths = [directory / name for name in KERNELS]
    if missing := [path.name for path in paths if not path.is_file()]:
        fetch(directory, missing)
    paths.extend(Path(path) for path in (iers.IERS_A_FILE, iers.IERS_B_FILE))
    return {path.name: digest(path) for path in paths}


class AstronomyChanged(ValueError):
    """The saved astronomy differs and the installed kernels match the reference."""


class DownloadError(OSError):
    """A required reference file could not be downloaded to the cache."""


def verify_astronomy(event, checksums):
    saved = event.get("astronomy_sha256")
    if saved == checksums:
        return
    for url, expected in FILES.items():
        name = url.rsplit("/", 1)[1]
        if name in KERNELS and checksums.get(name) != expected:
            raise ValueError(
                f"{name} differs from the reference kernel. Restore it with python -m limbward.fetch."
            )
    if "astronomy_sha256" in event:
        if not isinstance(saved, dict):
            raise ValueError(
                "astronomy_sha256 must map input filenames to their hashes."
            )
        changed = sorted(
            k
            for k in saved.keys() | checksums.keys()
            if saved.get(k) != checksums.get(k)
        )
        package = event.get("iers_data_version")
        versions = f" The project used astropy-iers-data {package}." if package else ""
        raise AstronomyChanged(
            f"Astronomical inputs differ from the saved plan ({', '.join(changed)})."
            f"{versions}"
        )


def default_data_directory():
    """Use the configured cache, then a populated checkout, then the user cache."""
    directory = (
        os.getenv("LIMBWARD_DATA")
        or os.getenv("GRAZETRACE_DATA")
        or os.getenv("MOONCULT_DATA")
    )
    if directory:
        return Path(directory).expanduser()
    local = Path("data")
    if any((local / url.rsplit("/", 1)[1]).is_file() for url in FILES):
        return local
    cache = Path(get_cache_dir("limbward"))
    if not any(cache.iterdir()):
        for name in ("grazetrace", "mooncult"):
            previous = cache.with_name(name)
            if previous.is_dir() and any(previous.iterdir()):
                return previous
    return cache


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def fetch(directory, names=None, *, files=FILES):
    directory.mkdir(exist_ok=True, parents=True)
    for url, expected in files.items():
        target = directory / url.rsplit("/", 1)[1]
        if names is not None and target.name not in names:
            continue
        if target.exists() and digest(target) == expected:
            continue
        print(f"Downloading {target.name}", flush=True)
        with TemporaryDirectory(dir=directory, prefix=".limbward-part-") as staging:
            temporary = Path(staging) / target.name
            sources = [url]
            if url in (LOLA + "ldem_16.img", LOLA + "ldem_16.lbl"):
                sources.append(LOLA_MIRROR + target.name.upper())
            for address in sources:
                label = f"Downloading {target.name} from {address.split('/')[2]}"
                report(label)
                try:
                    with (
                        urlopen(address, timeout=90) as source,
                        temporary.open("wb") as output,
                    ):
                        headers = getattr(source, "headers", {})
                        size = headers.get("Content-Length", "")
                        total = int(size) if size.isdigit() else None
                        while chunk := source.read(256 * 1024):
                            output.write(chunk)
                            report(label, output.tell(), total, "bytes")
                    break
                except (OSError, HTTPException) as error:
                    if isinstance(error, HTTPError):
                        error.close()
                        transient = 500 <= error.code < 600
                    else:
                        transient = isinstance(
                            error,
                            (URLError, ConnectionError, TimeoutError, HTTPException),
                        )
                    if address == sources[-1] or not transient:
                        raise DownloadError(
                            f"Could not prepare {target.name} from {address}: {error}"
                        ) from error
                    print(f"{address}: {error}. Trying {sources[-1]}", flush=True)
            report(f"Verifying {target.name}")
            actual = digest(temporary)
            if actual != expected:
                raise ValueError(
                    f"{target.name}: source digest changed at {address} "
                    f"({headers.get('Content-Type', 'unknown type')}, "
                    f"{temporary.stat().st_size} bytes, SHA-256 {actual}, expected {expected})"
                )
            temporary.replace(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path)
    parser.add_argument(
        "--recalculate",
        action="store_true",
        help="prepare the event with current astronomy",
    )
    parser.add_argument(
        "--terrain", help="select auto or override the event's terrain filename"
    )
    parser.add_argument(
        "--event",
        type=Path,
        help="prepare the lunar terrain for this event or saved plan",
    )
    parser.add_argument(
        "--height-errors",
        action="store_true",
        help="also cache the polar height-error grid for this event",
    )
    args = parser.parse_args()
    directory = args.data or default_data_directory()
    if args.event:
        from .preparation import prepare_event

        try:
            print(
                prepare_event(
                    directory,
                    args.event,
                    height_errors=args.height_errors,
                    terrain=args.terrain,
                    recalculate=args.recalculate,
                )
            )
        except (ValueError, OSError) as error:
            parser.error(str(error))
    elif args.height_errors or args.terrain or args.recalculate:
        parser.error("--height-errors, --terrain and --recalculate require --event")
    else:
        fetch(directory)
