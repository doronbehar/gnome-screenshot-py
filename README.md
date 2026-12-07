# gnome-screenshot-py

A stand-in for `gnome-screenshot`, for the scripts that still call it.

## Why

[`gnome-screenshot` does not work on current GNOME](https://www.omgubuntu.co.uk/2025/10/gnome-screenshot-app-no-longer-works-in-gnome-49), and it is not coming back.
Its own maintainers [retired it](https://gitlab.gnome.org/GNOME/gnome-screenshot/-/issues/262) in favour of [the screenshot tool GNOME now ships built in](https://release.gnome.org/42/), and GNOME 49 [withdrew the private interface](https://gitlab.gnome.org/GNOME/gnome-shell/-/merge_requests/3760) it used to capture the screen.
Every way it had of grabbing pixels is now refused, so running it simply fails.

The built-in replacement is reached by pressing a key, not by running a command, which leaves scripts with nothing to call.
This program fills that gap.
It asks the desktop to take a screenshot, the same way a sandboxed application would, and writes the result where it was told to.

## Usage

Not all `gnome-screenshot`'s original flags are implemented:

```sh
usage: gnome-screenshot [-h] [-a] [-f FILENAME] [-V]

Take a screenshot through the XDG desktop portal, implementing the subset of
gnome-screenshot's command line that was in use. The desktop takes and saves
the capture itself, into a location of its own choosing; this program moves it
if asked, and prints where it ended up.

options:
  -h, --help           show this help message and exit
  -a, --area           grab an area of the screen instead of the entire screen
  -f, --file FILENAME  move the capture here after the desktop has saved it
                       elsewhere; the resulting path is printed either way
  -V, --version        show program's version number and exit
```

`--area` brings up GNOME's own screenshot UI, which is where the region gets selected.
Without it the whole screen is captured.
Nothing is ever saved to `--file` directly - the desktop takes the capture and [saves it to `${XDG_PICTURES_DIR}/Screenshots/`](https://discourse.gnome.org/t/feature-request-change-screenshot-directory/14001/), and only then is it moved to the path `--file` names.
Either way the final path is printed.

GNOME always writes PNG, and the portal gives no say in the matter.
The extension given to `--file` changes nothing, since the capture is moved and never converted, so `--file=shot.jpg` leaves a PNG sitting behind a misleading name.

There is no save dialog, since this tool is meant for scripting in the first place.
There is no `--window` since that can be chosen by the user when `--area` is used.
`--clipboard` is too removed, since a scripted usage can copy the contents of the `--file` argument.
`--delay` is not needed too for scripted usage, naturally.
`--border-effect` is not implemented as well, since it is useless for me, but PRs are welcome.

## Installing

An ordinary Python package, needing PyGObject.
Nix files are included: the flake exposes `packages.default` and an `overlays.default`, and `default.nix` offers the same through flake-compat.
