"""Package the verified public allowlist; never scan build/private or quarantine."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import zipfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--version', default='0.1.0')
args = parser.parse_args()
if not re.fullmatch(r'\d+\.\d+\.\d+', args.version):
    parser.error('version must have the form major.minor.patch')

root = Path(__file__).resolve().parents[1]
public = root / 'build/public'
roms = json.loads((public / 'manifest.json').read_text())
disks = json.loads((root / 'assets/disks/manifest.json').read_text())
report = root / 'build/compatibility.json'
if not report.is_file():
    raise SystemExit('Run make test before make release: a current compatibility report is required.')
results = json.loads(report.read_text())['results']
for rom in roms:
    assert Path(rom['file']).name == rom['file'] and rom['size'] in (16384, 32768)
    assert sha256((public / rom['file']).read_bytes()).hexdigest() == rom['sha256']
    for disk in disks:
        assert sha256((root / 'assets/disks' / disk['file']).read_bytes()).hexdigest() == disk['sha256']
        if not any(row['rom_sha256'] == rom['sha256'] and row['disk_sha256'] == disk['sha256']
                   and not row['original_rom'] for row in results):
            raise SystemExit(f"Run make test: missing current result for {rom['file']} / {disk['file']}")
release = root / 'build/release'
release.mkdir(exist_ok=True)
target = release / f'c128-z80-rom-optimized-{args.version}.zip'
with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED) as out:
    for rom in roms:
        out.write(public / rom['file'], rom['file'])
    for name in ('manifest.json', 'SHA256SUMS'):
        out.write(public / name, name)
    for name in ('RELEASE-NOTES.md', 'THIRD-PARTY.md'):
        out.write(root / name, name)
    out.writestr('README.md', f'''# C128 Z80 ROM Optimized {args.version}

25 public images: 14 x 16 KiB U35 and 11 x 32 KiB U32.
Choose the socket, regional variant and revision matching your machine.
Filenames preserve source part numbers; manifest.json maps each output to its
original Zimmers URL and hash. Verify the raw chip images with SHA256SUMS.
Only the embedded 4 KiB Z80 region is changed. Private 64 KiB images and the
suspect Swiss 325172-02 dump are deliberately excluded.

Source, independent build/test tooling, detailed changes, cycle counts,
compatibility evidence and performance measurements:
https://github.com/ytmytm/c128-z80-rom-optimized

## What gets faster

| Workload | Original cycles | Optimized cycles | Fewer cycles |
| --- | ---: | ---: | ---: |
| Print 1,024 characters through BDOS | 3,837,632 | 3,778,228 | 1.55% |
| Mixed terminal editing | 261,723 | 145,654 | 44% |
| Clear user screen | 19,561.7 | 18,265.8 | 6.62% |
| Scroll up one line | 19,925.6 | 14,070.2 | 29% |
| Insert character | 28,316.4 | 6,358.8 | 77% |

All rows compare with the original Commodore ROM. The first two use official
May 1987 CP/M under VICE; the last three use FastCPM under Z64K with 16 KiB VDC
and mean CIA cycles over 32 calls. Results depend on the terminal workload.

[Full measurements and time factors](https://github.com/ytmytm/c128-z80-rom-optimized/blob/main/docs/performance.md)
[Original/optimized code side by side, with instruction cycle comments](https://github.com/ytmytm/c128-z80-rom-optimized/blob/main/docs/changes.md)

The release passed 25 ROMs x seven CP/M disk fixtures. Existing CP/M disks do
not need rebuilding. See RELEASE-NOTES.md for scope and known limitations.
''')
checksum = sha256(target.read_bytes()).hexdigest()
(target.with_suffix('.zip.sha256')).write_text(f'{checksum}  {target.name}\n')
print(f'{target}: {len(roms)} public ROMs; private and quarantined images excluded.')
