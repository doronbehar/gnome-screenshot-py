{
  lib,
  python3Packages,
  glib,
  gobject-introspection,
  wrapGAppsNoGuiHook,
  gitignoreSource,
}:

python3Packages.buildPythonApplication {
  pname = "gnome-screenshot-py";
  version = "0.1.0";
  pyproject = true;

  src = gitignoreSource ./.;

  build-system = [ python3Packages.setuptools ];
  dependencies = [ python3Packages.pygobject3 ];

  # PyGObject needs the GI typelibs at runtime; the hooks put them on
  # GI_TYPELIB_PATH and wrap the entry point with it.
  nativeBuildInputs = [
    gobject-introspection
    wrapGAppsNoGuiHook
  ];
  buildInputs = [ glib ];

  # The only meaningful test needs a live gnome-shell session on a seat.
  doCheck = false;
  pythonImportsCheck = [ "gnome_screenshot_py" ];

  meta = {
    description = "Minimal gnome-screenshot CLI stand-in built on the XDG desktop portal";
    mainProgram = "gnome-screenshot";
    platforms = lib.platforms.linux;
    license = lib.licenses.mit;
  };
}
