"""Tests of constant declarations and postfix expressions."""

import unittest

from confconv.errors import ConfigError
from confconv.evaluator import evaluate
from confconv.parser import parse


def run(text):
    """Parse and evaluate text, returning plain Python data."""
    return evaluate(parse(text))


class DeclarationTests(unittest.TestCase):
    """Declarations look like ``name := value;``."""

    def test_number_constant(self):
        self.assertEqual(run("n := 0x5;\n{ a -> @[n]. }"), {"a": 5})

    def test_array_constant(self):
        text = "arr := (list 0x1 0x2);\n{ a -> @[arr]. }"
        self.assertEqual(run(text), {"a": [1, 2]})

    def test_dictionary_constant(self):
        text = "d := { k -> 0x9. };\n{ a -> @[d]. }"
        self.assertEqual(run(text), {"a": {"k": 9}})

    def test_constant_uses_earlier_constant(self):
        text = "a := 0x2;\nb := @[a a *];\n{ r -> @[b]. }"
        self.assertEqual(run(text), {"r": 4})

    def test_undefined_constant(self):
        with self.assertRaises(ConfigError):
            run("{ a -> @[missing]. }")

    def test_use_before_declaration(self):
        with self.assertRaises(ConfigError):
            run("a := @[b];\nb := 0x1;\n{}")

    def test_redefinition(self):
        with self.assertRaises(ConfigError):
            run("a := 0x1;\na := 0x2;\n{}")

    def test_missing_semicolon(self):
        with self.assertRaises(ConfigError):
            parse("a := 0x1\n{}")

    def test_wrong_assignment_token(self):
        with self.assertRaises(ConfigError):
            parse("a = 0x1;\n{}")


class ArithmeticTests(unittest.TestCase):
    """Addition, subtraction and multiplication in postfix form."""

    def test_addition(self):
        self.assertEqual(run("{ a -> @[0x1 0x2 +]. }"), {"a": 3})

    def test_subtraction_order(self):
        self.assertEqual(run("{ a -> @[0x9 0x4 -]. }"), {"a": 5})

    def test_negative_result(self):
        self.assertEqual(run("{ a -> @[0x1 0x4 -]. }"), {"a": -3})

    def test_multiplication(self):
        self.assertEqual(run("{ a -> @[0x3 0x4 *]. }"), {"a": 12})

    def test_chained_expression(self):
        text = "{ a -> @[0x2 0x3 + 0x4 *]. }"
        self.assertEqual(run(text), {"a": 20})

    def test_constant_in_expression(self):
        text = "x := 0xA;\n{ a -> @[x 0x1 +]. }"
        self.assertEqual(run(text), {"a": 11})

    def test_expression_inside_array(self):
        text = "{ a -> (list @[0x1 0x1 +] 0x5). }"
        self.assertEqual(run(text), {"a": [2, 5]})

    def test_expression_inside_nested_dictionary(self):
        text = "{ a -> { b -> @[0x2 0x2 *]. }. }"
        self.assertEqual(run(text), {"a": {"b": 4}})

    def test_not_enough_operands(self):
        with self.assertRaises(ConfigError):
            run("{ a -> @[0x1 +]. }")

    def test_leftover_operands(self):
        with self.assertRaises(ConfigError):
            run("{ a -> @[0x1 0x2]. }")

    def test_empty_expression(self):
        with self.assertRaises(ConfigError):
            parse("{ a -> @[]. }")

    def test_arithmetic_on_array(self):
        with self.assertRaises(ConfigError):
            run("x := (list 0x1);\n{ a -> @[x 0x1 +]. }")


class FunctionTests(unittest.TestCase):
    """The functions sort() and max()."""

    def test_sort_array(self):
        text = "x := (list 0x3 0x1 0x2);\n{ a -> @[x sort()]. }"
        self.assertEqual(run(text), {"a": [1, 2, 3]})

    def test_sort_does_not_change_constant(self):
        text = "x := (list 0x2 0x1);\n{ a -> @[x sort()]. b -> @[x]. }"
        self.assertEqual(run(text), {"a": [1, 2], "b": [2, 1]})

    def test_sort_empty_array(self):
        text = "x := (list);\n{ a -> @[x sort()]. }"
        self.assertEqual(run(text), {"a": []})

    def test_sort_requires_array(self):
        with self.assertRaises(ConfigError):
            run("{ a -> @[0x1 sort()]. }")

    def test_sort_requires_numbers_inside(self):
        text = "x := (list (list 0x1));\n{ a -> @[x sort()]. }"
        with self.assertRaises(ConfigError):
            run(text)

    def test_max_of_array(self):
        text = "x := (list 0x3 0x9 0x2);\n{ a -> @[x max()]. }"
        self.assertEqual(run(text), {"a": 9})

    def test_max_of_two_numbers(self):
        self.assertEqual(run("{ a -> @[0x3 0x8 max()]. }"), {"a": 8})

    def test_max_of_empty_array(self):
        with self.assertRaises(ConfigError):
            run("x := (list);\n{ a -> @[x max()]. }")

    def test_max_without_operands(self):
        with self.assertRaises(ConfigError):
            run("{ a -> @[max()]. }")

    def test_max_with_single_number(self):
        with self.assertRaises(ConfigError):
            run("{ a -> @[0x1 max()]. }")

    def test_functions_combined_with_operators(self):
        text = "x := (list 0x3 0x1);\n{ a -> @[x max() 0x2 *]. }"
        self.assertEqual(run(text), {"a": 6})

    def test_function_name_without_parentheses(self):
        with self.assertRaises(ConfigError):
            run("x := (list 0x1);\n{ a -> @[x sort]. }")


if __name__ == "__main__":
    unittest.main()
