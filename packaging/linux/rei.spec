Name: rei-browser
Version: %{rei_version}
Release: 1
Summary: Rei web browser
License: MPL-2.0
URL: https://github.com/14vrm/rei-browser
ExclusiveArch: x86_64
Requires: gtk3, dbus-glib, libXt, libX11, libXcomposite, libXdamage, libXrandr, libXrender, alsa-lib, libpulse, libdrm, mesa-libgbm
%global debug_package %{nil}
%global __strip /bin/true

%description
Rei Browser with vertical tabs and workspaces.

%install
mkdir -p "%{buildroot}"
cp -a "%{rei_payload}/usr" "%{buildroot}/"

%files
/usr/bin/rei
/usr/lib/rei
/usr/share/applications/rei.desktop
/usr/share/icons/hicolor/scalable/apps/rei.svg
