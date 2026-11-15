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
