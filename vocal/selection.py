import time

from AppKit import NSPasteboard, NSPasteboardTypeString
from Quartz import (
    CGEventCreateKeyboardEvent,
    CGEventPost,
    CGEventSourceFlagsState,
    CGEventSetFlags,
    kCGEventFlagMaskAlternate,
    kCGEventFlagMaskCommand,
    kCGEventSourceStateHIDSystemState,
    kCGHIDEventTap,
)

KEY_C = 8


def _post_copy() -> None:
    for down in (True, False):
        event = CGEventCreateKeyboardEvent(None, KEY_C, down)
        # Set flags explicitly so a still-held Option key is not included.
        CGEventSetFlags(event, kCGEventFlagMaskCommand)
        CGEventPost(kCGHIDEventTap, event)


def _wait_option_released(timeout: float = 0.8) -> None:
    """The hotkey fires while Option is still held. Copy only after it is released."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if not CGEventSourceFlagsState(kCGEventSourceStateHIDSystemState) & kCGEventFlagMaskAlternate:
            return
        time.sleep(0.01)


def _read(pb) -> str | None:
    """Read clipboard text. Clipboard managers can swap the contents mid-read, which raises."""
    for _ in range(3):
        try:
            return pb.stringForType_(NSPasteboardTypeString)
        except Exception:
            time.sleep(0.02)
    return None


def get_selection() -> str:
    """Copy the current selection with Cmd-C, read it, and restore the clipboard text."""
    pb = NSPasteboard.generalPasteboard()
    previous = _read(pb)
    before = pb.changeCount()
    _wait_option_released()
    _post_copy()
    deadline = time.time() + 0.4
    while pb.changeCount() == before and time.time() < deadline:
        time.sleep(0.01)
    if pb.changeCount() == before:
        return ""
    text = _read(pb) or ""
    if previous is not None:
        pb.clearContents()
        pb.setString_forType_(previous, NSPasteboardTypeString)
    return text
