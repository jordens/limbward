"""Build the desktop directory using the current platform's Python environment."""

from pathlib import Path

from PyInstaller.__main__ import run

from limbward.identity import revision

root = Path(__file__).resolve().parents[1]
build = root / "build"
stamp = build / "freeze" / "_revision.txt"
stamp.parent.mkdir(parents=True, exist_ok=True)
stamp.write_text(revision() + "\n", encoding="utf-8")
run(
    [
        "--noconfirm",
        "--onedir",
        "--name=Limbward",
        f"--distpath={build / 'desktop'}",
        f"--specpath={build / 'freeze'}",
        f"--workpath={build / 'freeze'}",
        "--collect-data=limbward",
        f"--add-data={stamp}:limbward",
        "--collect-all=rasterio",
        # Rasterio uses attributes that attr imports lazily, including validators.
        "--collect-submodules=attr",
        "--hidden-import=matplotlib.backends.backend_svg",
        "--recursive-copy-metadata=limbward",
        f"--add-data={root / 'events/berlin.project.json'}:events",
        f"--add-data={root / 'NOTICE.md'}:.",
        f"--add-data={root / 'LICENSE'}:.",
        str(root / "tools/desktop_app.py"),
    ]
)
