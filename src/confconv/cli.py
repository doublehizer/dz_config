"""Command line interface of the converter."""

import argparse
import sys
from pathlib import Path

from .converter import convert
from .errors import ConfigError

EXIT_OK = 0
EXIT_FAILURE = 1


def build_arg_parser():
    """Create the command line argument parser."""
    parser = argparse.ArgumentParser(
        prog="confconv",
        description="Convert a configuration file into TOML (stdout).",
    )
    parser.add_argument(
        "-i",
        "--input",
        required=True,
        help="path to the input configuration file",
    )
    return parser


def main(argv=None):
    """Run the converter and return the process exit code."""
    args = build_arg_parser().parse_args(argv)
    try:
        text = Path(args.input).read_text(encoding="utf-8")
        result = convert(text)
    except (ConfigError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_FAILURE
    sys.stdout.write(result)
    return EXIT_OK
