"""Package the verified public allowlist; never scan build/private or quarantine."""
from hashlib import sha256
import json
from pathlib import Path
import zipfile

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
target = release / 'c128-z80-rom-optimized-0.1.0.zip'
with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED) as out:
    for rom in roms:
        out.write(public / rom['file'], rom['file'])
    for name in ('manifest.json', 'SHA256SUMS'):
        out.write(public / name, name)
    for name in ('RELEASE-NOTES.md', 'THIRD-PARTY.md'):
        out.write(root / name, name)
    out.writestr('README.md', '''# C128 Z80 ROM Optimized 0.1.0

25 public images: 14 x 16 KiB U35 and 11 x 32 KiB U32.
Choose the socket, regional variant and revision matching your machine.
Filenames preserve source part numbers; manifest.json maps each output to its
original Zimmers URL and hash. Verify the raw chip images with SHA256SUMS.
Only the embedded 4 KiB Z80 region is changed. Private 64 KiB images and the
suspect Swiss 325172-02 dump are deliberately excluded.

Source, independent build/test tooling, detailed changes, cycle counts,
compatibility evidence and performance measurements:
https://github.com/ytmytm/c128-z80-rom-optimized

The release passed 25 ROMs x seven CP/M disk fixtures. Existing CP/M disks do
not need rebuilding. See RELEASE-NOTES.md for scope and known limitations.
''')
checksum = sha256(target.read_bytes()).hexdigest()
(target.with_suffix('.zip.sha256')).write_text(f'{checksum}  {target.name}\n')
print(f'{target}: {len(roms)} public ROMs; private and quarantined images excluded.')
