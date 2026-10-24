import math
import threading

import objc
from AppKit import (
    NSBezelStyleRounded,
    NSBezierPath,
    NSButton,
    NSButtonTypeSwitch,
    NSColor,
    NSFont,
    NSImage,
    NSMakeRect,
    NSSlider,
    NSTextField,
    NSTextAlignmentRight,
    NSView,
    NSWindow,
    NSWindowStyleMaskClosable,
    NSWindowStyleMaskTitled,
    NSBackingStoreBuffered,
    NSIndexSet,
    NSScrollView,
    NSTableColumn,
    NSTableView,
    NSTextAlignmentCenter,
)
from Foundation import NSObject
from PyObjCTools import AppHelper

from . import login

WIDTH = 280
SPEED_MIN, SPEED_MAX, SPEED_STEP = 0.5, 3.0, 0.25

# (id, name, accent, sex)
VOICES = [
    ("af_heart", "Heart", "US", "F"),
    ("af_bella", "Bella", "US", "F"),
    ("af_nicole", "Nicole", "US", "F"),
    ("af_sarah", "Sarah", "US", "F"),
    ("af_sky", "Sky", "US", "F"),
    ("am_adam", "Adam", "US", "M"),
    ("am_michael", "Michael", "US", "M"),
    ("bf_emma", "Emma", "UK", "F"),
    ("bf_isabella", "Isabella", "UK", "F"),
    ("bm_george", "George", "UK", "M"),
    ("bm_lewis", "Lewis", "UK", "M"),
]

BARS, BAR_W, BAR_GAP, ICON_H = 5, 2.0, 1.75, 18.0
IDLE_HEIGHTS = [0.35, 0.65, 1.0, 0.65, 0.35]


def icon(state: str, phase: float = 0.0):
    """Template image of five rounded bars. Animated while speaking, faded while loading."""
    if state == "speaking":
        heights = [0.3 + 0.7 * abs(math.sin(phase + i * 0.9)) for i in range(BARS)]
    elif state == "loading":
        heights = [0.3] * BARS
    else:
        heights = IDLE_HEIGHTS
    alpha = 0.4 if state == "loading" else 1.0
    width = BARS * BAR_W + (BARS - 1) * BAR_GAP

    def draw(rect):
        NSColor.colorWithCalibratedWhite_alpha_(0.0, alpha).setFill()
        for i, h in enumerate(heights):
            bar_h = max(BAR_W, h * (ICON_H - 2))
            x = i * (BAR_W + BAR_GAP)
            path = NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
                NSMakeRect(x, (ICON_H - bar_h) / 2, BAR_W, bar_h), BAR_W / 2, BAR_W / 2
            )
            path.fill()
        return True

    image = NSImage.imageWithSize_flipped_drawingHandler_((width, ICON_H), False, draw)
    image.setTemplate_(True)
    return image


def voice_title(voice_id: str) -> str:
    _, name, accent, sex = next(v for v in VOICES if v[0] == voice_id)
    return f"{name}  ({accent} {sex})"


def voice_name(voice_id: str) -> str:
    return next(v[1] for v in VOICES if v[0] == voice_id)


def voice_label(voice_id: str) -> str:
    _, name, _, sex = next(v for v in VOICES if v[0] == voice_id)
    return f"{name}  ({sex})"


def _label(text, x, y, w, align=None, secondary=True):
    field = NSTextField.labelWithString_(text)
    field.setFrame_(NSMakeRect(x, y, w, 16))
    field.setFont_(NSFont.systemFontOfSize_(12))
    if secondary:
        field.setTextColor_(NSColor.secondaryLabelColor())
    if align is not None:
        field.setAlignment_(align)
    return field


class Controls(NSObject):
    def initWithApp_(self, app):
        self = objc.super(Controls, self).init()
        self.app = app
        return self

    def speedChanged_(self, sender):
        speed = round(sender.doubleValue() / SPEED_STEP) * SPEED_STEP
        self.speed_label.setStringValue_(f"{speed:g}x")
        self.app.set_speed(speed)

    def toggleClicked_(self, sender):
        if self.app.engine.speaking():
            self.app.engine.stop()
            self.set_speaking(False)
            return
        sender.window() and sender.enclosingMenuItem().menu().cancelTracking()
        self.app.read()

    def set_speaking(self, speaking: bool):
        self.toggle.setTitle_("Stop" if speaking else "Read Selection")
        self.toggle.setBezelColor_(NSColor.controlAccentColor() if speaking else None)


