#!/usr/bin/env python3
"""Vector calibration chart as a PDF at the exact 51x26 label size (CUPS test).

Same chart as etiquettes/mire_51x26.png, but drawn as vectors on a
50.8 x 25.6 mm page, as an application (LibreOffice, gLabels...) would send it.
The frame follows the printable area: 1.5 mm from the sides, 3.0 mm from the ends.

Usage: python3 mire_pdf.py [output.pdf]     (needs pycairo: python3-cairo)
Print: lp -d TD-2120N mire_51x26.pdf
"""
import sys
import cairo

PT = 72 / 25.4            # points per mm
DOT = 72 / 203            # one printer dot in points
W, H = 144.0, 72.57       # page: 50.8 x 25.6 mm
MX, MY = 1.5 * PT, 3.0 * PT

out = sys.argv[1] if len(sys.argv) > 1 else "mire_51x26.pdf"
surface = cairo.PDFSurface(out, W, H)
c = cairo.Context(surface)
c.set_source_rgb(0, 0, 0)
c.set_line_width(DOT * 1.5)

# Frame on the edge of the printable area.
x0, y0, x1, y1 = MX, MY, W - MX, H - MY
c.rectangle(x0 + DOT / 2, y0 + DOT / 2, x1 - x0 - DOT, y1 - y0 - DOT)
c.stroke()

# Millimetre rulers from the frame.
def tick(i):
    return (10 if i % 10 == 0 else 6 if i % 5 == 0 else 3) * DOT

c.select_font_face("DejaVu Sans")
c.set_font_size(9 * DOT)
for i in range(1, int((x1 - x0) / PT) + 1):
    x = x0 + i * PT
    c.move_to(x, y0); c.line_to(x, y0 + tick(i))
    c.move_to(x, y1); c.line_to(x, y1 - tick(i))
    if i % 10 == 0:
        c.stroke(); c.move_to(x + 2 * DOT, y0 + 18 * DOT); c.show_text(str(i))
c.stroke()
for i in range(1, int((y1 - y0) / PT) + 1):
    y = y0 + i * PT
    c.move_to(x0, y); c.line_to(x0 + tick(i), y)
    c.move_to(x1, y); c.line_to(x1 - tick(i), y)
    if i % 10 == 0:
        c.stroke(); c.move_to(x0 + 12 * DOT, y + 4 * DOT); c.show_text(str(i))
c.stroke()

# Centre crosshair and circle (4 mm).
cx, cy = W / 2, H / 2
c.move_to(cx - 15 * DOT, cy); c.line_to(cx + 15 * DOT, cy)
c.move_to(cx, cy - 15 * DOT); c.line_to(cx, cy + 15 * DOT)
c.stroke()
c.arc(cx, cy, 2 * PT, 0, 6.2832); c.stroke()

def centred(text, y, size, bold=False):
    c.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL,
                       cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    e = c.text_extents(text)
    c.move_to(cx - e.width / 2 - e.x_bearing, y); c.show_text(text)

centred("HAUT", cy - 22 * DOT, 14 * DOT, bold=True)
centred("PDF vectoriel 51x26 via CUPS", cy + 34 * DOT, 9 * DOT)

c.select_font_face("DejaVu Sans"); c.set_font_size(9 * DOT)
for txt, x, y, right in (("HG", x0 + 14 * DOT, y0 + 34 * DOT, False), ("HD", x1 - 14 * DOT, y0 + 34 * DOT, True),
                         ("BG", x0 + 14 * DOT, y1 - 14 * DOT, False), ("BD", x1 - 14 * DOT, y1 - 14 * DOT, True)):
    w = c.text_extents(txt).x_advance
    c.move_to(x - w if right else x, y); c.show_text(txt)

surface.finish()
print(out)
