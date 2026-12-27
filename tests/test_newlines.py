import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from envdoctor import read_env, read_types


INPUTS = (".env.example", ".env", "envdoctor.toml")


def newline_layouts():
    yield "LF", {}
    for name in INPUTS:
        yield f"{name} with CRLF", {name: (b"\r\n", True)}
        yield f"{name} without a final newline", {name: (b"\n", False)}
    yield "all with CRLF and no final newline", dict.fromkeys(INPUTS, (b"\r\n", False))


def write_inputs(root, layout, port="8080", port_type="port"):
    files = (
        (b"PORT=", b"REGION="),
        (f"PORT={port}".encode("ascii"), b"REGION=sample-region"),
        (b"[types]", b'REGION="string"', f'PORT="{port_type}"'.encode("ascii")),
    )
    for name, lines in zip(INPUTS, files, strict=True):
        ending, final_newline = layout.get(name, (b"\n", True))
        data = ending.join(lines)
        (root / name).write_bytes(data + ending if final_newline else data)


class NewlineTests(unittest.TestCase):
    def test_readers_accept_newline_variants(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name, layout in newline_layouts():
                with self.subTest(layout=name):
                    write_inputs(root, layout)
                    template = read_env(root / ".env.example")
                    self.assertEqual(template, {"PORT": "", "REGION": ""})
                    self.assertEqual(
                        read_env(root / ".env", required_keys=template),
                        {"PORT": "8080", "REGION": "sample-region"},
                    )
                    self.assertEqual(
                        read_types(root / "envdoctor.toml", template),
                        {"PORT": "port", "REGION": "string"},
                    )

    def test_cli_statuses_and_exit_codes_across_newline_variants(self):
        cases = (
            ("8080", "port", 0, {"PORT": "OK", "REGION": "OK"}),
            ("65536", "port", 1, {"PORT": "expected a port from 1 to 65535", "REGION": "OK"}),
            ("8080", "unknown", 2, None),
        )
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name, layout in newline_layouts():
                for port, port_type, code, statuses in cases:
                    with self.subTest(layout=name, port=port, port_type=port_type):
                        write_inputs(root, layout, port, port_type)
                        result = subprocess.run(
                            ["envdoctor", "check", "--json"], cwd=root,
                            capture_output=True, text=True,
                        )
                        self.assertEqual(result.returncode, code, result.stderr)
                        if statuses is None:
                            self.assertEqual(result.stdout, "")
                            self.assertEqual(
                                result.stderr,
                                "configuration: PORT requires integer, boolean, port or string as its type\n",
                            )
                        else:
                            self.assertEqual(result.stderr, "")
                            self.assertEqual(json.loads(result.stdout), statuses)