def build_view(app, speed: float):
    controls = Controls.alloc().initWithApp_(app)
    view = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, WIDTH, 104))

    view.addSubview_(_label("Speed", 14, 82, 80))
    controls.speed_label = _label(f"{speed:g}x", WIDTH - 74, 82, 60, NSTextAlignmentRight, secondary=False)
    view.addSubview_(controls.speed_label)

    slider = NSSlider.alloc().initWithFrame_(NSMakeRect(14, 62, WIDTH - 28, 22))
    slider.setMinValue_(SPEED_MIN)
    slider.setMaxValue_(SPEED_MAX)
    slider.setNumberOfTickMarks_(int((SPEED_MAX - SPEED_MIN) / SPEED_STEP) + 1)
    slider.setAllowsTickMarkValuesOnly_(True)
    slider.setDoubleValue_(speed)
    slider.setContinuous_(True)
    slider.setTarget_(controls)
    slider.setAction_("speedChanged:")
    view.addSubview_(slider)

    controls.toggle = NSButton.alloc().initWithFrame_(NSMakeRect(14, 34, WIDTH - 28, 28))
    controls.toggle.setBezelStyle_(NSBezelStyleRounded)
    controls.toggle.setTarget_(controls)
    controls.toggle.setAction_("toggleClicked:")
    controls.set_speaking(False)
    view.addSubview_(controls.toggle)

    hint = _label("Option-Esc reads the selection in any app", 14, 12, WIDTH - 28)
    hint.setFont_(NSFont.systemFontOfSize_(11))
    hint.setAlignment_(NSTextAlignmentCenter)
    view.addSubview_(hint)

    return view, controls


class SettingsControls(NSObject):
    def initWithApp_(self, app):
        self = objc.super(SettingsControls, self).init()
        self.app = app
        self.labels = {}
        return self

    def numberOfRowsInTableView_(self, table):
        return len(VOICES)

    def tableView_objectValueForTableColumn_row_(self, table, column, row):
        return voice_title(VOICES[row][0])

    def voiceClicked_(self, table):
        row = table.clickedRow()
        if row >= 0:
            self.app.select_voice(VOICES[row][0], preview=True)

    def show_voice(self, voice_id):
        row = next(i for i, v in enumerate(VOICES) if v[0] == voice_id)
        self.voice_table.selectRowIndexes_byExtendingSelection_(NSIndexSet.indexSetWithIndex_(row), False)
        self.voice_table.scrollRowToVisible_(row)

    def loginToggled_(self, sender):
        wanted = bool(sender.state())
        sender.setEnabled_(False)

        def work():
            ok = login.set_enabled(wanted)
            AppHelper.callAfter(self.login_done, sender, ok, wanted)

        threading.Thread(target=work, daemon=True).start()

    def login_done(self, sender, ok, wanted):
        sender.setState_(1 if (wanted if ok else not wanted) else 0)
        sender.setEnabled_(True)

    def refresh_login(self):
        self.login_check.setState_(1 if login.enabled() else 0)

    def editReplacements_(self, sender):
        self.app.open_replacements()

    def optionToggled_(self, sender):
        self.app.set_option(CHECKBOXES[sender.tag()][0], bool(sender.state()))

    def pauseChanged_(self, sender):
        seconds = round(sender.doubleValue() / PAUSE_STEP) * PAUSE_STEP
        key = PAUSE_KEYS[sender.tag()]
        self.labels[key].setStringValue_(f"{seconds:.2f}s")
        self.app.set_option(key, seconds)


