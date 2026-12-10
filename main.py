# make.fun bounty entry for 'Astral Age Sprint: One Minute of Star Magic'.
# The judge compares an eight-stills sheet selected from the finished video.
# This program hands that stills sheet over as the entry image.
# Keep the handoff simple so the make.fun runner can collect it reliably.
"""Prepare the Astral Age Sprint entry for the make.fun judge.

The video is represented for judging by a contact sheet of eight still frames.
This module copies that sheet into the output location expected by make.fun.
It uses only the Python standard library and can run as a standalone program.
"""

import os
from pathlib import Path
import shutil


def main() -> None:
    """Validate the stills sheet, copy it to the runner output, and report the path."""
    source = Path(__file__).resolve().parent / "keyframes.jpg"
    assert source.is_file(), f"Stills sheet does not exist: {source}"
    assert source.stat().st_size <= 1048576, "Stills sheet must be at most 1048576 bytes"

    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / "entry.png"
    shutil.copy2(source, destination)
    print(destination)


if __name__ == "__main__":
    main()
