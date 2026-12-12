"""Keep portable mutation controls tied to the exact mathematical failures."""
import json
from subprocess import CompletedProcess
import unittest
from unittest.mock import patch

import check_analysis_graph as graph


class PortableControls(unittest.TestCase):
    def test_requires_both_replayers_and_the_expected_failure(self):
        for expected in (graph.FACTOR_ERROR, graph.TARGET_ERROR):
            reason, code, message = expected
            diagnostic = f"proof-v1 replay failed: {reason}\r\n".encode()
            verdict = dict(status="rejected", phase="replay", code=code, message=message)
            output = json.dumps(verdict).encode()
            python = CompletedProcess(graph.PY, 1, b"", diagnostic)
            node = CompletedProcess(graph.NODE, 1, output, b"")
            with patch.object(graph, "invoke", side_effect=[python, node]):
                graph.require_rejection("proof", "goal", expected)
            for bad in (CompletedProcess(graph.PY, 1, b"", b""),
                        CompletedProcess(graph.PY, 1, b"", b"Traceback\n" + diagnostic),
                        CompletedProcess(graph.PY, 1, b"", b"proof-v1 replay failed: capacity\n"),
                        CompletedProcess(graph.PY, 2, b"", diagnostic),
                        CompletedProcess(graph.PY, 1, b"unexpected", diagnostic)):
                with self.subTest(bad=bad), patch.object(graph, "invoke", side_effect=[bad, node]):
                    with self.assertRaises(ValueError):
                        graph.require_rejection("proof", "goal", expected)
            for bad in (CompletedProcess(graph.NODE, 1, b"", b""),
                        CompletedProcess(graph.NODE, 1, output, b"Traceback\n"),
                        CompletedProcess(graph.NODE, 2, output, b""),
                        *(CompletedProcess(graph.NODE, 1, json.dumps(dict(verdict, **change)).encode(), b"")
                          for change in (dict(status="open"), dict(code="RESOURCE_LIMIT"),
                                         dict(phase="parse"), dict(message="unrelated")))):
                with self.subTest(bad=bad), patch.object(graph, "invoke", side_effect=[python, bad]):
                    with self.assertRaises(ValueError):
                        graph.require_rejection("proof", "goal", expected)


if __name__ == "__main__":
    unittest.main()
