"""Build a standalone NanoApps package from the SDK's surface resources."""
import argparse
import hashlib
import math
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zipfile
import yaml

p = argparse.ArgumentParser()
p.add_argument('sdk_repo', type=Path)
p.add_argument('hbapp', type=Path)
p.add_argument('output', type=Path)
a = p.parse_args()
repo = a.sdk_repo.resolve()
sys.path.insert(0, str(repo / 'tools'))
from package_app import manifest_for

class Loader(yaml.SafeLoader):
    pass
Loader.add_constructor('!Unknown', lambda l, n: bytes.fromhex(''.join(l.construct_scalar(n).split())))
Loader.add_constructor('!String', lambda l, n: l.construct_scalar(n).encode() + b'\0')

screens = repo / 'tools/screens'
names = yaml.safe_load((screens / 'metadata.yaml').read_text(encoding='utf-8'))
sections = [yaml.load((screens / (name + '.yaml')).read_text(encoding='utf-8'), Loader=Loader) for name in names]
headers, records, data = bytearray(), bytearray(), bytearray()
base = 12 + 16 * len(sections)
for s in sections:
    headers += struct.pack('<4sIII', s['magic'].encode('ascii'), len(s['resources']), s['is_sequential'], base + len(records))
    for r in s['resources']:
        raw = r['contents']
        records += struct.pack('<III', r['id'], len(data), len(raw))
        data += raw
        data += bytes(-len(data) % 4)
screen = struct.pack('<III', 3, base + len(records), len(sections)) + headers + records + data

# Original geometric icon in the SDK's 112x112 BGRA bitmap format.
pixels = bytearray()
for y in range(112):
    for x in range(112):
        d = math.hypot(x - 55.5, y - 49.5)
        color = (0, 0, 0, 0)
        if d < 44:
            color = (32 + y // 3, 110 + y // 3, 155 + y // 3, 255)
            if 35 <= x <= 70 and 30 <= y <= 65:
                color = (255, 205, 80, 255) if not (42 <= x <= 63 and 37 <= y <= 58) else (130, 74, 30, 255)
        r, g, b, alpha = color
        pixels += bytes((b, g, r, alpha))
icon = struct.pack('<HHHHIIIIII', 0x1888, 1, 448, 0x20, 0, 0, 112, 112, 229441873, len(pixels)) + pixels
code = a.hbapp.read_bytes()
with tempfile.TemporaryDirectory() as td:
    t = Path(td)
    (t / 'screen.bin').write_bytes(screen)
    app_id = 0x10000000 | (int.from_bytes(hashlib.sha256(b'org.nanoapps.nanodash').digest()[:4], 'little') & 0x0fffffff)
    subprocess.run([sys.executable, str(repo / 'tools/mkapp.py'), 'bundle', str(t / 'bundle.app'),
                    '--id', hex(app_id), '--kind', '1', '--sbid', 'hb.nanodash', '--name', 'hb.nanodash',
                    '--label-id', hex(app_id), '--label-tag', '0x48426170', '--label-text', 'NanoDash',
                    '--screen-id', '229474306', '--layout-id', '229474305', '--screen-tag', '0x48425344',
                    '--screen', str(t / 'screen.bin')], check=True)
    manifest = manifest_for((t / 'bundle.app').read_bytes(), code, icon)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(a.output, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, raw in [('manifest.napp', manifest), ('app.hbapp', code), ('icon.bin', icon)]:
            z.writestr('NanoDash.nanoapp/' + name, raw)
