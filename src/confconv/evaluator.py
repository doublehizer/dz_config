"""Evaluation of constants and conversion of the AST into plain data."""

import copy
import operator

from .ast_nodes import (
    KIND_FUNCTION,
    KIND_NAME,
    KIND_NUMBER,
    Array,
    Expression,
    Mapping,
)
from .errors import ConfigError

SORT_CALL = "sort()"
MAX_CALL = "max()"
SINGLE_RESULT = 1

BINARY_OPERATIONS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
}


def _pop(stack, token):
    """Take the top value of the stack or report missing operands."""
    if not stack:
        raise ConfigError(f"not enough operands for '{token}'")
    return stack.pop()


def _require_number(value, token):
    """Return the value if it is a number, otherwise raise ConfigError."""
    if not isinstance(value, int):
        raise ConfigError(f"'{token}' expects a number operand")
    return value


def _require_numbers(value, token):
    """Return the value if it is an array of numbers."""
    if not isinstance(value, list):
        raise ConfigError(f"'{token}' expects an array operand")
    for element in value:
        _require_number(element, token)
    return value


def _apply_binary(symbol, stack):
    """Apply a binary arithmetic operator to the two top numbers."""
    right = _require_number(_pop(stack, symbol), symbol)
    left = _require_number(_pop(stack, symbol), symbol)
    stack.append(BINARY_OPERATIONS[symbol](left, right))


def _apply_sort(stack):
    """Replace the array on top of the stack by its sorted copy."""
    array = _require_numbers(_pop(stack, SORT_CALL), SORT_CALL)
    stack.append(sorted(array))


def _apply_max(stack):
    """Compute the maximum of an array or of two numbers."""
    top = _pop(stack, MAX_CALL)
    if isinstance(top, list):
        numbers = _require_numbers(top, MAX_CALL)
        if not numbers:
            raise ConfigError("'max()' got an empty array")
        stack.append(max(numbers))
        return
    other = _require_number(_pop(stack, MAX_CALL), MAX_CALL)
    stack.append(max(other, _require_number(top, MAX_CALL)))


FUNCTIONS = {SORT_CALL: _apply_sort, MAX_CALL: _apply_max}


class Evaluator:
    """Walks the AST and keeps the table of declared constants."""

    def __init__(self):
        """Create an evaluator with an empty constants table."""
        self.constants = {}

    def run(self, program):
        """Evaluate a program and return the root dictionary."""
        for declaration in program.declarations:
            if declaration.name in self.constants:
                raise ConfigError(f"constant '{declaration.name}' redefined")
            self.constants[declaration.name] = self.value(declaration.value)
        return self.value(program.root)

    def value(self, node):
        """Evaluate any value node into plain Python data."""
        if isinstance(node, Array):
            return [self.value(item) for item in node.items]
        if isinstance(node, Mapping):
            return self._mapping(node)
        if isinstance(node, Expression):
            return self._expression(node)
        return node

    def _mapping(self, node):
        """Evaluate a dictionary node rejecting duplicate keys."""
        result = {}
        for entry in node.entries:
            if entry.key in result:
                raise ConfigError(f"duplicate key '{entry.key}'")
            result[entry.key] = self.value(entry.value)
        return result

    def _expression(self, node):
        """Evaluate a postfix expression using a stack."""
        stack = []
        for item in node.items:
            self._apply(item, stack)
        if len(stack) != SINGLE_RESULT:
            raise ConfigError("expression must leave exactly one value")
        return stack[-1]

    def _apply(self, item, stack):
        """Execute a single expression item on the stack."""
        if item.kind == KIND_NUMBER:
            stack.append(item.value)
        elif item.kind == KIND_NAME:
            stack.append(self._lookup(item.value))
        elif item.kind == KIND_FUNCTION:
            FUNCTIONS[item.value](stack)
        else:
            _apply_binary(item.value, stack)

    def _lookup(self, name):
        """Return a copy of the value of a declared constant."""
        if name not in self.constants:
            raise ConfigError(f"undefined constant '{name}'")
        return copy.deepcopy(self.constants[name])


def evaluate(program):
    """Evaluate a parsed program into nested dicts, lists and ints."""
    return Evaluator().run(program)
