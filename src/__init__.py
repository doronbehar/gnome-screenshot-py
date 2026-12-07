"""gnome-screenshot's CLI, reimplemented on top of the XDG desktop portal.

gnome-screenshot drove ``org.gnome.Shell.Screenshot`` directly: ``SelectArea``
to rubber-band a region, then ``ScreenshotArea`` to write the pixels. GNOME 49
(gnome-shell MR 3760) refuses those methods outright -- every one of them
answers ``AccessDenied`` -- and upstream archived the project, so nixpkgs is
dropping it. The portal is what is left.

The portal replies asynchronously, on a ``Response`` signal unicast to the
calling connection. That is why a shell script cannot do this: a one-shot
``gdbus call`` has already disconnected by the time the user picks a region,
and the signal reaches no one -- not even a bus monitor. Holding the
connection open for the whole exchange is the entire reason this is a program
rather than a one-liner.
"""

import argparse
import os
import shutil
import sys
import time
from urllib.parse import unquote, urlparse

import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib  # noqa: E402  (must follow require_version)

PORTAL_NAME = "org.freedesktop.portal.Desktop"
PORTAL_PATH = "/org/freedesktop/portal/desktop"
REQUEST_IFACE = "org.freedesktop.portal.Request"
SCREENSHOT_IFACE = "org.freedesktop.portal.Screenshot"

SHELL_NAME = "org.gnome.Shell"
SHELL_PATH = "/org/gnome/Shell"

__version__ = "0.1.0"

RESPONSE_OK = 0
RESPONSE_CANCELLED = 1


def wait_for_overview(bus):
    """Block for as long as gnome-shell's overview is on screen.

    The portal's screenshot UI needs gnome-shell's modal grab, and the app
    picker is still holding it when a .desktop entry's program starts. Firing
    the request too early loses the overlay, so gate on the Shell's own state
    rather than guessing at a sleep.

    The wait is deliberately unbounded. An overview that stays open is one the
    user is still looking at, and Esc closes it.
    """
    while True:
        reply = bus.call_sync(
            SHELL_NAME,
            SHELL_PATH,
            "org.freedesktop.DBus.Properties",
            "Get",
            GLib.Variant("(ss)", (SHELL_NAME, "OverviewActive")),
            GLib.VariantType("(v)"),
            Gio.DBusCallFlags.NONE,
            -1,
            None,
        )
        if not reply.unpack()[0]:
            return
        time.sleep(0.05)


def request_screenshot(bus, interactive, modal=True):
    """Ask the portal for a screenshot and wait for its Response signal."""
    token = f"gnome_screenshot_py_{os.getpid()}"
    sender = bus.get_unique_name().lstrip(":").replace(".", "_")
    request_path = f"{PORTAL_PATH}/request/{sender}/{token}"

    loop = GLib.MainLoop()
    answer = {}

    def on_response(_conn, _sender, _path, _iface, _signal, params):
        answer["code"], answer["results"] = params.unpack()
        loop.quit()

    # Subscribe before calling: the portal may answer before the method call
    # returns, and the signal is not replayed.
    subscription = bus.signal_subscribe(
        PORTAL_NAME,
        REQUEST_IFACE,
        "Response",
        request_path,
        None,
        Gio.DBusSignalFlags.NONE,
        on_response,
    )

    options = {"handle_token": GLib.Variant("s", token)}
    if modal:
        options["modal"] = GLib.Variant("b", True)
    if interactive:
        options["interactive"] = GLib.Variant("b", True)

    try:
        reply = bus.call_sync(
            PORTAL_NAME,
            PORTAL_PATH,
            SCREENSHOT_IFACE,
            "Screenshot",
            GLib.Variant("(sa{sv})", ("", options)),
            GLib.VariantType("(o)"),
            Gio.DBusCallFlags.NONE,
            -1,
            None,
        )
        granted_path = reply.unpack()[0]
        if granted_path != request_path:
            # handle_token is supposed to determine the path. If it ever does
            # not, say so loudly: silently waiting on the wrong path would
            # hang forever.
            raise RuntimeError(
                "portal returned request path "
                f"{granted_path!r}, expected {request_path!r}"
            )
        loop.run()
    finally:
        bus.signal_unsubscribe(subscription)

    return answer["code"], answer["results"]


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="gnome-screenshot",
        description="Take a screenshot through the XDG desktop portal",
    )
    parser.add_argument(
        "-a",
        "--area",
        action="store_true",
        help="grab an area of the screen instead of the entire screen",
    )
    parser.add_argument(
        "-f",
        "--file",
        metavar="FILENAME",
        help="move the capture to FILENAME after the desktop has saved it elsewhere",
    )
    parser.add_argument(
        "-V",
        "--version",
        action="version",
        version=f"gnome-screenshot-py {__version__}",
    )
    args = parser.parse_args(argv)

    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    wait_for_overview(bus)

    code, results = request_screenshot(bus, interactive=args.area)

    if code == RESPONSE_CANCELLED:
        print("Screenshot cancelled.", file=sys.stderr)
        return 1
    if code != RESPONSE_OK:
        print(f"Portal screenshot request failed (response code {code}).", file=sys.stderr)
        return 1

    if "uri" not in results:
        print(
            f"portal answered success but sent no uri: {results!r}",
            file=sys.stderr,
        )
        return 1

    source = unquote(urlparse(results["uri"]).path)

    # Move semantics, as mv(1) has them: a rename where that works, a copy
    # across filesystems where it does not. Nothing is looked up and nothing
    # is promised - the desktop decides where a capture first lands, and
    # whatever else is watching that directory is the caller's business. If
    # the capture is already gone, this raises and says so.
    if args.file is not None:
        shutil.move(source, args.file)
        source = args.file

    print(source)

    return 0


def entry():
    sys.exit(main())
