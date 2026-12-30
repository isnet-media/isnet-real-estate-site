import json
import unittest
from datetime import datetime, timedelta
from refresh_ashdod_club import BASE, check_snapshot


class SnapshotTest(unittest.TestCase):
    def setUp(self):
        self.team = next(t for t in json.loads((BASE / 'data.json').read_text())['teams'] if t['id'] == '1198')
        self.extra = json.loads((BASE / 'teams/ms-ashdod.json').read_text())
        self.now = datetime.fromisoformat(self.team['fetched_at'])

    def test_age(self):
        check_snapshot(self.team, self.extra, self.now)
        for hours in (-1, 19):
            with self.assertRaises(ValueError):
                check_snapshot(self.team, self.extra, self.now + timedelta(hours=hours))

    def test_incomplete(self):
        self.extra['games'].pop()
        with self.assertRaises(ValueError):
            check_snapshot(self.team, self.extra, self.now)

    def test_wrong_score(self):
        next(g for g in self.extra['games'] if g['completed'])['away_score'] += 1
        with self.assertRaises(ValueError):
            check_snapshot(self.team, self.extra, self.now)


if __name__ == '__main__':
    unittest.main()
