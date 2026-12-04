"""Exercise controller-owned delivery receipts using local artifacts and independently supplied expectations."""

import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts/worker_delivery.py"
SPEC = importlib.util.spec_from_file_location("nyestack_worker_delivery", MODULE)
delivery = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(delivery)


class DeliveryTests(unittest.TestCase):
    """A receipt can qualify only its original worker assignment, delivered guides and exact output tree."""

    def setUp(self):
        """Separate the controller's scratch receipt from immutable test inputs."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "controller receipt.json"
        self.assignment = "project/issue-19/attempt-1"
        self.task = b"Verify the two file formats.\n"
        self.guides = {"test-contract": hashlib.sha256(b"guide v1\n").hexdigest()}
        self.tree = "c" * 40

    def write(self):
        """Record one dispatch using the public API as the controller would after successful delivery."""
        return delivery.write_delivery(self.path, self.assignment, self.task, self.guides, self.tree)

    def check(self):
        """Apply the original independently held policy to the current fixture file."""
        return delivery.verify_delivery(self.path, self.assignment, self.guides, self.tree)

    def test_exact_tree_task_and_required_subset(self):
        """Preserve exact task bytes and allow a legitimate extra guide when every required guide matches."""
        sent = {**self.guides, "engineering-mode": "a" * 64}
        receipt = delivery.write_delivery(self.path, self.assignment, self.task, sent, self.tree)
        self.assertEqual(self.check(), receipt)
        self.assertEqual(receipt["task_sha256"], hashlib.sha256(self.task).hexdigest())
        self.assertEqual(receipt["guide_sha256"], sent)

    def test_change_of_assignment_head_or_guide(self):
        """A successful dispatch must fail against another task, head or guide revision."""
        self.write()
        for assignment, hashes, tree in [
            ("other", self.guides, self.tree),
            (self.assignment, self.guides, "b" * 40),
            (self.assignment, {"test-contract": "f" * 64}, self.tree),
            (self.assignment, {"comment-code": "f" * 64}, self.tree),
        ]:
            with self.subTest(assignment=assignment, hashes=hashes, tree=tree):
                with self.assertRaises(ValueError):
                    delivery.verify_delivery(self.path, assignment, hashes, tree)

    def test_invalid_writer_claim_never_creates_a_file(self):
        """Input placeholders, empty tasks, invalid digests and unbound assignments fail before logging."""
        for assignment, task, hashes, tree in [
            (" ", self.task, self.guides, self.tree),
            ("x" * 257, self.task, self.guides, self.tree),
            (self.assignment, b"\n", self.guides, self.tree),
            (self.assignment, self.task, {"guide": "TODO"}, self.tree),
            (self.assignment, self.task, {"guide": 123}, self.tree),
            (self.assignment, self.task, {"../guide": "a" * 64}, self.tree),
            (self.assignment, self.task, self.guides, "HEAD"),
            (self.assignment, self.task, self.guides, "0" * 40),
        ]:
            with self.subTest(assignment=assignment, hashes=hashes, tree=tree):
                with self.assertRaises(ValueError):
                    delivery.write_delivery(self.path, assignment, task, hashes, tree)
                self.assertFalse(self.path.exists())

    def test_exclusive_creation_preserves_original_receipt(self):
        """Retries may create a distinct entry but cannot replace the bytes of an earlier delivery."""
        self.write()
        saved = self.path.read_bytes()
        with self.assertRaises(FileExistsError):
            delivery.write_delivery(self.path, "replacement", b"other", {}, "a" * 64)
        self.assertEqual(self.path.read_bytes(), saved)

    def test_duplicate_fields_and_unknown_schema(self):
        """Ambiguous fields, malformed typed values and additional claims cannot manufacture a pass."""
        original = self.write()
        raw = json.dumps(original)
        token = '"test-contract":'
        alternatives = [
            raw.replace('"assignment":', '"assignment": "other", "assignment":', 1),
            raw.replace(token, token + '"placeholder", ' + token, 1),
            json.dumps({**original, "version": True}),
            json.dumps({**original, "extra": "allowed"}),
            json.dumps({**original, "task_sha256": "filled-in"}),
            "{}", "[]",
        ]
        for content in alternatives:
            with self.subTest(raw=content):
                self.path.write_text(content, encoding="utf-8")
                with self.assertRaises(ValueError):
                    self.check()

    def test_empty_required_set_and_sha256_git_tree(self):
        """An ordinary task with no assigned specialists still needs its identity and result tree."""
        tree = "e" * 64
        receipt = delivery.write_delivery(self.path, "ordinary", b"Read label", {}, tree)
        self.assertEqual(delivery.verify_delivery(self.path, "ordinary", {}, tree), receipt)
        with self.assertRaises(ValueError):
            delivery.verify_delivery(self.path, "ordinary", self.guides, tree)

    def test_symlink_and_oversized_receipt(self):
        """The input must be an actual regular file within the bounded control-plane record format."""
        self.write()
        other = self.root / "link.json"
        other.symlink_to(self.path)
        with self.assertRaises(ValueError):
            delivery.verify_delivery(other, self.assignment, self.guides, self.tree)
        self.path.write_bytes(b" " * (delivery.MAX_RECORD_BYTES + 1))
        with self.assertRaises(ValueError):
            self.check()
