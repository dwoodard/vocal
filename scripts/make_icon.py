"""Render the Vocal app icon (rounded square with five bars) to a 1024px PNG."""
import sys

from AppKit import (
    NSBezierPath,
    NSBitmapImageRep,
    NSColor,
    NSGradient,
    NSGraphicsContext,
    NSMakeRect,
    NSPNGFileType,
)

SIZE = 1024
HEIGHTS = [0.30, 0.55, 0.85, 0.55, 0.30]

rep = NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(
    None, SIZE, SIZE, 8, 4, True, False, "NSCalibratedRGBColorSpace", 0, 0
)
NSGraphicsContext.saveGraphicsState()
NSGraphicsContext.setCurrentContext_(NSGraphicsContext.graphicsContextWithBitmapImageRep_(rep))

margin = 100
body = NSMakeRect(margin, margin, SIZE - 2 * margin, SIZE - 2 * margin)
path = NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(body, 180, 180)
NSGradient.alloc().initWithStartingColor_endingColor_(
    NSColor.colorWithCalibratedRed_green_blue_alpha_(0.36, 0.30, 0.95, 1),
    NSColor.colorWithCalibratedRed_green_blue_alpha_(0.62, 0.25, 0.85, 1),
).drawInBezierPath_angle_(path, -60)

NSColor.whiteColor().setFill()
bar_w, gap = 66, 44
total = len(HEIGHTS) * bar_w + (len(HEIGHTS) - 1) * gap
x = (SIZE - total) / 2
for h in HEIGHTS:
    bar_h = h * (SIZE - 2 * margin) * 0.8
    NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
        NSMakeRect(x, (SIZE - bar_h) / 2, bar_w, bar_h), bar_w / 2, bar_w / 2
    ).fill()
    x += bar_w + gap

NSGraphicsContext.restoreGraphicsState()
rep.representationUsingType_properties_(NSPNGFileType, None).writeToFile_atomically_(sys.argv[1], True)
