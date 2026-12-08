"""Tests of the syntax: comments, numbers, arrays, dictionaries."""

import unittest

from confconv.ast_nodes import Array, Mapping
from confconv.errors import ConfigError
from confconv.evaluator import evaluate
from confconv.parser import parse


def run(text):
    """Parse and evaluate text, returning plain Python data."""
    return evaluate(parse(text))


class CommentTests(unittest.TestCase):
    """Single-line comments start with a double quote."""

    def test_comment_line(self):
        self.assertEqual(run('" just a comment\n{}'), {})

    def test_comment_after_code(self):
        text = '{ a -> 0x1. " trailing\n b -> 0x2. }'
        self.assertEqual(run(text), {"a": 1, "b": 2})

    def test_comment_between_declarations(self):
        text = 'x := 0x1; " one\n" two\ny := 0x2;\n{ s -> @[x y +]. }'
        self.assertEqual(run(text), {"s": 3})


class NumberTests(unittest.TestCase):
    """Numbers are hexadecimal literals."""

    def test_lowercase_prefix(self):
        self.assertEqual(run("{ a -> 0xff. }"), {"a": 255})

    def test_uppercase_prefix_and_digits(self):
        self.assertEqual(run("{ a -> 0XAB. }"), {"a": 171})

    def test_decimal_is_rejected(self):
        with self.assertRaises(ConfigError):
            parse("{ a -> 10. }")

    def test_garbage_after_number_is_rejected(self):
        with self.assertRaises(ConfigError):
            parse("{ a -> 0x1g. }")


class ArrayTests(unittest.TestCase):
    """Arrays look like ``(list v1 v2 ...)``."""

    def test_simple_array(self):
        self.assertEqual(run("{ a -> (list 0x1 0x2 0x3). }"),
                         {"a": [1, 2, 3]})

    def test_empty_array(self):
        self.assertEqual(run("{ a -> (list). }"), {"a": []})
        self.assertEqual(run("{ a -> (list ). }"), {"a": []})

    def test_nested_arrays(self):
        text = "{ a -> (list (list 0x1) (list 0x2 0x3)). }"
        self.assertEqual(run(text), {"a": [[1], [2, 3]]})

    def test_array_of_dictionaries(self):
        text = "{ a -> (list { k -> 0x1. } { k -> 0x2. }). }"
        self.assertEqual(run(text), {"a": [{"k": 1}, {"k": 2}]})

    def test_array_node_type(self):
        program = parse("{ a -> (list 0x1). }")
        self.assertIsInstance(program.root.entries[0].value, Array)

    def test_missing_closing_bracket(self):
        with self.assertRaises(ConfigError):
            parse("{ a -> (list 0x1. }")

    def test_list_keyword_is_required(self):
        with self.assertRaises(ConfigError):
            parse("{ a -> (0x1 0x2). }")


class DictionaryTests(unittest.TestCase):
    """Dictionaries look like ``{ name -> value. ... }``."""

    def test_empty_dictionary(self):
        self.assertEqual(run("{}"), {})

    def test_several_entries(self):
        text = "{ a -> 0x1. b_2 -> 0x2. }"
        self.assertEqual(run(text), {"a": 1, "b_2": 2})

    def test_nested_dictionaries(self):
        text = "{ a -> { b -> { c -> 0x7. }. }. }"
        self.assertEqual(run(text), {"a": {"b": {"c": 7}}})

    def test_dictionary_with_array_value(self):
        text = "{ a -> { b -> (list 0x1 { c -> 0x2. }). }. }"
        self.assertEqual(run(text), {"a": {"b": [1, {"c": 2}]}})

    def test_mapping_node_type(self):
        self.assertIsInstance(parse("{}").root, Mapping)

    def test_missing_period(self):
        with self.assertRaises(ConfigError):
            parse("{ a -> 0x1 }")

    def test_wrong_arrow(self):
        with self.assertRaises(ConfigError):
            parse("{ a => 0x1. }")

    def test_uppercase_name_is_rejected(self):
        with self.assertRaises(ConfigError):
            parse("{ Abc -> 0x1. }")

    def test_name_cannot_start_with_digit(self):
        with self.assertRaises(ConfigError):
            parse("{ 1a -> 0x1. }")

    def test_duplicate_key(self):
        with self.assertRaises(ConfigError):
            run("{ a -> 0x1. a -> 0x2. }")


class ProgramStructureTests(unittest.TestCase):
    """Declarations followed by exactly one root dictionary."""

    def test_missing_root_dictionary(self):
        with self.assertRaises(ConfigError):
            parse("a := 0x1;")

    def test_text_after_root_dictionary(self):
        with self.assertRaises(ConfigError):
            parse("{} {}")

    def test_error_message_has_position(self):
        with self.assertRaises(ConfigError) as context:
            parse("{\n a -> 0x1\n}")
        self.assertIn("line 3", str(context.exception))


if __name__ == "__main__":
    unittest.main()
