# make.fun bounty entry: 'Astral Age Sprint: One Minute of Star Magic'.
# This small script presents the complete bounty entry when it is run.
# Its whole program is one minute of star magic, gathered into a single line.
# Keep that line brief so it fits the bounty's character limit.
# The line was checked against the bounty's rules.

"""A tiny entry for a make.fun creative coding bounty.

The Astral Age Sprint asks for one minute of star magic.
Here, the entire moment is held in one carefully chosen line of text.
Running this module prints that line for the bounty entry.
"""

from pathlib import Path

LINE = "The stars don't grant wishes; they just keep the receipts of every one you've ever made."


def main() -> None:
    """Check the bounty length limit and print the star magic line."""
    assert len(LINE) <= 140
    # Save a copy for the bounty judge when its output directory is available.
    output_dir = Path('/output')
    if output_dir.is_dir():
        (output_dir / 'entry.txt').write_text(LINE + '\n', encoding='utf-8')
    print(LINE)


if __name__ == '__main__':
    main()
