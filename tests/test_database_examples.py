"""Replay the database guide's examples on synthetic rows in SQLite."""

import sqlite3
import tempfile
import unittest
from pathlib import Path


class DatabaseExamples(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "example.db"

    def connect(self):
        db = sqlite3.connect(self.path, isolation_level=None, timeout=0)
        self.addCleanup(db.close)
        db.execute("PRAGMA foreign_keys = ON")
        self.assertEqual(db.execute("PRAGMA foreign_keys").fetchone(), (1,))
        return db

    def test_project_existence_does_not_establish_tenant_membership(self):
        self.connect().executescript("""
            CREATE TABLE project (
                tenant INTEGER NOT NULL, id INTEGER PRIMARY KEY, UNIQUE (tenant, id)
            );
            INSERT INTO project VALUES (1, 20), (2, 30);
            CREATE TABLE loose_task (
                tenant INTEGER NOT NULL, project_id INTEGER NOT NULL REFERENCES project(id)
            );
            CREATE TABLE task (
                tenant INTEGER NOT NULL, project_id INTEGER NOT NULL,
                FOREIGN KEY (tenant, project_id) REFERENCES project(tenant, id)
            );
        """)
        writer = self.connect()
        writer.execute("INSERT INTO loose_task VALUES (2, 20)")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "FOREIGN KEY"):
            writer.execute("INSERT INTO task VALUES (2, 20)")
        writer.execute("INSERT INTO task VALUES (2, 30)")

        reader = self.connect()
        self.assertEqual(reader.execute("SELECT * FROM loose_task").fetchall(), [(2, 20)])
        self.assertEqual(reader.execute("SELECT * FROM task").fetchall(), [(2, 30)])

    def test_cursor_follows_mixed_directions_through_ties(self):
        db = self.connect()
        db.execute("CREATE TABLE event (stamp INTEGER NOT NULL, id INTEGER PRIMARY KEY)")
        rows = [(7, 4), (8, 5), (8, 1), (7, 2), (8, 3)]
        db.executemany("INSERT INTO event VALUES (?, ?)", rows)
        expected = sorted(rows, key=lambda row: (-row[0], row[1]))
        first = db.execute("SELECT stamp, id FROM event ORDER BY stamp DESC, id ASC LIMIT 2").fetchall()
        self.assertEqual(first, expected[:2])
        incomplete = db.execute(
            "SELECT stamp, id FROM event WHERE stamp < ? ORDER BY stamp DESC, id ASC LIMIT 2",
            (first[-1][0],),
        ).fetchall()
        self.assertEqual(first + incomplete, [(8, 1), (8, 3), (7, 2), (7, 4)])
        reversed_ties = db.execute(
            "SELECT stamp, id FROM event WHERE (stamp, id) < (?, ?) ORDER BY stamp DESC, id ASC LIMIT 2",
            first[-1],
        ).fetchall()
        self.assertEqual(reversed_ties, [(8, 1), (7, 2)])

        seen = first.copy()
        for offset in range(2, len(rows) + 2, 2):
            page = db.execute(
                "SELECT stamp, id FROM event WHERE stamp < :stamp OR (stamp = :stamp AND id > :id) "
                "ORDER BY stamp DESC, id ASC LIMIT 2",
                {"stamp": seen[-1][0], "id": seen[-1][1]},
            ).fetchall()
            self.assertEqual(page, expected[offset:offset + 2])
            seen.extend(page)
        self.assertEqual(seen, expected)

    def test_backfill_checks_revision_and_generation_at_write_time(self):
        """Here every ordinary write advances the revision or creates a new generation."""
        worker, writer = self.connect(), self.connect()
        writer.execute("""
            CREATE TABLE price (
                id INTEGER PRIMARY KEY, generation INTEGER, revision INTEGER,
                dollars INTEGER, cents INTEGER
            )
        """)
        for change in ("none", "edit", "replace"):
            for guarded in (False, True):
                with self.subTest(change=change, guarded=guarded):
                    writer.execute("DELETE FROM price")
                    writer.execute("INSERT INTO price VALUES (1, 1, 0, 3, NULL)")
                    generation, revision, dollars = worker.execute(
                        "SELECT generation, revision, dollars FROM price WHERE id = 1"
                    ).fetchone()
                    if change == "edit":
                        writer.execute("UPDATE price SET revision = 1, dollars = 7, cents = 700")
                    elif change == "replace":
                        writer.execute("DELETE FROM price WHERE id = 1")
                        writer.execute("INSERT INTO price VALUES (1, 2, 0, 9, 900)")

                    sql = "UPDATE price SET cents = ? WHERE id = 1"
                    args = (100 * dollars,)
                    if guarded:
                        sql += " AND generation = ? AND revision = ?"
                        args += (generation, revision)
                    written = worker.execute(sql, args).rowcount
                    self.assertEqual(written, int(not guarded or change == "none"))
                    current = {"none": 3, "edit": 7, "replace": 9}[change]
                    observed = self.connect().execute("SELECT dollars, cents FROM price").fetchall()
                    self.assertEqual(observed, [(current, 100 * current if guarded else 300)])
