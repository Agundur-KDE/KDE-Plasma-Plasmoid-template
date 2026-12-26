"""Do not accept old, dirty, unsigned or incomplete OBS build results."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("obs_release", Path(__file__).resolve().parents[1] / "tools/obs-release.py")
obs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(obs)
obs.PROJECT = "home:Agundur"
obs.ARCHES = {"x86_64", "i586"}


class ObsTests(unittest.TestCase):
    def result(self, status="succeeded", dirty="", architectures=("x86_64", "i586")):
        return '<resultlist>' + ''.join(
            f'<result repository="openSUSE_Tumbleweed" arch="{arch}" state="published" {dirty}>'
            f'<status package="myplasmoid" code="{status}"/></result>' for arch in architectures
        ) + '</resultlist>'

    def test_completed_architectures(self):
        self.assertTrue(obs.builds_ready(self.result()))

    def test_dirty_success_is_stale(self):
        self.assertFalse(obs.builds_ready(self.result(dirty='dirty="true"')))

    def test_missing_architecture_is_not_ready(self):
        self.assertFalse(obs.builds_ready(self.result(architectures=("x86_64",))))

    def test_building_is_not_ready(self):
        self.assertFalse(obs.builds_ready(self.result(status="building")))

    def test_failure_is_explicit(self):
        with self.assertRaisesRegex(RuntimeError, "failed"):
            obs.builds_ready(self.result(status="failed"))

    def test_every_enabled_repository_must_be_ready(self):
        for state, code, ready in (("building", "building", False), ("published", "succeeded", True),
                                   ("published", "disabled", True)):
            with self.subTest(code=code):
                xml = self.result().replace('</resultlist>',
                    f'<result repository="16.0" arch="aarch64" state="{state}">'
                    f'<status package="myplasmoid" code="{code}"/></result></resultlist>')
                self.assertEqual(obs.builds_ready(xml), ready)
                self.assertEqual(('16.0', 'aarch64') in obs.active_results(xml), code != 'disabled')

    def test_rpmlint_requires_complete_clean_summary(self):
        obs.validate_rpmlint('2 packages and 0 specfiles checked; 0 errors, 0 warnings, 7 filtered, 0 badness', 'Leap/x86_64')
        for log in ('', '1 errors, 0 warnings, 0 filtered, 1 badness', '0 errors, 1 warnings, 7 filtered, 0 badness'):
            with self.assertRaises(ValueError):
                obs.validate_rpmlint(log, 'Leap/x86_64')

    def test_changelog_requires_a_valid_author_email_and_date(self):
        prefix = '-------------------------------------------------------------------\n'
        obs.validate_changelog(prefix + 'Sat Dec 26 10:00:00 UTC 2026 - Agundur <info@agundur.de>\n\n- Update\n')
        for entry in ('Sat Dec 26 10:00:00 UTC 2026 - Agundur', 'invalid date - info@agundur.de'):
            with self.assertRaises(ValueError):
                obs.validate_changelog(prefix + entry + '\n')

    def test_rpm_must_match_version_and_be_signed_by_obs(self):
        obs.validate_rpm_info("myplasmoid\t0.1.0\tnoarch\tobs://build.opensuse.org/home:Agundur\tRSA/SHA256 signature\tobs://build.opensuse.org/home:Agundur/openSUSE_Tumbleweed/abc-myplasmoid", "0.1.0", "abc")
        for info in (
            "myplasmoid\t0.0.9\tnoarch\tobs://build.opensuse.org/home:Agundur\tRSA/SHA256 signature\tobs://build.opensuse.org/home:Agundur/openSUSE_Tumbleweed/abc-myplasmoid",
            "myplasmoid\t0.1.0\tnoarch\t(none)\t(none)\t(none)",
            "myplasmoid\t0.1.0\tnoarch\tobs://build.opensuse.org/home:Agundur\tRSA/SHA256 signature\tobs://build.opensuse.org/home:Agundur/openSUSE_Tumbleweed/old-myplasmoid",
        ):
            with self.assertRaises(ValueError):
                obs.validate_rpm_info(info, "0.1.0", "abc")


if __name__ == '__main__':
    unittest.main()
