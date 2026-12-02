"""Build every catalogued regional ROM, replacing only its 4 KiB Z80 window."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--private', type=Path)
parser.add_argument('--verify', action='store_true')
args = parser.parse_args()
reference_hash = '39c7656b326e4ad724ff4b50c995cb3b2b8ff9ed3bb2b4d277eb0ecd3cac062f'
private_hash = '8e32c781a8b4a827ab2a882339728a1c11b2e20bdcb307f47728304e645f37b6'
build = root / 'build'
build.mkdir(exist_ok=True)
if args.private:
    if not args.private.is_file():
        print('Private 64 KiB input absent; public build is complete.')
        raise SystemExit(0)
    original = args.private.read_bytes()
    if len(original) != 65536 or sha256(original).hexdigest() != private_hash:
        raise SystemExit('Unexpected private input: keep the original private reference intact')
    window = (build / 'optimized-z80.bin').read_bytes()
    result = bytearray(original)
    changed = set()
    for offset in (0x5000, 0xd000):
        result[offset:offset+4096] = window
        changed.update(range(offset, offset+4096))
    assert all(a == b for i, (a, b) in enumerate(zip(original, result)) if i not in changed)
    target = build / 'private/C128-private-dual-bank-Z80-optimized-64K.bin'
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(result)
    print(target)
    raise SystemExit(0)

assembler = os.getenv('PASMO', str(build / 'pasmo/pasmo'))
for name, overlays in (('original', ()), ('optimized', ('vdc', 'insert', 'block'))):
    source = build / (name + '.asm')
    source.write_text('include "z80-rom.asm"\n' + ''.join(f'include "{p}.asm"\n' for p in overlays))
    subprocess.run([assembler, '-I', root / 'src', '-I', root / 'patches', '--bin',
                    source, build / (name + '-z80.bin'), build / (name + '.sym')], check=True)
base = (build / 'original-z80.bin').read_bytes()
window = (build / 'optimized-z80.bin').read_bytes()
assert len(base) == len(window) == 4096
assert sha256(base).hexdigest() == reference_hash
# The loader, public dispatch table, reset and both CPU-switch destinations stay fixed.
assert window[:0x526] == base[:0x526]
assert window[0xee5:0xf04] == base[0xee5:0xf04]
allowed = set()
for lo, hi in ((0x5c6,0x648),(0x68f,0x6ab),(0x702,0x705),(0x791,0x7ca),
               (0x827,0x83d),(0x88f,0x8ae),(0x8d8,0x8fe),(0x945,0x953),(0x95a,0x961)):
    allowed.update(range(lo, hi))
assert all(a == b for i, (a, b) in enumerate(zip(base, window)) if i not in allowed)
manifest = json.loads((root / 'assets/roms/manifest.json').read_text())
outputs = []
quarantined = []
public = build / 'public'
public.mkdir(exist_ok=True)
for item in manifest:
    original = (root / 'assets/roms' / item['file']).read_bytes()
    assert len(original) == item['size'] and sha256(original).hexdigest() == item['sha256']
    offset = item['z80_offset']
    old_window = original[offset:offset+4096]
    repairs = []
    if old_window != base:
        assert item['file'] == 'kernal.swiss.325172-02.bin'
        repairs = [i for i, (a, b) in enumerate(zip(old_window, base)) if a != b]
        assert repairs == [0xee, 0x677, 0x7ed, 0xa77]
        assert all(old_window[i] == base[i] - 1 for i in repairs)
    result = original[:offset] + window + original[offset+4096:]
    assert result[:offset] == original[:offset] and result[offset+4096:] == original[offset+4096:]
    size = len(original) // 1024
    ident = item['file'].removesuffix('.bin').removeprefix('kernal.').removeprefix('complete.').replace('.', '-')
    socket = 'U35' if size == 16 else 'U32'
    patch = 'Z80-repaired-optimized' if repairs else 'Z80-optimized'
    name = f'C128-{socket}-{ident}-{patch}-{size}K.bin'
    if repairs:
        quarantine = build / 'quarantine'
        quarantine.mkdir(exist_ok=True)
        (quarantine / name).write_bytes(result)
        quarantined.append({'source': item['file'], 'file': name,
                            'reason': 'Fails CP/M boot even with canonical unoptimized Z80; native ROM body not certified'})
        continue
    target = public / name
    if args.verify:
        assert target.read_bytes() == result, name
    else:
        target.write_bytes(result)
    outputs.append({'file': name, 'sha256': sha256(result).hexdigest(),
                    'size': len(result), 'source': item['file'], 'source_sha256': item['sha256'],
                    'source_url': item['url'], 'z80_offset': offset,
                    'repaired_z80_offsets': [f'{i:04X}' for i in repairs]})
expected = {i['file'] for i in outputs}
for stale in public.glob('C128-*.bin'):
    if stale.name not in expected:
        if args.verify:
            raise AssertionError('Stale or quarantined image in public output: '+stale.name)
        stale.unlink()
(build / 'quarantine/manifest.json').write_text(json.dumps(quarantined, indent=2)+'\n')
(public / 'manifest.json').write_text(json.dumps(outputs, indent=2)+'\n')
(public / 'SHA256SUMS').write_text(''.join(f'{i["sha256"]}  {i["file"]}\n' for i in outputs))
# Convenience name for the detailed regression harness, never a separate release variant.
canonical = root / 'assets/roms/kernal.318020-05.bin'
original = canonical.read_bytes()
(build / 'kernal-318020-05-vdc.bin').write_bytes(original[:4096]+window+original[8192:])
print(f'{len(outputs)} public ROMs verified, {len(quarantined)} suspect dump quarantined; loader, service table, trampoline and surrounding ROM bytes preserved.')
