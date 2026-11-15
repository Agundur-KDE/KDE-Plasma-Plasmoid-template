Name:           myplasmoid
Version:        0.1
Release:        1
Summary:        A KDE Plasma 6 widget
License:        GPL-2.0-only OR GPL-3.0-only OR LicenseRef-KDE-Accepted-GPL
URL:            https://github.com/Agundur-KDE/KDE-Plasma-Plasmoid-template
Source0:        myplasmoid-%{version}.tar.gz
BuildArch:      noarch
BuildRequires:  gettext-tools
Requires:       plasma6-workspace
Requires:       libplasma6-components
Requires:       qt6-declarative-imports
Requires:       kf6-kirigami-imports
Requires:       kf6-kcmutils-imports

%description
A pure-QML KDE Plasma widget. Adapt this description and runtime dependencies
for the modules imported by your widget.

%prep
%setup -q

%build
for po in translate/*/*.po; do
    lang=$(basename "$(dirname "$po")")
    mkdir -p "locale/$lang/LC_MESSAGES"
    msgfmt --check --check-format -o "locale/$lang/LC_MESSAGES/plasma_applet_de.agundur.myplasmoid.mo" "$po"
done

%install
widget=%{buildroot}%{_datadir}/plasma/plasmoids/de.agundur.myplasmoid
mkdir -p "$widget"
cp -a package/metadata.json package/contents LICENSE LICENSES NOTICE.md "$widget/"
cp -a locale "$widget/contents/"
mkdir -p %{buildroot}%{_datadir}/locale
cp -a locale/. %{buildroot}%{_datadir}/locale/

%files
%license LICENSE LICENSES NOTICE.md
%doc README.md
%dir %{_datadir}/plasma
%dir %{_datadir}/plasma/plasmoids
%{_datadir}/plasma/plasmoids/de.agundur.myplasmoid/
%{_datadir}/locale/*/LC_MESSAGES/plasma_applet_de.agundur.myplasmoid.mo
