from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import servo_resolve_chat
from servo_resolve_chat import (
    apply_edits, background, chat, conflict, fix, note, only_model, resolve, resolve_conflicts,
)

SCRIPT = Path(servo_resolve_chat.__file__)
BASE = "".join(f"line {number}\n" for number in range(1, 121))
CLASH = (BASE.replace("line 60\n", "<<<<<<< ours\nupstream(60, mode)\n=======\nstage(60)\n"
                                    ">>>>>>> theirs\n")
         .replace("line 100\n", "<<<<<<< ours\nupstream(100)\n=======\nstage(100)\n"
                                ">>>>>>> theirs\n"))
PINNED = ("diff --git a/layout.rs b/layout.rs\n--- a/layout.rs\n+++ b/layout.rs\n@@ -60 +60 @@\n"
          "-line 60\n+stage(60)\n"
          "diff --git a/other.rs b/other.rs\n--- a/other.rs\n+++ b/other.rs\n@@ -1 +1 @@\n-a\n+b\n")
UPSTREAM = ("diff --git a/servo/layout.rs b/servo/layout.rs\n--- a/servo/layout.rs\n"
            "+++ b/servo/layout.rs\n@@ -60 +60 @@\n-line 60\n+upstream(60, mode)\n")
# Passes once the stage calls its function with upstream's new argument.
CHECK = ("#!/bin/sh\ngrep -q 'stage(60, mode)' servo/layout.rs && exit 0\n"
         "echo 'error[E0061]: this function takes 2 arguments'\necho '  --> layout.rs:60:5'\n"
         "exit 101\n")


def edit(find, replace, path="servo/layout.rs"):
    return f"FILE: {path}\nFIND:\n```rust\n{find}\n```\nREPLACE:\n```rust\n{replace}\n```\n"


class Model:
    """Answer each message with the next scripted reply, and keep what was asked."""

    def __init__(self, *replies):
        self.replies, self.asked = list(replies), []

    def __call__(self, text):
        self.asked.append(text)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


class ChatTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.checkout = Path(directory.name).resolve()
        self.servo = self.checkout / "servo"
        self.servo.mkdir()
        self.file = self.servo / "layout.rs"
        self.file.write_text(BASE)
        (self.servo / "other.rs").write_text("a\n")
        for arguments in (["init", "-q"], ["add", "."],
                          ["-c", "user.name=t", "-c", "user.email=t@example.test", "commit", "-qm",
                           "base"]):
            subprocess.run(["git", *arguments], cwd=self.servo, check=True)
        self.file.write_text(CLASH)
        (self.checkout / "pinned").mkdir()
        (self.checkout / "pinned/0005-stage.patch").write_text(PINNED)
        (self.checkout / "upstream.diff").write_text(UPSTREAM)

    def say(self, *words, **options):
        pass

    def test_each_conflict_is_shown_alone_and_replaced_by_the_answer(self):
        self.assertEqual(conflict(CLASH.split("\n")), (59, 63))
        self.assertIsNone(conflict(BASE.split("\n")))
        with self.assertRaisesRegex(ValueError, "no end"):
            conflict(["<<<<<<< ours", "a", "======="])
        model = Model("```rust\nstage(60)\n```\nKept the stage's call.",
                      "Here it is:\n```\nstage(100)\nextra\n```")
        reasons = resolve_conflicts(self.checkout, "BRIEF", model, self.say)
        self.assertEqual(self.file.read_text(),
                         BASE.replace("line 60\n", "stage(60)\n")
                         .replace("line 100\n", "stage(100)\nextra\n"))
        self.assertEqual(reasons, ["`servo/layout.rs`, line 60: Kept the stage's call.",
                                   "`servo/layout.rs`, line 100: no reason given"])
        first = model.asked[0]
        self.assertTrue(first.startswith("BRIEF\n---\nYou cannot run commands"))
        # Both histories of this file, and of no other.
        self.assertIn("+stage(60)", first)
        self.assertIn("+upstream(60, mode)", first)
        self.assertNotIn("other.rs", first)
        # The lines around the conflict, and no further.
        self.assertIn("line 20\n", first)
        self.assertNotIn("line 19\n", first)
        self.assertIn("line 96\n", first)
        self.assertNotIn("upstream(100)", first)
        self.assertEqual(background(self.checkout, "stylo/absent.rs").count("Nothing."), 2)

    def test_an_answer_without_code_or_with_markers_stops_the_run(self):
        with self.assertRaisesRegex(ValueError, "sent no code"):
            resolve_conflicts(self.checkout, "", Model("I would keep the stage's side."), self.say)
        with self.assertRaisesRegex(ValueError, "sent conflict markers back"):
            resolve_conflicts(self.checkout, "", Model("```\n<<<<<<< ours\na\n```"), self.say)
        self.assertEqual(self.file.read_text(), CLASH)

    def test_edits_apply_only_to_the_stage_files_and_only_where_they_match_once(self):
        self.file.write_text(BASE.replace("line 60\n", "stage(60)\n"))
        (self.checkout / "secret").write_text("line 1\n")
        reply = (edit("stage(60)", "stage(60, mode)") + "\n" +
                 edit("line 7", "seven") +                     # line 7, 70 to 79
                 edit("line 1", "x", "secret") +
                 edit("line 1", "x", "servo/../secret") +
                 edit("a", "b", "servo/other.rs") +
                 edit("line 120", "=======") +
                 "FILE: `servo/layout.rs`\n\nFIND:\n```\nline 119\n```\n\nREPLACE:\n```\n```\n")
        applied, refused = apply_edits(self.checkout, reply, ["servo/layout.rs"])
        self.assertEqual(applied, 2)
        self.assertEqual(refused, [
            "The FIND text for `servo/layout.rs` starting `line 7` appears 11 times, not once.",
            "`secret` is not a file of this stage.",
            "`servo/../secret` is not a file of this stage.",
            "`servo/other.rs` is not a file of this stage.",
            "The REPLACE text for `servo/layout.rs` has conflict markers."])
        self.assertEqual(self.file.read_text(), BASE.replace("line 60\n", "stage(60, mode)\n")
                         .replace("line 119\n", "\n"))
        self.assertEqual((self.checkout / "secret").read_text(), "line 1\n")

    def test_type_check_failures_go_back_until_it_passes_or_the_rounds_end(self):
        (self.checkout / "check").write_text(CHECK)
        (self.checkout / "check").chmod(0o755)
        model = Model("```\nstage(60)\n```\nStage side.", "```\nstage(100)\n```\nStage side.",
                      edit("stage(61)", "stage(61, mode)") + "Added the mode.",
                      edit("stage(60)", "stage(60, mode)") + "Added the mode.")
        reasons, problem = resolve(self.checkout, "BRIEF", model, 5, self.say)
        self.assertEqual(problem, "")
        self.assertEqual(reasons[2:], ["Fix 1: Added the mode.", "Fix 2: Added the mode."])
        self.assertIn("stage(60, mode)\n", self.file.read_text())
        asked = model.asked[2]
        self.assertIn("error[E0061]: this function takes 2 arguments", asked)
        # The place the compiler names, the stage as it stands, and both histories of the file.
        self.assertIn("`servo/layout.rs` from line 40:", asked)
        self.assertIn("+++ b/servo/layout.rs", asked)
        self.assertIn("+upstream(60, mode)", asked)
        self.assertNotIn("could not be applied", asked)
        self.assertIn("* The FIND text for `servo/layout.rs` starting `stage(61)` appears 0 times, "
                      "not once.", model.asked[3])
        # The rounds end with the failure still there.
        self.file.write_text(CLASH)
        model = Model("```\nstage(60)\n```", "```\nstage(100)\n```", "No edit.", "No edit.")
        reasons, problem = resolve(self.checkout, "BRIEF", model, 2, self.say)
        self.assertIn("error[E0061]", problem)
        self.assertEqual(len(model.asked), 4)

    def test_without_a_type_check_only_the_last_attempt_failures_are_fixed(self):
        model = Model("```\nstage(60)\n```", "```\nstage(100)\n```")
        self.assertEqual(resolve(self.checkout, "BRIEF", model, 5, self.say)[1], None)
        brief = "BRIEF\n## The last attempt failed\n\nRust formatting differs in layout.rs.\n"
        model = Model(edit("stage(100)", "stage( 100 )") + "Reformatted.")
        reasons, problem = resolve(self.checkout, brief, model, 5, self.say)
        self.assertEqual((reasons, problem), (["Fix 1: Reformatted."], ""))
        self.assertIn("```\nRust formatting differs in layout.rs.\n```", model.asked[0])
        self.assertIn("stage( 100 )\n", self.file.read_text())

    def test_note_gives_the_summary_and_each_step(self):
        self.file.write_text(BASE.replace("line 60\n", "stage(60, mode)\n"))
        model = Model("Upstream added a mode.\nThe stage passes it.  Recheck vertical text.")
        note(self.checkout, "BRIEF", model, ["`servo/layout.rs`, line 60: Stage side."], "")
        self.assertEqual((self.checkout / "note.md").read_text(), (
            "Upstream added a mode. The stage passes it. Recheck vertical text.\n\n"
            "Resolved by a model that was shown each conflict and each compiler message in turn. "
            "It reported:\n\n* `servo/layout.rs`, line 60: Stage side.\n"))
        self.assertIn("+stage(60, mode)", model.asked[0])
        note(self.checkout, "BRIEF", Model(OSError("gone")), ["Fix 1: x"], "error")
        written = (self.checkout / "note.md").read_text()
        self.assertTrue(written.startswith("Resolved by a model"))
        self.assertTrue(written.endswith("The type check still fails after the last round.\n"))

    def test_command_asks_an_openai_style_server_and_reports_one_it_cannot_use(self):
        replies = ["```\nstage(60)\n```\nStage side.", "```\nstage(100)\n```\nStage side.", None]
        models, seen = [{"id": "glimmer"}], []

        class Handler(BaseHTTPRequestHandler):
            def send(self, body):
                data = json.dumps(body).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                self.send({"data": models})

            def do_POST(self):
                seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.send({"choices": [{"message": {"content": replies.pop(0),
                                                    "reasoning_content": "thinking"}}]})

            def log_message(self, *arguments):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        url = f"http://127.0.0.1:{server.server_port}"
        self.assertEqual(only_model(url + "/"), "glimmer")
        result = subprocess.run([sys.executable, str(SCRIPT), "--url", url], cwd=self.checkout,
                                input="BRIEF", capture_output=True, text=True)
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertEqual(result.stdout, "Resolved a conflict in servo/layout.rs at line 60\n"
                                        "Resolved a conflict in servo/layout.rs at line 100\n")
        self.assertIn("stage(100)\n", self.file.read_text())
        # The note's summary came back empty, so the note starts with the steps.
        self.assertTrue((self.checkout / "note.md").read_text().startswith("Resolved by"))
        self.assertEqual({(body["model"], body["temperature"], body["max_tokens"], body["stream"])
                          for body in seen}, {("glimmer", 0, 16000, False)})
        replies.append("answer")
        self.assertEqual(chat(url, "named", "question", 1, 50), "answer")
        self.assertEqual(seen[-1]["messages"], [{"role": "user", "content": "question"}])
        # Two models need a name, and a server that is gone ends the command with a status.
        models.append({"id": "other"})
        with self.assertRaisesRegex(ValueError, "offers 2 models"):
            only_model(url)
        self.file.write_text(CLASH)
        result = subprocess.run([sys.executable, str(SCRIPT), "--url", url], cwd=self.checkout,
                                input="BRIEF", capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("The server offers 2 models. Name one with --model.", result.stderr)
        self.assertEqual(self.file.read_text(), CLASH)

    def test_fix_reports_what_was_wrong(self):
        self.file.write_text(BASE.replace("line 60\n", "stage(60)\n"))
        model = Model(edit("stage(60)", "stage(60, mode)") + "The call lacked the mode.")
        self.assertEqual(fix(self.checkout, "BRIEF", model, "error at layout.rs"),
                         (1, [], "The call lacked the mode."))


if __name__ == "__main__":
    unittest.main()
