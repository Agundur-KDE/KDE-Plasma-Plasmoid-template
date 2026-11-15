import gettext
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import tarfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NATIVE_RPM = (shutil.which('rpmbuild') and shutil.which('rpm') and
              subprocess.run(['rpm','-q','gettext-tools'],capture_output=True).returncode == 0)


class ReleaseTests(unittest.TestCase):
    @unittest.skipUnless((ROOT/'.git').exists(),'source archives have no Git index')
    def test_release_tools_are_versioned(self):
        result=subprocess.run(['git','ls-files','--error-unmatch',
                               'tools/ci-check.sh','tools/build-release.py',
                               'tools/obs-release.py','tools/preview-check.sh'],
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
                for name in ['package','translate','LICENSE','LICENSES','NOTICE.md','README.md']:
                    archive.add(ROOT/name,arcname=prefix+'/'+name)
            result=subprocess.run(['rpmbuild','-bb','--define',f'_topdir {top}',
                                   '--define',f'_tmppath {top}',str(ROOT/'packaging/widget.spec')],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            rpm=next((top/'RPMS/noarch').glob('*.rpm'))
            files=subprocess.check_output(['rpm','-qpl',str(rpm)],text=True)
            self.assertIn(f'/usr/share/plasma/plasmoids/{meta["Id"]}/contents/ui/CounterState.qml',files)
            self.assertIn(f'/usr/share/locale/de/LC_MESSAGES/plasma_applet_{meta["Id"]}.mo',files)
            self.assertNotIn('FileReader.cpp',files)
    def test_standalone_payload_contains_real_translations_and_not_plugin_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['python3',str(ROOT/'tools/build-release.py'),'--format','plasmoid','--output',tmp],check=True)
            archive = next(Path(tmp).glob('*.plasmoid'))
            plugin = json.loads((ROOT/'package/metadata.json').read_text())['KPlugin']['Id']
            with zipfile.ZipFile(archive) as z:
                self.assertIn('contents/ui/CounterState.qml', z.namelist())
                self.assertIn('LICENSES/GPL-2.0-only.txt', z.namelist())
                self.assertFalse(any('plugin/' in n or 'CMakeLists' in n for n in z.namelist()))
                catalog = z.read(f'contents/locale/de/LC_MESSAGES/plasma_applet_{plugin}.mo')
                self.assertEqual(gettext.GNUTranslations(io.BytesIO(catalog)).pgettext('@label:textbox','Greeting:'),'Begrüßung:')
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
    def test_debian_package_uses_metadata_and_shares_translation_catalogs(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['python3',str(ROOT/'tools/build-release.py'),'--format','deb','--output',tmp],check=True)
            deb=next(Path(tmp).glob('*.deb'))
            self.assertEqual(subprocess.check_output(['dpkg-deb','-f',str(deb),'Architecture'],text=True).strip(),'all')
            subprocess.run(['dpkg-deb','-x',str(deb),tmp+'/unpack'],check=True)
            plugin=json.loads((ROOT/'package/metadata.json').read_text())['KPlugin']['Id']
            self.assertTrue((Path(tmp)/f'unpack/usr/share/locale/de/LC_MESSAGES/plasma_applet_{plugin}.mo').is_file())
