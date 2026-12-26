Name:           myplasmoid
Version:        0.1
Release:        1
Summary:        A KDE Plasma 6 widget
# Both SPDX alternatives are offered by the template source declarations.
License:        GPL-2.0-only OR GPL-3.0-only
URL:            https://github.com/Agundur-KDE/KDE-Plasma-Plasmoid-template
Source0:        myplasmoid-%{version}.tar.gz
BuildArch:      noarch
BuildRequires:  fdupes
BuildRequires:  gettext-tools
BuildRequires:  kf6-filesystem
BuildRequires:  python3
Requires:       plasma6-workspace
Requires:       kf6-filesystem
Requires:       qt6-declarative-imports
Requires:       kf6-kirigami-imports
Requires:       kf6-kcmutils-imports

%description
A pure-QML KDE Plasma widget. Adapt this description and runtime dependencies
for the modules imported by your widget.

%prep
%setup -q

%build
shopt -s nullglob
for po in translate/*/*.po; do
    lang=$(basename "$(dirname "$po")")
    test "$(basename "$po")" = plasma_applet_de.agundur.myplasmoid.po
    mkdir -p "locale/$lang/LC_MESSAGES"
    msgfmt --check --check-format -o "locale/$lang/LC_MESSAGES/plasma_applet_de.agundur.myplasmoid.mo" "$po"
done

%install
widget=%{buildroot}%{_datadir}/plasma/plasmoids/de.agundur.myplasmoid
mkdir -p "$widget"
cp -a package/metadata.json package/contents "$widget/"
mkdir -p %{buildroot}%{_datadir}/locale
if [ -d "$widget/contents/locale" ]; then
    cp -a "$widget/contents/locale/." %{buildroot}%{_datadir}/locale/
    rm -r "$widget/contents/locale"
fi
if [ -d locale ]; then
    cp -a locale/. %{buildroot}%{_datadir}/locale/
fi
if find %{buildroot}%{_datadir}/locale -name '*.mo' -print -quit | grep -q .; then
    %find_lang plasma_applet_de.agundur.myplasmoid
else
    touch plasma_applet_de.agundur.myplasmoid.lang
fi

license_dir=%{buildroot}%{_defaultlicensedir}/%{name}
mkdir -p "$license_dir"
cp -a LICENSE LICENSES NOTICE.md "$license_dir/"
%fdupes "$license_dir"
%fdupes "$widget"

%check
python3 -B scripts/validate-metadata.py %{buildroot}%{_datadir}/plasma/plasmoids/de.agundur.myplasmoid/metadata.json
python3 -B scripts/validate-widget-payload.py . %{buildroot}%{_datadir}/plasma/plasmoids/de.agundur.myplasmoid %{buildroot}%{_datadir}/locale

%files -f plasma_applet_de.agundur.myplasmoid.lang
%license %{_defaultlicensedir}/%{name}/
%doc README.md
%{_datadir}/plasma/plasmoids/de.agundur.myplasmoid/

%changelog
