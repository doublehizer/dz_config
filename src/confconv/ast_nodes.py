"""Abstract syntax tree nodes of the configuration language."""

from dataclasses import dataclass
from typing import List

KIND_NUMBER = "number"
KIND_NAME = "name"
KIND_OPERATOR = "operator"
KIND_FUNCTION = "function"


@dataclass(frozen=True)
class Item:
    """One element of a postfix constant expression."""

    kind: str
    value: object


@dataclass(frozen=True)
class Expression:
    """Constant expression in postfix form: ``@[a 1 +]``."""

    items: List[Item]


@dataclass(frozen=True)
class Array:
    """Array value: ``(list v1 v2 ...)``."""

    items: List[object]


@dataclass(frozen=True)
class Entry:
    """Single ``name -> value.`` pair of a dictionary."""

    key: str
    value: object


@dataclass(frozen=True)
class Mapping:
    """Dictionary value: ``{ name -> value. ... }``."""

    entries: List[Entry]


@dataclass(frozen=True)
class Declaration:
    """Translation-time constant declaration: ``name := value;``."""

    name: str
    value: object


@dataclass(frozen=True)
class Program:
    """Whole configuration: declarations followed by the root dictionary."""

    declarations: List[Declaration]
    root: Mapping
