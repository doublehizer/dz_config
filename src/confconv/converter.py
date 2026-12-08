"""Full conversion pipeline: text -> AST -> data -> TOML."""

from .evaluator import evaluate
from .parser import parse
from .toml_writer import dumps


def convert(text):
    """Convert configuration text into TOML text."""
    return dumps(evaluate(parse(text)))
