"""Run with python -m unittest discover -s tests (requires the conversion tools)."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CODE = Path(__file__).resolve().parents[1] / 'code'
DUCKDB = os.environ.get('DUCKDB', 'duckdb')


def convert(tsv, folder):
    return subprocess.run(
        ['bash', str(CODE / 'create-parquet.sh')], input=tsv, cwd=folder,
        env={**os.environ, 'DUCKDB_FILENAME': 'test.parquet'},
        capture_output=True,
    )


class RoundTrip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        record = {
            'url': 'https://example.com/file.pdf%22', 'mime': 'text/plain\t',
            'mime-detected': 'application/octet-stream', 'charset': 'a\r\nb',
            'filename': 'crawl-data/EOT-test/segments/part/warc/test.warc.gz',
            'offset': '71537513', 'length': '1726228',
        }
        line = 'com,example)/file.pdf" 20170101015450 ' + json.dumps(record)
        cls.tsv = subprocess.check_output(
            [sys.executable, str(CODE / 'cdxj-to-eot-tsv-dict.py')],
            input=(line + '\n').encode(), stderr=subprocess.PIPE,
        )

    def test_quotes_and_control_characters(self):
        with tempfile.TemporaryDirectory() as folder:
            result = convert(self.tsv, folder)
            self.assertEqual(result.returncode, 0, result.stderr)
            rows = json.loads(subprocess.check_output([
                DUCKDB, '-json', '-c', "SELECT * FROM 'test.parquet'"
            ], cwd=folder))
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row['url_surtkey'], 'com,example)/file.pdf"')
        self.assertEqual(row['extension'], 'pdf"')
        self.assertEqual(row['content_mime_type'], 'text/plain')
        self.assertEqual(row['content_charset'], 'a b')
        self.assertEqual(row['content_mime_detected'], 'application/octet-stream')
        self.assertEqual(row['warc_record_offset'], 71537513)
        self.assertEqual(row['warc_record_length'], 1726228)
        self.assertEqual(row['crawl'], 'EOT-test')
        self.assertEqual(row['subset'], 'warc')

    def test_extra_column_fails_and_is_reported(self):
        header, row = self.tsv.split(b'\n', 1)
        bad = row.rstrip(b'\r\n') + b'\textra\r\n'
        with tempfile.TemporaryDirectory() as folder:
            result = convert(header + b'\n' + row + bad, folder)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b'1 malformed input line', result.stderr)
            self.assertNotIn(b'Conversion complete', result.stdout)
            with (Path(folder) / 'test.parquet-errors.csv').open(newline='') as f:
                self.assertEqual([r['error_type'] for r in csv.DictReader(f)], ['TOO MANY COLUMNS'])
