"""Compile NanoDash using an unpacked NanoApps checkout and ARM GCC."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

p = argparse.ArgumentParser()
p.add_argument('--sdk-repo', type=Path, required=True)
p.add_argument('--gcc', required=True, help='Path to arm-none-eabi-gcc executable')
p.add_argument('--output', type=Path, default=Path('NanoDash-0.1.zip'))
a = p.parse_args()
here = Path(__file__).resolve().parent
repo = a.sdk_repo.resolve()
sdk = repo / 'sdk'
build = here / 'build'
build.mkdir(exist_ok=True)
arch = ['-mcpu=cortex-a8', '-mthumb', '-mfloat-abi=soft', '-mfpu=neon']
libgcc = subprocess.check_output([a.gcc, *arch, '-print-libgcc-file-name'], text=True).strip()
flags = ['-fno-pic', '-fno-builtin', '-ffreestanding', '-nostdlib', '-fno-jump-tables',
         '-fno-common', '-Os', '-Wall', '-Wextra', '-fdata-sections', '-ffunction-sections',
         '-fno-strict-aliasing', '-mword-relocations', '-I' + str(sdk),
         '-I' + str(sdk / 'freestanding'), '-Wl,--gc-sections', '-Wl,--build-id=none',
         '-Wl,-q', '-Wl,-e,payload_entry', '-Wl,-Ttext,0']
elf, blob = build / 'nanodash.elf', build / 'nanodash.hbapp'
sources = [here / 'nanodash.c'] + [sdk / n for n in ('hb_raw_surface.c', 'hb_surface_input.c',
           'hb_touch_mb.c', 'hb_shared.c', 'hb_time.c')]
subprocess.run([a.gcc, *arch, *flags, '-o', str(elf), *map(str, sources), libgcc], check=True)
subprocess.run([sys.executable, str(repo / 'tools/mkrelocapp.py'), str(elf), str(blob), 'payload_entry'], check=True)
subprocess.run([sys.executable, str(here / 'package.py'), str(repo), str(blob), str(a.output.resolve())], check=True)
