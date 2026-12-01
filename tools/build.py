"""Assemble the site into _site/: copy app files, fetch the Archivo font, draw the PNG icons,
and stamp the service-worker cache name with the commit so every deploy triggers an update."""
import os, shutil, struct, subprocess, tarfile, zlib, glob

OUT = "_site"
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)
for f in ("index.html", "manifest.json"):
    shutil.copy(f, OUT)

sha = (os.environ.get("GITHUB_SHA") or "local")[:7]
with open("sw.js") as f:
    sw = f.read().replace("tl-v1", "tl-" + sha)
with open(os.path.join(OUT, "sw.js"), "w") as f:
    f.write(sw)

# Self-hosted font (no requests to Google at runtime)
subprocess.run(["npm", "pack", "@fontsource-variable/archivo@5.3.0", "--silent"], check=True)
tgz = glob.glob("fontsource-variable-archivo-*.tgz")[0]
with tarfile.open(tgz) as t:
    m = t.getmember("package/files/archivo-latin-wdth-normal.woff2")
    with open(os.path.join(OUT, "archivo.woff2"), "wb") as f:
        f.write(t.extractfile(m).read())
os.remove(tgz)

# Icons: a dumbbell, drawn without any image library
def png(size, path):
    bg, bar, plate = (14, 14, 14), (242, 242, 242), (228, 0, 43)
    u = size / 16
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            c = bg
            if 3 * u <= x < 13 * u and 7.3 * u <= y < 8.7 * u:
                c = bar
            for px in (3.2, 10.8):
                if px * u <= x < (px + 2) * u and 4.5 * u <= y < 11.5 * u:
                    c = plate
            row += bytes(c)
        rows.append(bytes(row))
    raw = zlib.compress(b"".join(rows), 9)
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", raw) + chunk(b"IEND", b""))

for s in (192, 512):
    png(s, os.path.join(OUT, f"icon-{s}.png"))
print("built", sorted(os.listdir(OUT)))
