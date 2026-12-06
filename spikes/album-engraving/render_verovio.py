"""Render MusicXML to SVG with Verovio. Usage: render_verovio.py in.musicxml out.svg"""
import sys

import verovio

tk = verovio.toolkit()
tk.setOptions({"pageWidth": 1800, "pageHeight": 1400, "scale": 40, "adjustPageHeight": True, "footer": "none"})
if not tk.loadFile(sys.argv[1]):
    sys.exit("verovio could not load " + sys.argv[1])
tk.renderToSVGFile(sys.argv[2])
print("verovio", tk.getVersion(), "pages", tk.getPageCount())
