<div align="center">
  <h1>KDE Plasma 6 Plasmoid Template</h1>

  <a href="https://kde.org/">
    <img src="https://img.shields.io/badge/KDE_Plasma-6.7+-blue?style=flat&logo=kde" alt="KDE Plasma 6">
  </a>
  <a href="NOTICE.md">
    <img src="https://img.shields.io/badge/License-GPL_alternatives-blue.svg" alt="License: GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL">
  </a>
  <a href="https://paypal.me/agundur">
    <img src="https://img.shields.io/badge/donate-PayPal-%2337a556" alt="PayPal">
  </a>
</div>

## What's included

A clean, minimal starting point for a **KDE Plasma 6 Plasmoid** — pure QML, no boilerplate:

If this template helps you build a KDE Plasma widget, [support its continued maintenance through GitHub Sponsors](https://github.com/sponsors/Agundur-KDE).

| Feature | Details |
|---|---|
| Compact + Full representation | Panel icon expands to full popup |
| Config dialog | `configGeneral.qml` with KCM.SimpleKCM + `main.xml` for persistent settings |
| i18n | Valid German, Spanish and French example catalogs; English is the source language. `Messages.sh` extracts strings |
| Qt Quick Test | Tests import production state and load the real configuration form |
| Release tooling | Translated `.plasmoid` and Debian packages; optional signed RPMs from your own OBS project |
| Clean CMake | Only what's needed: ECM, KF6 Config/I18n/KCMUtils, Qt6 Quick/Test/QuickTest |

## Video tutorial

[![Build Your First KDE Plasma 6 Widget — From Clone to Desktop](docs/media/plasmoid_howto.png)](https://www.youtube.com/watch?v=DsxmLgVS0FI)

A complete walkthrough from cloning this template to a working Plasma widget.

## Requirements

- Qt ≥ 6.7
- KDE Frameworks ≥ 6.10
- CMake ≥ 3.16
- Extra CMake Modules (ECM)

On openSUSE Tumbleweed:
```bash
sudo zypper install cmake kf6-extra-cmake-modules kf6-ki18n-devel kf6-kconfig-devel \
     kf6-kcmutils-devel qt6-quick-devel qt6-test-devel qt6-quicktest-devel
```

On Arch / KDE neon / Ubuntu with KDE PPA — install the equivalent `*-dev` packages.

**Want to build/test without installing all of the above?** Build the same
environment that CI uses directly from this repository:

```bash
docker build --pull -t plasmoid-template-ci .
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$PWD:/src" -w /src plasmoid-template-ci bash tools/ci-check.sh
```

Only useful for the CMake/`ctest`/`qmllint` build-and-test path — for pure QML
iteration you don't need this or the packages above, see "Quick iteration" below.

## Build

```bash
git clone https://github.com/Agundur-KDE/KDE-Plasma-Plasmoid-template.git
cd KDE-Plasma-Plasmoid-template
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$HOME/.local"
make -j$(nproc)
make install
```

(No `sudo` needed — installing to your own `~/.local` is enough for Plasma
to find the plasmoid. For pure QML iteration you don't need to build/install
at all, see "Quick iteration" below.)

## Test

```bash
cd build
cmake .. -DCMAKE_BUILD_TYPE=Debug
make tst_plasmoid
ctest --output-on-failure
```

Tests live in `tests/tst_plasmoid.qml` and `tests/tst_config.qml`. The counter
test uses `CounterState.qml`, the same component as the widget. The config test
loads `configGeneral.qml`, so missing Kirigami/KCMUtils runtime imports fail CI.
Python tests exercise initialization, package payloads and OBS provenance guards.
`qmllint` can still warn about Plasma's injected `i18n` functions and dynamically
generated `Plasmoid.configuration` keys; the runtime configuration test checks
the actual form rather than treating those static-analysis limitations as proof
of a broken widget.

## Rename for your project

After cloning, run the interactive rename script once:

```bash
bash rename.sh
```

It replaces all occurrences of `de.agundur.myplasmoid` / `myplasmoid` / `KDE-Template`,
renames the `.po` translation files, and updates `metadata.json` (name, description, author, URLs).

The plugin ID and GitHub repository name are separate inputs: `elklock` can
belong to repository `EL-Klock`. IDs may contain internal hyphens, such as
`my-sensor`; initializer and validator share one rule. The optional C++ module
uses underscores for those hyphens. Display names are handled literally, even
with `&`, quotes or backslashes. A second initialization is rejected.

## Translations

After adding or changing an `i18n()`/`i18nc()` call in the QML, run:

```bash
./Messages.sh
```

This extracts every translatable string into `translate/template.pot` and merges it
into each existing `translate/<lang>/*.po` (adds new strings, keeps existing
translations and each file's header). Translators then fill in the empty `msgstr`
entries in the `.po` files.

The supplied PO catalogs are valid, translated examples, checked with
`msgfmt --check --check-format`; `template.pot` is extraction scaffolding.
Keep headers and translations current when adapting the project. A plain
`kpackagetool6 --install package/` does not compile or install `ki18n_install`
catalogs. Use a CMake install for system catalogs, or the release builder below
to embed them into `contents/locale` in a standalone `.plasmoid`.

## Quick iteration without installing (for development)

`plasmoidviewer` can load a package straight from its source folder — no
`kpackagetool6 --install` / `sudo make install` round-trip needed while
you're just iterating on QML:

```bash
plasmoidviewer -a package/
```

Edits to QML/config files apply on the next restart of `plasmoidviewer`.
Only install for real (`kpackagetool6 --install package/`, or `make
install` for the compiled plugin) once you need a real desktop/panel
placement or system icon-theme resolution.

For a source-viewer window with room for the widget and SDK controls, use
`plasmoidviewer -a package/ -s 640x480`. `-s` sets the viewer window, not the
applet geometry; the isolated helper also positions the cursor before creation
so desktop-containment placement does not put the applet off-screen.
The root declares initial desktop geometry of 360×320. The full representation
also declares an implicit/preferred 360×320 size and a
320×300 minimum. Preferred sizes are hints, not a guarantee: the viewer or
Plasma containment can choose a different initial size, and existing placements
retain their saved geometry. Choose minimum dimensions for genuinely required
content, not to force the panel width. Theme font sizes are points and are
assigned to `font.pointSize`.

Qt Quick tests can use `QT_QPA_PLATFORM=offscreen`. A full viewer also needs a
session D-Bus and a display server. `bash tools/preview-check.sh` runs a temporary
`dbus-run-session` and Xvfb with isolated config/cache/data; it does not install
the widget. It writes `.local/preview.log` and, when ImageMagick is available,
`.local/preview.png`. With xdotool available it also moves the window on-screen
on Xvfb, which has no window manager. This is a viewer smoke check, not a substitute for testing
an actual desktop and panel placement.

Some Wayland viewer sessions log warnings in desktopcontainment
(`isScreenUiReady`), `ConfigCategoryDelegate` or Kirigami `BreadcrumbControl`
(`globalDrawer`). Distinguish installed viewer/containment warnings from errors
in your own QML. A config filename in a parenting warning alone does not prove
the applet caused it; an isolated Xvfb run may not reproduce desktop warnings.

## Customising

1. **Rename** — find/replace `de.agundur.myplasmoid` and `myplasmoid` in `CMakeLists.txt` and `package/metadata.json`
2. **UI** — edit `fullRepresentation`/`compactRepresentation` in `package/contents/ui/main.qml`. Inline components can access `root`. Separate files work too: declare input properties (e.g. `required property int counterValue`) and action signals (e.g. `signal incrementRequested()`), then bind/connect them in `main.qml`. An external component cannot implicitly see another file's IDs. `CounterState.qml` demonstrates sharing real production state with tests.
3. **Settings** — add entries to `package/contents/config/main.xml` and a matching field in `configGeneral.qml`
4. **C++ plugin** — optional, disabled by default. Uncomment `add_subdirectory(plugin)` in `package/CMakeLists.txt` if you need a C++-backed QML type; `package/plugin/FileReader.*` is a working example to start from. It's intentionally simple: it opens whatever path its `path` property is set to. Fine for a config-driven path you control — don't wire it up to untrusted/user-supplied input without adding your own validation.

## CI and releases

CI builds this repository's Dockerfile on every run, so a fork does not depend
on permission to a shared GHCR package. The optional image workflow publishes
`ghcr.io/<owner>/<repository>-ci:latest`, automatically lowercased and labeled
with the owning repository. Development headers and runtime QML modules are
both installed in the CI image.

```bash
# msgfmt needed; use --format plasmoid when dpkg-deb is unavailable
python3 tools/build-release.py --format plasmoid
# inside the CI container, build both .plasmoid and .deb:
python3 tools/build-release.py
```

Pure-QML packages contain metadata, QML/config/assets, compiled translations and
license notices. Standalone archives carry their own catalogs and notices;
system RPM/DEB packages install these in the standard system locations.
The default RPM is `noarch` and the Debian package is `all`. The payload check
rejects enabled native plugins and native ELF files. Adapt the runtime
dependencies in `packaging/release.json` and `packaging/widget.spec` to your QML
imports. Maintain `packaging/widget.changes` when changing RPM packaging.
The OBS release tool verifies all active build targets, source checksums,
RPMLint (zero errors and warnings) and the RPM signature before publication.
See [release setup, native packaging and OBS verification](docs/releases.md).

A per-user widget in `~/.local/share/plasma/plasmoids/<plugin-id>` takes
precedence over an RPM/DEB system installation. Remove the user copy before
switching to packages; log out/in when needed to reload installed QML.

The source and metadata retain the GPL alternatives stated in their SPDX
headers. All corresponding license texts are included; see [NOTICE.md](NOTICE.md).
The [template improvement checklist](docs/template-improvements.md) records the
EL-Klock findings addressed in this revision.

## Contributing

Fork and adapt freely. If you improve something others would benefit from, a pull request is welcome.
