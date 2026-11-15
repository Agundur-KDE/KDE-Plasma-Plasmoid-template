# Pure-QML releases

Run `bash rename.sh` first. It adapts package identity, URLs, catalogs and RPM
spec content. Then review `packaging/release.json`, `packaging/widget.spec`,
license declarations, translations and dependencies for your own project.
Versions must be numeric `X.Y` or `X.Y.Z`; a release tag must be exactly `v`
followed by the metadata version. The initializer deliberately leaves the OBS
project empty so a new repository cannot submit packages to somebody else's
project accidentally.

`tools/build-release.py` creates `.plasmoid` and `.deb` files plus SHA256SUMS.
Use `--format plasmoid` for only the standalone archive or `--format deb` for
only Debian. Use `--source` for an unpacked source archive and `--tag` to check
version agreement. The default CI container includes gettext and dpkg-deb.
The builder compiles checked PO catalogs into `contents/locale` and installs
the same catalogs under `/usr/share/locale` in Debian packages. Runtime modules
must already exist on the user's system; a `.plasmoid` is not a dependency
installer. Local package builds do not publish or install anything.

## Signed RPMs from OBS

RPMs for releases come from OBS, not an unsigned local RPM attached as if it
were an official repository build. Create your own release-only OBS package
whose name matches `package` in `packaging/release.json`. Set `obs.project`,
the repository name and its required architectures (including x86_64 for the
download). Do not attach a moving `_service` to this release-only package.
Enable the desired architectures in OBS and configure `OBS_USER` and
`OBS_PASSWORD` GitHub repository secrets.

```bash
python3 tools/obs-release.py --tag v0.1 --output obs-rpms
```

The tool reads metadata, release configuration and spec from the exact tag;
it submits a `git archive` of that commit. It waits for every configured
architecture to succeed and publish without a dirty/pending flag, then checks
the build's source checksum. Before accepting the RPM it verifies package name,
version, noarch, OBS vendor and DISTURL's source checksum. Its signature is
checked cryptographically against the OBS project's public key using a
temporary RPM database, without changing the host's trusted keys.
Failed, incomplete, stale, unsigned or mismatched builds stop publication.

The release workflow builds test artifacts for pull requests and manual runs
with no `release_tag`. A `v*` tag or a manual existing `release_tag` publishes
the validated `.plasmoid`, `.deb`, checksums and (if OBS is configured) the
verified RPM. Only the final publication job receives GitHub write permission.
Test the workflow without a release tag before publishing the first version.
The template itself has no OBS target configured and creates no real OBS
package during normal CI. Adapt native packaging separately for compiled C++
plugins; the included release builder is intentionally pure QML.
