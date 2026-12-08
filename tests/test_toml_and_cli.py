"""Tests of the TOML output, examples and the command line interface."""

import io
import tempfile
import tomllib
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from confconv.cli import EXIT_FAILURE, EXIT_OK, main
from confconv.converter import convert
from confconv.toml_writer import dumps

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"


def run_cli(args):
    """Run the CLI, returning exit code, stdout and stderr."""
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(args)
    return code, out.getvalue(), err.getvalue()


class WriterTests(unittest.TestCase):
    """Serialization of nested data into TOML."""

    def test_scalars(self):
        self.assertEqual(dumps({"a": 1, "b": -2}), "a = 1\nb = -2\n")

    def test_nested_table(self):
        text = dumps({"t": {"a": 1, "u": {"b": 2}}})
        self.assertEqual(tomllib.loads(text), {"t": {"a": 1, "u": {"b": 2}}})

    def test_table_without_scalars_has_no_header(self):
        self.assertEqual(dumps({"t": {"u": {"b": 2}}}), "[t.u]\nb = 2\n")

    def test_empty_table(self):
        self.assertEqual(tomllib.loads(dumps({"t": {}})), {"t": {}})

    def test_array_of_inline_tables(self):
        data = {"a": [1, [2], {"k": 3}, {}]}
        self.assertEqual(tomllib.loads(dumps(data)), data)

    def test_convert_round_trip(self):
        text = "x := 0x2;\n{ a -> { b -> @[x x *]. }. c -> (list @[x]). }"
        expected = {"a": {"b": 4}, "c": [2]}
        self.assertEqual(tomllib.loads(convert(text)), expected)


class ExampleTests(unittest.TestCase):
    """The shipped examples must convert into valid TOML."""

    def test_server_example(self):
        text = (EXAMPLES / "server.conf").read_text(encoding="utf-8")
        data = tomllib.loads(convert(text))
        self.assertEqual(data["service"]["http_port"], 8001)
        self.assertEqual(data["retries"]["delays"], [5, 10, 30])
        self.assertEqual(data["replicas"], [1, 3, 3])

    def test_game_example(self):
        text = (EXAMPLES / "game.conf").read_text(encoding="utf-8")
        data = tomllib.loads(convert(text))
        self.assertEqual(data["hero"]["damage"], 13)
        self.assertEqual(data["boss"]["loot"], [{"gold": 255}, {"gold": 510}])
        self.assertEqual(data["level_table"], [[100, 200], [300, 400]])


class CliTests(unittest.TestCase):
    """Behaviour of the command line interface."""

    def test_success_writes_toml_to_stdout(self):
        path = EXAMPLES / "server.conf"
        code, out, err = run_cli(["--input", str(path)])
        self.assertEqual(code, EXIT_OK)
        self.assertEqual(err, "")
        self.assertIn("http_port = 8001", out)

    def test_syntax_error_reported_on_stderr(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.conf"
            path.write_text("{ a -> }", encoding="utf-8")
            code, out, err = run_cli(["-i", str(path)])
        self.assertEqual(code, EXIT_FAILURE)
        self.assertEqual(out, "")
        self.assertIn("syntax error", err)

    def test_missing_file(self):
        code, _, err = run_cli(["-i", str(ROOT / "no_such_file.conf")])
        self.assertEqual(code, EXIT_FAILURE)
        self.assertIn("error", err)

    def test_input_option_is_required(self):
        with self.assertRaises(SystemExit):
            with redirect_stderr(io.StringIO()):
                main([])


if __name__ == "__main__":
    unittest.main()
