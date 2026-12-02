"""Test unchanged CP/M distributions with original and optimized regional ROMs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path

from firmware import firmware_args
import re
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools'))
from disk_read import read_file

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--rom', help='select a source or output filename')
parser.add_argument('--disk', help='select a reference disk filename')
parser.add_argument('--private', action='store_true', help='test both halves of the optional private build')
parser.add_argument('--benchmark', action='store_true')
parser.add_argument('--jobs', type=int, default=4)
parser.add_argument('--canonical-only', action='store_true')
args = parser.parse_args()
roms = json.loads((root / 'build/public/manifest.json').read_text())
disks = json.loads((root / 'assets/disks/manifest.json').read_text())
if args.rom:
    roms = [r for r in roms if args.rom in (r['source'], r['file'])]
elif args.benchmark or args.canonical_only:
    roms = [r for r in roms if r['source'] == 'kernal.318020-05.bin']
if args.private:
    path = root / 'build/private/C128-private-dual-bank-Z80-optimized-64K.bin'
    if not path.is_file():
        raise SystemExit('Run make private with the private input present first')
    roms = [{'file': str(path), 'source': path.name, 'private_offset': offset}
            for offset in (0x4000, 0xc000)]
if args.disk:
    disks = [d for d in disks if d['file'] == args.disk]
assert roms and disks, 'No matching ROM/disk cases'
# Capture each fixture once. Native D81s are read directly, never repacked.
fixtures = []
for item in disks:
    image = root / 'assets/disks' / item['file']
    assert sha256(image.read_bytes()).hexdigest() == item['sha256']
    sysfile = read_file(image, 'cpm+.sys')
    pip = read_file(image, 'pip.com')
    fixtures.append((item, image, int.from_bytes(sysfile[4:6], 'little'), len(pip)//128, sum(pip)&65535))


def trial(job):
    rom, fixture, original = job
    item, disk, entry, records, checksum = fixture
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        source = (root / 'assets/roms' / rom['source'] if original else root / 'build/public' / rom['file'])
        data = source.read_bytes()
        offset = rom.get('private_offset', len(data)-16384)
        kernal = data[offset:offset+16384]
        (work / 'kernal.bin').write_bytes(kernal)
        (work / 'fixture.inc').write_text(f'records equ {records}\nchecksum equ {checksum}\n')
        subprocess.run([os.environ['PASMO'], '-I', work, '--bin', root / 'tests/guest/compat.asm',
                        work / 'guest.bin'], check=True, capture_output=True)
        # Arm the CCP breakpoint only after the actual BIOS cold entry: no
        # accidental match against the boot loader's earlier use of low RAM.
        monitor = f'''break {entry:04x}
g
delete
break 0100
g
delete
bank cpu
bload "guest.bin" 0 0100
break 5f04
command 1 "quit"
break 5f01
g 0100
stopwatch reset
break 5f02
g
stopwatch
stopwatch reset
break 5f03
g
stopwatch
break 5f05
g
r
bank vdc
bsave "screen" 0 0000 07cf
quit
'''
        (work / 'test.mon').write_text(monitor)
        media = disk.suffix[1:]
        drive = '1581' if media == 'd81' else '1571'
        cmd = [os.getenv('X128','x128'), '-default', '-console', '-warp', '+sound', '-80col',
               *firmware_args(work/'kernal.bin'),
               '-drive8type', drive, '-drive8truedrive', '-8', disk,
               '-initbreak','reset','-moncommands','test.mon','-monlog','-monlogname','monitor',
               '-limitcycles','180000000']
        with (work/'vice.log').open('w') as log:
            result = subprocess.run(cmd,cwd=work,stdout=log,stderr=log,timeout=150)
        trace = (work/'monitor').read_text() if (work/'monitor').exists() else ''
        if result.returncode or 'Stop on  exec 5f05' not in trace:
            failed = root/'build/failures'/f'{disk.stem}-{source.stem}'
            import shutil
            failed.mkdir(parents=True,exist_ok=True)
            for name in ('vice.log','monitor','test.mon','kernal.bin','guest.bin'):
                shutil.copyfile(work/name,failed/name)
            raise RuntimeError(f'{disk.name}, {source.name}: guest failed; see {failed}')
        assert b'ROM ABI OK' in (work/'screen').read_bytes(), (disk.name,source.name)
        cycles = [int(n) for n in re.findall(r'Stopwatch:\s*(\d+)',trace)]
        assert len(cycles)==2
        result={'disk':disk.name,'disk_sha256':item['sha256'],'rom':source.name,
                'original_rom':original,'rom_sha256':sha256(data).hexdigest(),
                'private_offset':rom.get('private_offset'),'console_cycles':cycles[0],
                'terminal_cycles':cycles[1],'pip_records_verified':records}
        print(f'{disk.name}: {source.name}: console {cycles[0]}, terminal {cycles[1]}, file verified',flush=True)
        return result


jobs = [(rom, fixture, original) for rom in roms for fixture in fixtures
        for original in ((True,False) if args.benchmark else (False,))]
emulator = os.getenv('X128', 'x128')
version_probe = subprocess.run([emulator, '-version'], capture_output=True, text=True)
if version_probe.returncode:
    import shutil
    executable = Path(shutil.which(emulator))
    version = f'{executable.name} (version flag unavailable; executable SHA-256 {sha256(executable.read_bytes()).hexdigest()})'
else:
    version = version_probe.stdout.strip()
with ThreadPoolExecutor(max_workers=args.jobs) as pool:
    results=list(pool.map(trial,jobs))
output=root/'build'/('private-compatibility.json' if args.private else 'benchmark.json' if args.benchmark else 'compatibility.json')
output.write_text(json.dumps({'emulator':version,'machine':'PAL C128, 80-column VDC',
                             'results':results},indent=2)+'\n')
print(f'{len(results)} ROM/OS combinations passed; {output}')
