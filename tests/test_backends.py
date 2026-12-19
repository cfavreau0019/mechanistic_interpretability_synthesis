"""Offline tests for the LLM backends' request construction (no network, no CLI run)."""
import json
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import FAKE_PDF, temp_repo
from workflows.common import llm as L

SCHEMA = L.obj({"ok": L.BOOL})


def fake_run(reply: dict, seen: list):
    def run(cmd, input, cwd, **kw):
        seen.append({"cmd": cmd, "input": input, "files": sorted(p.name for p in Path(cwd).iterdir())})
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(reply), stderr="")
    return run


class ClaudeCodeLLMTests(unittest.TestCase):
    def setUp(self):
        self.llm = L.ClaudeCodeLLM(executable="claude")
        self.ok = {"type": "result", "subtype": "success", "is_error": False, "structured_output": {"ok": True},
                   "usage": {}, "total_cost_usd": 0.01, "num_turns": 1}

    def test_text_call_has_no_tools_and_isolation_flags(self):
        seen = []
        with mock.patch.object(L.subprocess, "run", fake_run(self.ok, seen)):
            self.assertEqual(self.llm.json("t", "sys", L.source("s", "data"), SCHEMA, effort="low"), {"ok": True})
        cmd = seen[0]["cmd"]
        self.assertEqual(cmd[cmd.index("--tools") + 1], "")
        for flag in ("--restricted", "--strict-mcp-config", "--no-session-persistence", "--json-schema"):
            self.assertIn(flag, cmd)
        self.assertNotIn("--allowedTools", cmd)
        self.assertIn(L.DATA_NOT_INSTRUCTIONS, cmd[cmd.index("--system-prompt") + 1])
        self.assertIn('<source id="s">', seen[0]["input"])

    def test_pdf_call_copies_file_and_allows_only_read(self):
        pdf = temp_repo().root / "p.pdf"
        pdf.write_bytes(FAKE_PDF)
        seen = []
        with mock.patch.object(L.subprocess, "run", fake_run(self.ok, seen)):
            self.llm.json("t", "sys", [L.text_block("Paper:"), L.pdf_block(pdf, "T")], SCHEMA)
        cmd = seen[0]["cmd"]
        self.assertEqual(cmd[cmd.index("--tools") + 1], "Read")
        self.assertEqual(seen[0]["files"], ["document1.pdf"])
        self.assertIn('file="document1.pdf"', seen[0]["input"])

    def test_errors_raise(self):
        for reply in ({**self.ok, "is_error": True, "subtype": "error_during_execution", "result": "usage limit"},
                      {**self.ok, "structured_output": None}):
            with mock.patch.object(L.subprocess, "run", fake_run(reply, [])), self.assertRaises(L.LLMError):
                self.llm.json("t", "sys", "x", SCHEMA)


class ApiBlockTests(unittest.TestCase):
    def test_pdf_reference_becomes_base64_document(self):
        pdf = temp_repo().root / "p.pdf"
        pdf.write_bytes(FAKE_PDF)
        block = L._api_block(L.pdf_block(pdf, "T"))
        self.assertEqual((block["type"], block["source"]["media_type"], block["title"]), ("document", "application/pdf", "T"))
        self.assertNotIn("_path", block)


if __name__ == "__main__":
    unittest.main()
