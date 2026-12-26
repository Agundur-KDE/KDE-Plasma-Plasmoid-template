import json
import html
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(json.loads((ROOT / 'package/metadata.json').read_text())['KPlugin']['Id'] == 'de.agundur.myplasmoid', 'rename tests apply to the uninitialized template')
class RenameTests(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.root = Path(self.work.name) / 'template'
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns('.git', 'build', 'dist', '__pycache__', '.local'))
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        subprocess.run(['git', '-C', str(self.root), 'add', '.'], check=True)

    def rename(self, ident='my-sensor', name='Clock & Alerts | "north" \\ south', repo='EL-Klock'):
        values = [ident, name, 'Example description', 'Example Author', 'dev@example.test', 'ExampleOrg', repo, 'y']
        return subprocess.run(['bash', 'rename.sh'], cwd=self.root, input='\n'.join(values)+'\n', text=True, capture_output=True)

    def test_hyphen_id_independent_repository_and_literal_display_name(self):
        result = self.rename()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        meta = json.loads((self.root / 'package/metadata.json').read_text())['KPlugin']
        self.assertEqual(meta['Id'], 'de.agundur.my-sensor')
        self.assertEqual(meta['Name'], 'Clock & Alerts | "north" \\ south')
        self.assertEqual(meta['Website'], 'https://github.com/ExampleOrg/EL-Klock')
        self.assertEqual(meta['BugReportUrl'], meta['Website']+'/issues')
        result = subprocess.run(['python3','scripts/validate-metadata.py'], cwd=self.root, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((self.root / 'translate/de/plasma_applet_de.agundur.my-sensor.po').exists())
        self.assertIn('URI de.agundur.my_sensor', (self.root/'package/plugin/CMakeLists.txt').read_text())
        self.assertIn(html.escape('Clock & Alerts | "north" \\ south'), (self.root/'README.md').read_text())
        changelog = (self.root/'packaging/widget.changes').read_text()
        self.assertIn('Example Author <dev@example.test>', changelog)
        self.assertIn('Initial RPM packaging for my-sensor.', changelog)
        self.assertIn('Name:           my-sensor', (self.root/'packaging/widget.spec').read_text())

    def test_invalid_id_does_not_change_files(self):
        before = (self.root/'package/metadata.json').read_bytes()
        result = self.rename(ident='../bad')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.root/'package/metadata.json').read_bytes(), before)

    def test_second_rename_is_rejected(self):
        self.assertEqual(self.rename().returncode, 0)
        before = (self.root/'package/metadata.json').read_bytes()
        self.assertNotEqual(self.rename(ident='second').returncode, 0)
        self.assertEqual((self.root/'package/metadata.json').read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
