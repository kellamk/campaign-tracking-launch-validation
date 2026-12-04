import csv
import json
import tempfile
import unittest
from pathlib import Path
from build_examples import fixtures
from validate import FIELDS, ROOT, validate, run


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.config = json.loads((ROOT / 'campaign.json').read_text())

    def source(self, rows):
        path = self.base / 'events.csv'
        with path.open('w', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        return path

    def test_healthy_and_legitimate_funnel_dropout(self):
        errors, _, meta = validate(self.source(fixtures()['healthy']), self.config)
        self.assertEqual(errors, [])
        self.assertEqual(meta['rows'], 20)
        self.assertEqual(meta['journeys'], 8)

    def test_each_defect_blocks_with_expected_reason(self):
        expected = {'duplicate-event':'duplicate_event_id', 'missing-partner':'required_fields',
                    'wrong-mapping':'campaign_mapping', 'out-of-order':'event_order',
                    'missing-predecessor':'missing_predecessor', 'stale-test':'test_window',
                    'missing-coverage':'coverage', 'combined-defects':'attribution_continuity'}
        for name, check in expected.items():
            with self.subTest(scenario=name):
                errors, _, _ = validate(self.source(fixtures()[name]), self.config)
                self.assertIn(check, {e['check'] for e in errors})

    def test_missing_timezone_and_invalid_dates_block(self):
        for value in ['2026-03-02T10:00:00', 'nonsense', '2026-02-30T10:00:00Z']:
            rows = fixtures()['healthy']
            rows[0]['event_time'] = value
            errors, _, _ = validate(self.source(rows), self.config)
            self.assertIn('timestamp', {e['check'] for e in errors})

    def test_timezone_offsets_compare_as_instants(self):
        rows = fixtures()['healthy']
        rows[0]['event_time'] = '2026-03-02T05:00:00-05:00'
        self.assertEqual(validate(self.source(rows), self.config)[0], [])

    def test_schema_and_empty_input_block(self):
        path = self.base / 'bad.csv'
        path.write_text('unexpected\nvalue\n')
        self.assertEqual(validate(path, self.config)[0][0]['check'], 'schema')
        self.assertIn('nonempty', {e['check'] for e in validate(self.source([]), self.config)[0]})

    def test_repeated_stage_with_new_event_id_blocks(self):
        rows = fixtures()['healthy']
        row = dict(rows[0], event_id='new_unique_id')
        rows.append(row)
        errors, _, _ = validate(self.source(rows), self.config)
        self.assertIn('duplicate_stage', {e['check'] for e in errors})

    def test_outputs_and_evidence_preservation(self):
        source = self.source(fixtures()['healthy'])
        output = self.base / 'report'
        self.assertEqual(run(source, ROOT/'campaign.json', output), 0)
        original = (output/'validation.json').read_bytes()
        with self.assertRaises(FileExistsError):
            run(self.source(fixtures()['combined-defects']), ROOT/'campaign.json', output)
        self.assertEqual(original, (output/'validation.json').read_bytes())
        blocked = self.base/'blocked'
        self.assertEqual(run(source, ROOT/'campaign.json', blocked), 1)
        self.assertEqual(json.loads((blocked/'validation.json').read_text())['status'], 'BLOCKED')
        self.assertIn('BLOCKED', (blocked/'index.html').read_text())


if __name__ == '__main__':
    unittest.main()
