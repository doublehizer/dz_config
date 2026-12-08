"""Minimal TOML serializer for dicts, lists and integers."""


def _inline(value):
    """Render a value in the inline TOML form."""
    if isinstance(value, dict):
        pairs = [f"{key} = {_inline(item)}" for key, item in value.items()]
        return "{ " + ", ".join(pairs) + " }" if pairs else "{}"
    if isinstance(value, list):
        return "[" + ", ".join(_inline(item) for item in value) + "]"
    return str(value)


def _write_table(table, path, lines):
    """Append the lines of a table and of its sub-tables."""
    scalars = [(k, v) for k, v in table.items() if not isinstance(v, dict)]
    children = [(k, v) for k, v in table.items() if isinstance(v, dict)]
    if path and (scalars or not children):
        lines.append("")
        lines.append("[" + ".".join(path) + "]")
    for key, value in scalars:
        lines.append(f"{key} = {_inline(value)}")
    for key, value in children:
        _write_table(value, path + [key], lines)


def dumps(data):
    """Serialize a dictionary into TOML text."""
    lines = []
    _write_table(data, [], lines)
    return "\n".join(lines).strip("\n") + "\n"
