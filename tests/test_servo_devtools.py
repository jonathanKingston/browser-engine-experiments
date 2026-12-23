import json
from pathlib import Path
import socket
import sys
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_devtools import FEATURES, SAVED, SCRIPT, Connection, Failed, counts, line, table, works
from servo_score import PINS


def packet(value):
    raw = json.dumps(value).encode()
    return b"%d:%b" % (len(raw), raw)


class ConnectionTests(unittest.TestCase):
    def setUp(self):
        self.listener = socket.create_server(("127.0.0.1", 0))
        self.addCleanup(self.listener.close)

    def serve(self, *answers):
        """Send each answer after one request. An answer holds raw bytes."""
        def run():
            stream, _ = self.listener.accept()
            with stream:
                for answer in answers:
                    stream.recv(4096)
                    stream.sendall(answer)
                stream.recv(4096)
        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        connection = Connection(self.listener.getsockname()[1])
        self.addCleanup(connection.close)
        return connection

    def test_passes_over_events_and_other_actors(self):
        connection = self.serve(packet({"from": "thread", "type": "paused"}) + packet({"from": "other"}) +
                                packet({"from": "thread", "type": "block", "text": "\u00e9"}))
        self.assertEqual(connection.ask("thread", "getEnvironment")["text"], "\u00e9")
        self.assertEqual(len(connection.packets), 3)

    def test_reports_an_error_answer(self):
        connection = self.serve(packet({"from": "walker", "error": "unrecognizedPacketType"}))
        with self.assertRaisesRegex(Failed, "removeNode: unrecognizedPacketType"):
            connection.ask("walker", "removeNode")

    def test_reports_silence_and_a_closed_connection(self):
        connection = self.serve(b"")
        with self.assertRaisesRegex(Failed, "no pause"):
            connection.wait(lambda p: p, "pause", timeout=0.05)
        connection.stream.shutdown(socket.SHUT_RDWR)
        with self.assertRaisesRegex(Failed, "closed"):
            connection.wait(lambda p: p, "pause")


class ResultTests(unittest.TestCase):
    def test_counts_features_that_work_in_most_runs(self):
        result = {"Console": {"a": ["", "", ""], "b": ["", "no result", ""]}, "Storage": {"c": ["refused"] * 3}}
        self.assertFalse(works(["", "no result"]))
        self.assertEqual(counts(result), {"Console": [2, 2], "Storage": [0, 1], "All": [2, 3]})
        text = table({"base": result})
        self.assertIn("| All | 2 of 3 |", text)
        self.assertIn("| Console: b | no result (2 of 3 runs) |", text)
        self.assertNotIn("Console: a", text)

    def test_breakpoint_lines_are_unique(self):
        for text in ("doubled = value", "return doubled", "result = inner", "finished += 1", "throw new", "debugger;"):
            self.assertEqual(SCRIPT.count(text), 1, text)
        self.assertEqual(line("doubled = value"), 5)

    def test_saved_result_covers_every_feature(self):
        saved = json.loads(SAVED.read_text())
        names = [(panel, name) for panel, name, _ in FEATURES]
        self.assertEqual(len(set(names)), len(names))
        for browser, result in saved["browsers"].items():
            self.assertEqual([(p, n) for p, features in result.items() for n in features], names, browser)
            for features in result.values():
                for reasons in features.values():
                    self.assertEqual(len(reasons), saved["repeat"])
        stages = {"base", *(stage["name"] for stage in PINS["patches"])}
        self.assertLessEqual(set(saved["browsers"]) - {"firefox"}, stages)
        self.assertEqual(counts(saved["browsers"]["firefox"])["All"], [len(names)] * 2)


if __name__ == "__main__":
    unittest.main()
