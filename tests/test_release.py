import gettext
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import tarfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NATIVE_RPM = (shutil.which('rpmbuild') and shutil.which('rpm') and
              all(subprocess.run(['rpm', '-q', '--whatprovides', package], capture_output=True).returncode == 0
                  for package in ('gettext-tools', 'fdupes', 'kf6-filesystem', 'python3')))


class ReleaseTests(unittest.TestCase):
    @unittest.skipUnless((ROOT/'.git').exists(),'source archives have no Git index')
    def test_release_tools_are_versioned(self):
        result=subprocess.run(['git','ls-files','--error-unmatch',
                               'tools/ci-check.sh','tools/build-release.py',
                               'tools/obs-release.py','tools/preview-check.sh',
                               'scripts/validate-widget-payload.py','packaging/widget.changes'],
                              cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,'Required tools are untracked and would be missing in a fresh checkout: '+result.stderr)

    @unittest.skipUnless(NATIVE_RPM,'native RPM build dependencies are available in the CI image')
    def test_rpm_spec_builds_only_widget_payload_and_catalogs(self):
        meta=json.loads((ROOT/'package/metadata.json').read_text())['KPlugin']
        config=json.loads((ROOT/'packaging/release.json').read_text())
        with tempfile.TemporaryDirectory() as tmp:
            top=Path(tmp)
            (top/'SOURCES').mkdir()
            prefix=config['package']+'-'+meta['Version']
            with tarfile.open(top/'SOURCES'/f'{prefix}.tar.gz','w:gz') as archive:
                for name in ['package','translate','scripts','LICENSE','LICENSES','NOTICE.md','README.md']:
                    archive.add(ROOT/name,arcname=prefix+'/'+name)
            spec = top / f'{config["package"]}.spec'
            shutil.copy2(ROOT/'packaging/widget.spec', spec)
            result=subprocess.run(['rpmbuild','-bb','--define',f'_topdir {top}',
                                   '--define',f'_tmppath {top}',str(spec)],
                                  env={**os.environ, 'BRP_PESIGN_FILES': ''}, capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            rpm=next((top/'RPMS/noarch').glob('*.rpm'))
            files=subprocess.check_output(['rpm','-qp','--qf','[%{FILENAMES}\t%{FILELANGS}\t%{FILEINODES}\n]',str(rpm)],text=True)
            entries = {path: (lang, inode) for path, lang, inode in (line.split('\t') for line in files.splitlines())}
            widget = f'/usr/share/plasma/plasmoids/{meta["Id"]}'
            self.assertIn(widget + '/contents/ui/main.qml', entries)
            for po in (ROOT/'translate').glob('*/*.po'):
                lang = po.parent.name
                self.assertEqual(entries[f'/usr/share/locale/{lang}/LC_MESSAGES/plasma_applet_{meta["Id"]}.mo'][0], lang)
            self.assertFalse(any(path.startswith(widget + '/contents/locale/') for path in entries))
            self.assertFalse(any(path.startswith(widget + '/LICENSE') or path == widget + '/NOTICE.md' for path in entries))
            license_dir = f'/usr/share/licenses/{config["package"]}'
            license_files = [ROOT/'LICENSE', ROOT/'NOTICE.md', *(ROOT/'LICENSES').rglob('*')]
            seen = {}
            for path in license_files:
                if path.is_file():
                    inode = entries[license_dir + '/' + str(path.relative_to(ROOT))][1]
                    digest = hashlib.sha256(path.read_bytes()).digest()
                    self.assertEqual(inode, seen.setdefault(digest, inode))
            self.assertNotIn('FileReader.cpp',files)

    def test_pure_qml_payload_rejects_native_files_and_non_executable_scripts(self):
        with tempfile.TemporaryDirectory() as tmp:
            widget = Path(tmp) / 'widget'
            shutil.copytree(ROOT/'package', widget)
            for name, content, mode, message in (
                ('native.so', b'\x7fELF', 0o644, 'Native ELF file'),
                ('helper.py', b'#!/usr/bin/python3\n', 0o644, 'must be executable'),
                ('helper.desktop', b'[Desktop Entry]\n', 0o755, 'Executable data file'),
            ):
                with self.subTest(name=name):
                    path = widget/'contents'/name
                    path.write_bytes(content)
                    path.chmod(mode)
                    result = subprocess.run(['python3', str(ROOT/'scripts/validate-widget-payload.py'), str(ROOT), str(widget)],
                                            capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(message, result.stderr)
                    path.unlink()
    def test_standalone_payload_contains_real_translations_and_not_plugin_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['python3',str(ROOT/'tools/build-release.py'),'--format','plasmoid','--output',tmp],check=True)
            archive = next(Path(tmp).glob('*.plasmoid'))
            plugin = json.loads((ROOT/'package/metadata.json').read_text())['KPlugin']['Id']
            with zipfile.ZipFile(archive) as z:
                self.assertIn('contents/ui/main.qml', z.namelist())
                for path in (ROOT/'LICENSES').rglob('*'):
                    if path.is_file():
                        self.assertIn(str(path.relative_to(ROOT)), z.namelist())
                self.assertFalse(any('plugin/' in n or 'CMakeLists' in n for n in z.namelist()))
                for po in (ROOT/'translate').glob('*/*.po'):
                    catalog = z.read(f'contents/locale/{po.parent.name}/LC_MESSAGES/plasma_applet_{plugin}.mo')
                    reference = subprocess.check_output(['msgfmt', '--check-format', '-o', '-', str(po)])
                    self.assertEqual(catalog, reference)
                    gettext.GNUTranslations(io.BytesIO(catalog))
            digest,name=(Path(tmp)/'SHA256SUMS').read_text().strip().split('  ')
            self.assertEqual(name,archive.name)
            self.assertEqual(digest,hashlib.sha256(archive.read_bytes()).hexdigest())

    def test_wrong_tag_never_creates_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            result=subprocess.run(['python3',str(ROOT/'tools/build-release.py'),'--tag','v999.0.0','--output',tmp],capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('does not match',result.stderr)
            self.assertEqual(list(Path(tmp).iterdir()),[])

    @unittest.skipUnless(shutil.which('dpkg-deb'),'dpkg-deb is available in the CI image')
    def test_debian_package_uses_system_translation_and_license_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['python3',str(ROOT/'tools/build-release.py'),'--format','deb','--output',tmp],check=True)
            deb=next(Path(tmp).glob('*.deb'))
            self.assertEqual(subprocess.check_output(['dpkg-deb','-f',str(deb),'Architecture'],text=True).strip(),'all')
            subprocess.run(['dpkg-deb','-x',str(deb),tmp+'/unpack'],check=True)
            plugin=json.loads((ROOT/'package/metadata.json').read_text())['KPlugin']['Id']
            share = Path(tmp)/'unpack/usr/share'
            for po in (ROOT/'translate').glob('*/*.po'):
                catalog = share/f'locale/{po.parent.name}/LC_MESSAGES/plasma_applet_{plugin}.mo'
                reference = subprocess.check_output(['msgfmt', '--check-format', '-o', '-', str(po)])
                self.assertEqual(catalog.read_bytes(), reference)
                with catalog.open('rb') as handle:
                    gettext.GNUTranslations(handle)
            widget = share/f'plasma/plasmoids/{plugin}'
            self.assertFalse((widget/'contents/locale').exists())
            self.assertFalse((widget/'LICENSE').exists())
            name = json.loads((ROOT/'packaging/release.json').read_text())['package']
            docs = share/'doc'/name
            self.assertTrue((docs/'copyright').is_file())
            for path in (docs/'LICENSES').rglob('*'):
                if path.is_file() and path.read_bytes() == (docs/'LICENSE').read_bytes():
                    self.assertEqual((docs/'LICENSE').stat().st_ino, path.stat().st_ino)
