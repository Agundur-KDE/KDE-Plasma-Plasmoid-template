FROM opensuse/tumbleweed

RUN zypper --non-interactive install \
      git gcc-c++ python3 cmake kf6-extra-cmake-modules kf6-ki18n-devel kf6-kconfig-devel \
      kf6-kcmutils-devel qt6-quick-devel qt6-test-devel qt6-quicktest-devel \
      kf6-kirigami-imports kf6-kcmutils-imports libplasma6-components \
      qt6-declarative-imports gettext-tools fdupes kf6-filesystem ShellCheck rpm-build dpkg \
      dbus-1 xorg-x11-server-Xvfb plasma6-sdk \
    && zypper clean --all
