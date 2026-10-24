import math

import objc
from AppKit import (
    NSBezelStyleRounded,
    NSBezierPath,
    NSButton,
    NSColor,
    NSFont,
    NSImage,
    NSMakeRect,
    NSSlider,
    NSTextField,
    NSTextAlignmentRight,
    NSView,
)
from Foundation import NSObject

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

    def readClicked_(self, sender):
        sender.window() and sender.enclosingMenuItem().menu().cancelTracking()
        self.app.read()

    def stopClicked_(self, sender):
        self.app.engine.stop()


def build_view(app, speed: float):
    controls = Controls.alloc().initWithApp_(app)
    view = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, WIDTH, 96))

    view.addSubview_(_label("Speed", 14, 74, 80))
    controls.speed_label = _label(f"{speed:g}x", WIDTH - 74, 74, 60, NSTextAlignmentRight, secondary=False)
    view.addSubview_(controls.speed_label)

    slider = NSSlider.alloc().initWithFrame_(NSMakeRect(14, 50, WIDTH - 28, 22))
    slider.setMinValue_(SPEED_MIN)
    slider.setMaxValue_(SPEED_MAX)
    slider.setNumberOfTickMarks_(int((SPEED_MAX - SPEED_MIN) / SPEED_STEP) + 1)
    slider.setAllowsTickMarkValuesOnly_(True)
    slider.setDoubleValue_(speed)
    slider.setContinuous_(True)
    slider.setTarget_(controls)
    slider.setAction_("speedChanged:")
    view.addSubview_(slider)

    for title, x, action in (("Read Selection", 14, "readClicked:"), ("Stop", 144, "stopClicked:")):
        button = NSButton.alloc().initWithFrame_(NSMakeRect(x, 12, 122, 28))
        button.setTitle_(title)
        button.setBezelStyle_(NSBezelStyleRounded)
        button.setTarget_(controls)
        button.setAction_(action)
        view.addSubview_(button)

    return view, controls
