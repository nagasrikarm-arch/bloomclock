import tempfile
import unittest
from pathlib import Path

from app import database
from seed_synthetic_data import load_dataset, seed_sqlite


class SyntheticSeedTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_db_path = database.DB_PATH
        database.DB_PATH = Path(self.temp_dir.name) / "seed-test.db"

    def tearDown(self):
        database.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def test_seed_is_idempotent_and_marks_all_rows_synthetic(self):
        dataset = load_dataset()
        first = seed_sqlite(dataset)
        second = seed_sqlite(dataset)

        self.assertEqual(first[1:], (20, 52, 20, 7))
        self.assertEqual(second[1:], (0, 0, 0, 0))
        with database.connect() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM batches").fetchone()[0], 20)
            self.assertEqual(db.execute("SELECT COUNT(DISTINCT cultivar) FROM batches").fetchone()[0], 3)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM batches WHERE is_synthetic=1 AND is_historical=1").fetchone()[0], 20)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM observations WHERE is_synthetic=1").fetchone()[0], 52)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM outcomes WHERE is_synthetic=1").fetchone()[0], 20)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM events WHERE is_synthetic=1").fetchone()[0], 7)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM batches WHERE supplier NOT LIKE '%(fictional)%'").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
