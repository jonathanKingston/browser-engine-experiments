from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_borrows as borrows

SOURCE = """
struct Element {
    id: DomRefCell<Option<String>>,
    /// Sent to the embedder.
    #[no_trace]
    sender: RefCell<Option<Sender>>,
    list: DomRefCell<Vec<Dom<Node>>>,
}

impl Element {
    fn update(&self, cx: &mut JSContext) {}
    fn make(&self, cx: &mut js::context::JSContext) -> Dom<Node> {}
    fn root(&self, cx: &JSContext) {}

    fn method(&self, cx: &mut JSContext) {
        %s
    }
}
"""


def scan(body, **options):
    return borrows.scan({"a.rs": SOURCE % body}, **options)


class BorrowTests(unittest.TestCase):
    def test_guard_in_an_if_let_lasts_for_the_body(self):
        [hit] = scan("if let Some(id) = self.id.borrow_mut().take() {\n self.update(cx);\n }")
        self.assertEqual((hit.shape, hit.cell, hit.callee, hit.sure), ("block", "traced", "update", True))
        self.assertEqual((hit.line, hit.at), (16, 17))
        # Taking the value in its own statement drops the guard first, and so does a plain condition.
        self.assertEqual(scan("let id = self.id.borrow_mut().take();\n if let Some(id) = id { self.update(cx); }"), [])
        self.assertEqual(scan("if self.id.borrow_mut().is_none() { self.update(cx); }"), [])

    def test_guard_lasts_while_arguments_are_evaluated(self):
        [hit] = scan("self.list.borrow_mut().push(self.make(cx));")
        self.assertEqual((hit.shape, hit.callee), ("argument", "make"))
        self.assertEqual(scan("*self.id.borrow_mut() = Some(self.make(cx).name());"), [])

    def test_bound_guard_lasts_until_it_is_dropped(self):
        steps = "let mut id = self.id.borrow_mut();\n id.take();\n %s self.update(cx);"
        [hit] = scan(steps % "")
        self.assertEqual((hit.shape, hit.callee), ("binding", "update"))
        self.assertEqual(scan(steps % "drop(id);"), [])

    def test_other_contexts_are_not_hits(self):
        # A task has its own context, rooting takes a shared one, and the rest is not code.
        self.assertEqual(scan("""if let Some(id) = self.id.borrow_mut().take() {
            queue(task!(update: move |cx| { this.update(cx); }));
            self.root(cx);
            // self.update(cx) would collect here.
            warn!("{ update(cx)");
        }"""), [])

    def test_field_marked_no_trace_is_untraced(self):
        [hit] = scan("if let Some(sender) = self.sender.borrow_mut().take() { self.update(cx); }")
        self.assertEqual(hit.cell, "untraced")

    def test_blocks_lists_guards_held_without_a_context(self):
        body = "for node in self.list.borrow_mut().iter_mut() { node.touch(); }"
        self.assertEqual(scan(body), [])
        [hit] = scan(body, blocks=True)
        self.assertEqual((hit.shape, hit.callee), ("block", "-"))

    def test_added_ignores_hits_that_only_moved(self):
        old = "self.list.borrow_mut().push(self.make(cx));"
        new = "\n\n" + old + "\n if let Some(id) = self.id.borrow_mut().take() { self.update(cx); }"
        [hit] = borrows.added(scan(old), scan(new))
        self.assertEqual(hit.callee, "update")


if __name__ == "__main__":
    unittest.main()
