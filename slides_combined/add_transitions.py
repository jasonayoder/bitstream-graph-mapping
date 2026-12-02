"""Add slide transitions to a .pptx in place: a push at each part boundary
(cover, bridge slides, part title slides), a quick fade everywhere else."""
import re, sys, zipfile, shutil, os
src = sys.argv[1]
tmp = src + ".tmp"
FADE = '<p:transition spd="med"><p:fade/></p:transition>'
PUSH = '<p:transition spd="slow"><p:push dir="u"/></p:transition>'
zin = zipfile.ZipFile(src)
# slides that use a dark opener layout get the push
lay_of = {}
for n in zin.namelist():
    m = re.match(r"ppt/slides/_rels/(slide\d+)\.xml\.rels$", n)
    if m:
        lay = re.search(r'slideLayouts/(slideLayout\d+)\.xml', zin.read(n).decode()).group(1)
        lay_of[m.group(1)] = lay
lay_name = {}
for n in zin.namelist():
    m = re.match(r"ppt/slideLayouts/(slideLayout\d+)\.xml$", n)
    if m:
        lay_name[m.group(1)] = re.search(r'<p:cSld name="([^"]*)"', zin.read(n).decode()).group(1)
openers = ("X_COVER", "X_BRIDGE", "P1_TITLE_DARK", "P2_TITLE_DARK", "P3_TITLE_DARK")
zout = zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED)
counts = {"push": 0, "fade": 0}
for item in zin.infolist():
    data = zin.read(item.filename)
    m = re.match(r"ppt/slides/(slide\d+)\.xml$", item.filename)
    if m:
        x = data.decode()
        x = re.sub(r"<p:transition\b.*?</p:transition>|<p:transition\b[^>]*/>", "", x, flags=re.S)
        kind = "push" if lay_name.get(lay_of[m.group(1)]) in openers else "fade"
        counts[kind] += 1
        t = PUSH if kind == "push" else FADE
        # schema order: cSld, clrMapOvr, transition, timing, extLst
        if "</p:clrMapOvr>" in x:
            x = x.replace("</p:clrMapOvr>", "</p:clrMapOvr>" + t, 1)
        elif "<p:clrMapOvr/>" in x:
            x = x.replace("<p:clrMapOvr/>", "<p:clrMapOvr/>" + t, 1)
        else:
            x = x.replace("</p:cSld>", "</p:cSld>" + t, 1)
        data = x.encode()
    zout.writestr(item, data)
zout.close(); zin.close()
shutil.move(tmp, src)
print("transitions:", counts)
