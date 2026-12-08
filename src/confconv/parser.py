"""Parser of the educational configuration language (pyparsing based)."""

from pyparsing import (
    Forward,
    OneOrMore,
    ParseBaseException,
    Regex,
    StringEnd,
    Suppress,
    ZeroOrMore,
)

from .ast_nodes import (
    KIND_FUNCTION,
    KIND_NAME,
    KIND_NUMBER,
    KIND_OPERATOR,
    Array,
    Declaration,
    Entry,
    Expression,
    Item,
    Mapping,
    Program,
)
from .errors import ConfigError

HEX_BASE = 16
HEX_PATTERN = r"0[xX][0-9a-fA-F]+(?![0-9A-Za-z_])"
NAME_PATTERN = r"[a-z][a-z0-9_]*"
ARRAY_OPEN_PATTERN = r"\(list(?=[\s)])"
FUNCTION_PATTERN = r"(?:sort|max)\(\)"
OPERATOR_PATTERN = r"[-+*]"
COMMENT_PATTERN = r'"[^\n]*'


def _number_action(tokens):
    """Convert a hexadecimal literal into an integer."""
    return int(tokens[0], HEX_BASE)


def _number_item(tokens):
    """Build an expression item from a hexadecimal literal."""
    return Item(KIND_NUMBER, int(tokens[0], HEX_BASE))


def _name_item(tokens):
    """Build an expression item referring to a constant."""
    return Item(KIND_NAME, tokens[0])


def _operator_item(tokens):
    """Build an expression item for an arithmetic operator."""
    return Item(KIND_OPERATOR, tokens[0])


def _function_item(tokens):
    """Build an expression item for a function such as ``sort()``."""
    return Item(KIND_FUNCTION, tokens[0])


def _expression_action(tokens):
    """Collect expression items into an Expression node."""
    return Expression(list(tokens))


def _array_action(tokens):
    """Collect array elements into an Array node."""
    return Array(list(tokens))


def _entry_action(tokens):
    """Build a dictionary entry from a name and a value."""
    return Entry(tokens[0], tokens[1])


def _mapping_action(tokens):
    """Collect dictionary entries into a Mapping node."""
    return Mapping(list(tokens))


def _declaration_action(tokens):
    """Build a constant declaration from a name and a value."""
    return Declaration(tokens[0], tokens[1])


def _program_action(tokens):
    """Split parsed tokens into declarations and the root dictionary."""
    return Program(list(tokens[:-1]), tokens[-1])


def _build_expression():
    """Create the grammar element of a postfix constant expression."""
    item = (
        Regex(HEX_PATTERN).set_parse_action(_number_item)
        | Regex(FUNCTION_PATTERN).set_parse_action(_function_item)
        | Regex(NAME_PATTERN).set_parse_action(_name_item)
        | Regex(OPERATOR_PATTERN).set_parse_action(_operator_item)
    )
    body = Suppress("@[") - OneOrMore(item) - Suppress("]")
    return body.set_parse_action(_expression_action)


def build_grammar():
    """Create the grammar of the whole configuration language."""
    value = Forward()
    name = Regex(NAME_PATTERN)
    number = Regex(HEX_PATTERN).set_parse_action(_number_action)
    array = Suppress(Regex(ARRAY_OPEN_PATTERN)) - ZeroOrMore(value)
    array = (array - Suppress(")")).set_parse_action(_array_action)
    entry = name + Suppress("->") - value - Suppress(".")
    entry.set_parse_action(_entry_action)
    mapping = Suppress("{") - ZeroOrMore(entry) - Suppress("}")
    mapping.set_parse_action(_mapping_action)
    value <<= number | array | mapping | _build_expression()
    declaration = name + Suppress(":=") - value - Suppress(";")
    declaration.set_parse_action(_declaration_action)
    program = ZeroOrMore(declaration) + mapping + StringEnd()
    program.set_parse_action(_program_action)
    program.ignore(Regex(COMMENT_PATTERN))
    return program


GRAMMAR = build_grammar()


def parse(text):
    """Parse configuration text into a Program node."""
    try:
        return GRAMMAR.parse_string(text, parse_all=True)[0]
    except ParseBaseException as error:
        message = f"syntax error at line {error.lineno}, "
        message += f"column {error.col}: {error.msg}"
        raise ConfigError(message) from error
