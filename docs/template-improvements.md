# EL-Klock findings addressed

The original findings were collected against template commit `f064644` in
[EL-Klock](https://github.com/Agundur-KDE/EL-Klock/blob/main/docs/template-improvements.md).

| Finding | Resolution / verification |
|---|---|
| Repository name coupled to plugin ID | Separate initializer input, URL regression test |
| Hyphen ID validation disagreed | Shared identity rules used by initializer and metadata validator |
| sed corrupted display names | Literal Python replacements, JSON serialization and special-character regression test |
| Empty PO files / invalid headers | Real de/es/fr examples, full msgfmt header and format checks in CI and packaging |
| Sizing and font units | Preferred/minimum dimensions, point-based fonts, documented viewer sizing and saved containment geometry |
| License mismatch | Original GPL choices retained; corresponding texts included, historical LGPL document retained with provenance notice |
| CI missing runtime QML modules | Own Dockerfile built in CI; real config QML loaded in a test |
| Shared registry name in derived projects | Optional image named from the owning repository |
| Overly absolute inline rule | Documented external properties/signals; separate production state component used by UI and test |
| Translation installation unclear | CMake versus raw source install versus embedded release catalogs documented |
| No pure-QML release builder | Tested translated .plasmoid and Debian payloads; tag-bound OBS submission and signed RPM provenance guards |
| Tests copied production logic | CounterState imported from production; real config form test |
| Headless viewer requirements | Isolated D-Bus/Xvfb helper and separate offscreen unit-test instructions |
| Viewer diagnostics | Wayland/containment warning notes and limits of isolated previews documented |

The Mercator 61-real-second game-minute correction is specific to Eternal
Lands. It remains in EL-Klock and is not added to a general widget template.

## OBS packaging lessons from December 2026

The December cleanup of EZMonitor, KHoneycomb, OSBMonitor, catt and its two
Python dependencies, EL-Klock, LCast and Moonbeam verified 57 active OBS
builds without RPMLint findings. Apply the reusable pure-QML fixes in this
template's actual spec and release builder; see [RPM packaging rules](releases.md#rpm-packaging-rules).

- System-installed catalogs use `%find_lang` and the locale tree exactly once.
- License files use the RPM license location and Debian documentation location;
  standalone archives retain their own license notices and catalogs.
- Parent directory ownership and QML runtime dependencies are explicit. Plasma
  already provides its components through `plasma6-workspace`.
- The package validator checks metadata, localization, ELF files and helper
  permissions. Native projects use a separate packaging approach and preserve
  debug symbols in debug RPMs.
- The template's RPM license expression uses the two standardized GPL choices
  already offered by the original source declarations. The KDE-specific
  `LicenseRef-KDE-Accepted-GPL` alternative remains documented in the source;
  OBS RPMLint did not recognize that additional identifier.
- The release workflow checks all active OBS target results, exact source
  checksums, RPMLint summaries and the signed release RPM. A valid `.changes`
  file prevents reproducibility failures during OBS builds.

These are shared packaging practices. Third-party Python RPM maintenance and
native standalone applications remain outside the pure-QML package builder.
