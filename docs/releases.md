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
The builder compiles checked PO catalogs. A standalone `.plasmoid` contains
its own `contents/locale` tree, license texts and notices. Debian packages use
`Architecture: all`, install catalogs only under `/usr/share/locale` and place
license documentation under `/usr/share/doc/<package>` with a `copyright` file.
Identical license texts use hard links in the system package. Both package
formats validate the actual widget payload, metadata and catalog layout.
Runtime modules must already exist for a standalone archive. Local builds do
not publish or install anything.

## RPM packaging rules

The default `packaging/widget.spec` is for pure QML. It uses `BuildArch: noarch`
and installs the widget under `%{_datadir}/plasma/plasmoids/<plugin-id>/`.
The validator rejects an enabled C++ plugin, an ELF file in the widget payload
and a non-executable script with a shebang. Adapt the spec for applications
shipping native code, even when the optional C++ template sources are present.

| RPMLint finding | Packaging rule |
|---|---|
| `no-binary` | Use `noarch` for verified architecture-independent payloads. |
| `files-duplicate`, `files-duplicated-waste` | Use the canonical system location for translations, icons and license documents; preserve the standalone archive's own assets. Preserve required identical filenames with RPM hard links where needed. |
| `file-not-in-%lang` | Compile the plugin's PO catalogs with `msgfmt --check --check-format`, use `%find_lang`, then `%files -f` with its language list. |
| `invalid-spec-name`, `tag-in-description` | The uploaded spec filename must match its `Name`; put `Source0` and other header tags before `%description`. |
| `macro-in-%changelog`, `no-changelogname-tag` | Use a valid OBS `.changes` file (UTC date and author email). In inline RPM changelog text, escape literal `%` as `%%` or describe macros in words. |
| `invalid-license` | Declare supported SPDX license alternatives offered by the actual source. The template RPM uses `GPL-2.0-only OR GPL-3.0-only`; the original KDE-specific license alternative and corresponding notice remain in the sources. Review this expression when adding code or assets under other licenses. |
| `no-%check-section` | Validate staged metadata, entry point, file types and loadable translation catalogs in `%check`; add appropriate offline functional tests for your widget. |
| `explicit-lib-dependency` | Keep `plasma6-workspace`, which brings in `libplasma6-components`. Review the other runtime packages according to actual QML imports. |
| `non-executable-script`, `script-without-shebang` | Install executable helpers with mode `0755`, a suitable shebang and a runtime dependency on their interpreter. Install ordinary data files without executable bits. |

For files under the Plasma system tree, `kf6-filesystem` supplies directory
ownership in the OBS build root and at runtime. If the project installs system
icons in hicolor, add `hicolor-icon-theme` to BuildRequires; `kf6-filesystem`
already brings in the theme at runtime. The default widget uses a theme icon.
Install project-specific icon assets in the appropriate system theme path once,
and include local assets where needed in the standalone archive.

Keep `packaging/widget.changes` current with real author emails and UTC dates.
The initializer creates the first entry for a derived project. OBS uses this
metadata for package changelogs and reproducible-build timestamps. Missing or
invalid changelog authors caused Python bytecode mtime warnings in related RPMs.

For native C++ plugins or standalone Qt applications, use architecture-specific
RPMs and Debian `Architecture: any`. Build and install through the normal CMake
entry points and run the project's offline tests in `%check`. If OBS disables
automatic debug package generation, use `%undefine _enable_debug_packages` and
`%debug_package` to preserve separate `debuginfo` and `debugsource` RPMs. Install
desktop entries with mode `0644`, validate them using `desktop-file-validate`,
and avoid build-tree RPATHs. For standalone programs using hicolor outside
Plasma, use a versioned icon-theme dependency available on supported targets
(LCast uses `hicolor-icon-theme >= 0.18`). The path `/usr/share/icons/hicolor/index.theme`
exists on installed systems but was not resolvable as a package dependency in
Leap repositories. Test dependency resolution and startup in a fresh container.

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

The tool reads metadata, release configuration, spec and changelog from the
exact tag. It submits a `git archive` of that commit and uploads the spec and
changes file with the exact RPM package name. It waits for the configured
release architectures **and every other enabled OBS repository/architecture**
to succeed and publish without a dirty/pending flag, then checks each build's
source checksum and RPMLint report (zero errors, warnings and badness).
Intentionally disabled or excluded targets outside the configured release
architectures are skipped. Before accepting the RPM it verifies package name,
version, noarch, OBS vendor and DISTURL's source checksum. One noarch RPM is
downloaded from the configured release repository; other distribution-specific
builds remain available in their OBS repositories. Its signature is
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