PAUSE_STEP = 0.05
# (setting key, title)
CHECKBOXES = [
    ("skip_symbols", "Skip symbols, emoji and markdown"),
    ("short_links", "Read links as the domain only"),
    ("units", "Say units and ranges in full (kHz, MB, 3–5)"),
    ("use_replacements", "Apply my replacements file"),
]
PAUSE_KEYS = ["sentence_pause", "paragraph_pause"]
# (key, title, max seconds)
PAUSES = [("sentence_pause", "Pause between sentences", 0.8), ("paragraph_pause", "Pause between paragraphs", 1.5)]


def build_settings_window(app, cfg):
    """Separate window for pacing options, so the menu bar dropdown stays small."""
    controls = SettingsControls.alloc().initWithApp_(app)
    width, row = 320, 56
    voices_h = 176
    height = 92 + 24 * len(CHECKBOXES) + row * len(PAUSES) + voices_h + 28
    window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
        NSMakeRect(0, 0, width, height),
        NSWindowStyleMaskTitled | NSWindowStyleMaskClosable,
        NSBackingStoreBuffered,
        False,
    )
    window.setTitle_("Vocal Settings")
    window.setReleasedWhenClosed_(False)
    window.center()
    view = window.contentView()
    view.addSubview_(_label("Voice (click to hear)", 16, height - 36, width - 32))
    scroll = NSScrollView.alloc().initWithFrame_(NSMakeRect(16, height - 36 - voices_h + 4, width - 32, voices_h - 8))
    scroll.setHasVerticalScroller_(True)
    scroll.setBorderType_(1)
    table = NSTableView.alloc().initWithFrame_(scroll.bounds())
    column = NSTableColumn.alloc().initWithIdentifier_("voice")
    column.setWidth_(width - 56)
    table.addTableColumn_(column)
    table.setHeaderView_(None)
    table.setRowHeight_(22)
    table.setDataSource_(controls)
    table.setTarget_(controls)
    table.setAction_("voiceClicked:")
    scroll.setDocumentView_(table)
    view.addSubview_(scroll)
    controls.voice_table = table
    controls.show_voice(cfg["voice"])

    for i, (key, title, maximum) in enumerate(PAUSES):
        y = height - 20 - voices_h - 28 - row * (i + 1) + 14
        view.addSubview_(_label(title, 16, y + 28, width - 100))
        controls.labels[key] = _label(f"{cfg[key]:.2f}s", width - 76, y + 28, 60, NSTextAlignmentRight, secondary=False)
        view.addSubview_(controls.labels[key])
        slider = NSSlider.alloc().initWithFrame_(NSMakeRect(16, y, width - 32, 22))
        slider.setMinValue_(0.0)
        slider.setMaxValue_(maximum)
        slider.setDoubleValue_(cfg[key])
        slider.setTag_(i)
        slider.setContinuous_(True)
        slider.setTarget_(controls)
        slider.setAction_("pauseChanged:")
        view.addSubview_(slider)
    for i, (key, title) in enumerate(CHECKBOXES):
        check = NSButton.alloc().initWithFrame_(NSMakeRect(16, 48 + 24 * (len(CHECKBOXES) - 1 - i), width - 32, 22))
        check.setButtonType_(NSButtonTypeSwitch)
        check.setTitle_(title)
        check.setState_(1 if cfg[key] else 0)
        check.setTag_(i)
        check.setTarget_(controls)
        check.setAction_("optionToggled:")
        view.addSubview_(check)
    login_check = NSButton.alloc().initWithFrame_(NSMakeRect(16, 48 + 24 * len(CHECKBOXES), width - 32, 22))
    login_check.setButtonType_(NSButtonTypeSwitch)
    login_check.setTarget_(controls)
    login_check.setAction_("loginToggled:")
    if login.available():
        login_check.setTitle_("Launch Vocal at login")
    else:
        login_check.setTitle_("Launch at login (run scripts/build_app.sh first)")
        login_check.setEnabled_(False)
    view.addSubview_(login_check)
    controls.login_check = login_check

    edit = NSButton.alloc().initWithFrame_(NSMakeRect(16, 12, width - 32, 28))
    edit.setBezelStyle_(NSBezelStyleRounded)
    edit.setTitle_("Edit Replacements & Units…")
    edit.setTarget_(controls)
    edit.setAction_("editReplacements:")
    view.addSubview_(edit)
    return window, controls
