"""Display enumeration and cursor position: Quartz on macOS, Win32 on Windows,
mss + libX11 on Linux.

Wayland has no X11 injection/capture path here: on a Wayland session $DISPLAY
is typically unset and both list_displays() and cursor_position() report it
clearly instead of falling through to Quartz (which only exists on macOS).
"""

from __future__ import annotations

import ctypes
import os
import sys

from ..types import DisplayGeometry


def _quartz():
    import Quartz  # noqa: N813

    return Quartz


def _list_displays_quartz() -> list[DisplayGeometry]:
    Q = _quartz()
    err, ids, count = Q.CGGetActiveDisplayList(16, None, None)
    if err:
        return []
    main = Q.CGMainDisplayID()
    out = []
    for did in list(ids)[:count]:
        b = Q.CGDisplayBounds(did)
        mode = Q.CGDisplayCopyDisplayMode(did)
        scale = 1.0
        if mode is not None and Q.CGDisplayModeGetWidth(mode):
            scale = Q.CGDisplayModeGetPixelWidth(mode) / Q.CGDisplayModeGetWidth(mode)
        out.append(
            DisplayGeometry(
                display_id=int(did),
                x=float(b.origin.x),
                y=float(b.origin.y),
                width_pt=float(b.size.width),
                height_pt=float(b.size.height),
                scale=float(scale),
                is_main=int(did) == int(main),
            )
        )
    out.sort(key=lambda d: (not d.is_main, d.x, d.y))
    return out


def _cursor_position_quartz() -> tuple[float, float]:
    Q = _quartz()
    p = Q.CGEventGetLocation(Q.CGEventCreate(None))
    return float(p.x), float(p.y)


def _list_displays_linux() -> list[DisplayGeometry]:
    """Enumerate X11 outputs with mss. monitors[0] is the all-monitors root;
    the entries after it are individual outputs with left/top/width/height."""
    try:
        import mss
        from mss.exception import ScreenShotError
    except ImportError as exc:
        raise RuntimeError("mss is not installed; cannot enumerate Linux displays") from exc
    try:
        with mss.mss() as sct:
            monitors = list(sct.monitors)
    except ScreenShotError as exc:
        raise RuntimeError(
            f"cannot enumerate X11 displays: {exc} (is $DISPLAY set and an X server running?)"
        ) from exc
    if len(monitors) < 2:
        raise RuntimeError("no X11 monitors found (is $DISPLAY set and an X server running?)")
    out = []
    for index, mon in enumerate(monitors[1:], start=1):
        left = int(mon.get("left", 0))
        top = int(mon.get("top", 0))
        width = int(mon.get("width", 0))
        height = int(mon.get("height", 0))
        if width <= 0 or height <= 0:
            continue
        is_primary = left == 0 and top == 0 and not any(
            int(m.get("left", 0)) == 0 and int(m.get("top", 0)) == 0
            for m in monitors[1:index]
        )
        out.append(
            DisplayGeometry(
                display_id=index,
                x=float(left),
                y=float(top),
                width_pt=float(width),
                height_pt=float(height),
                scale=1.0,
                is_main=is_primary,
            )
        )
    out.sort(key=lambda d: (not d.is_main, d.x, d.y))
    if not out:
        raise RuntimeError("no usable X11 monitors found")
    return out


def _cursor_position_linux() -> tuple[float, float]:
    """Query the X11 pointer position through libX11's XQueryPointer."""
    display_name = os.environ.get("DISPLAY")
    if not display_name:
        raise RuntimeError("no $DISPLAY set; cannot query the X11 pointer")
    try:
        X11 = ctypes.CDLL("libX11.so.6")
    except OSError as exc:
        raise RuntimeError(f"libX11 is not available: {exc}") from exc
    X11.XOpenDisplay.argtypes = [ctypes.c_char_p]
    X11.XOpenDisplay.restype = ctypes.c_void_p
    X11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
    X11.XDefaultRootWindow.restype = ctypes.c_ulong
    X11.XQueryPointer.argtypes = [
        ctypes.c_void_p,
        ctypes.c_ulong,
        ctypes.POINTER(ctypes.c_ulong),
        ctypes.POINTER(ctypes.c_ulong),
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_uint),
    ]
    X11.XQueryPointer.restype = ctypes.c_int
    X11.XFlush.argtypes = [ctypes.c_void_p]
    X11.XFlush.restype = None
    X11.XCloseDisplay.argtypes = [ctypes.c_void_p]
    X11.XCloseDisplay.restype = ctypes.c_int

    dpy = X11.XOpenDisplay(display_name.encode("ascii"))
    if not dpy:
        raise RuntimeError(f"cannot open X11 display {display_name!r}")
    try:
        root = X11.XDefaultRootWindow(dpy)
        root = ctypes.c_ulong(root)
        root_child = ctypes.c_ulong()
        win_child = ctypes.c_ulong()
        root_x = ctypes.c_int()
        root_y = ctypes.c_int()
        win_x = ctypes.c_int()
        win_y = ctypes.c_int()
        mask = ctypes.c_uint()
        ok = X11.XQueryPointer(
            dpy,
            root,
            ctypes.byref(root_child),
            ctypes.byref(win_child),
            ctypes.byref(root_x),
            ctypes.byref(root_y),
            ctypes.byref(win_x),
            ctypes.byref(win_y),
            ctypes.byref(mask),
        )
        X11.XFlush(dpy)
        if not ok:
            raise RuntimeError("XQueryPointer failed")
        return float(root_x.value), float(root_y.value)
    finally:
        X11.XCloseDisplay(dpy)


def list_displays() -> list[DisplayGeometry]:
    if sys.platform == "win32":
        from .displays_win import list_displays as _win_list

        return _win_list()
    if sys.platform.startswith("linux"):
        return _list_displays_linux()
    return _list_displays_quartz()


def cursor_position() -> tuple[float, float]:
    if sys.platform == "win32":
        from .displays_win import cursor_position as _win_cursor

        return _win_cursor()
    if sys.platform.startswith("linux"):
        return _cursor_position_linux()
    return _cursor_position_quartz()


def display_at(x: float, y: float, displays: list[DisplayGeometry] | None = None) -> DisplayGeometry | None:
    for d in displays or list_displays():
        if d.x <= x < d.x + d.width_pt and d.y <= y < d.y + d.height_pt:
            return d
    return None


def pick_display(index: int = 0) -> DisplayGeometry:
    """index 0 = display under the cursor; 1..N = sorted list (main first)."""
    displays = list_displays()
    if not displays:
        raise RuntimeError("no active display: the screen is asleep or locked, wake it and retry")
    if index > 0:
        return displays[min(index, len(displays)) - 1]
    x, y = cursor_position()
    return display_at(x, y, displays) or displays[0]
