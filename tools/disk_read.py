"""Read CP/M user-zero files without changing the reference disk."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]

def read_file(image, name):
    image = Path(image)
    if image.suffix.lower() != '.d81':
        with tempfile.TemporaryDirectory() as temp:
            subprocess.run([root / 'build/ctools/ctools', image, 'g', name],
                           cwd=temp, check=True, capture_output=True)
            return (Path(temp) / name.lower()).read_bytes()
    raw = image.read_bytes()
    assert len(raw) == 819200
    volume = raw[:0x61800] + raw[0x62c00:]
    stem, ext = name.upper().split('.')
    wanted = stem.ljust(8).encode() + ext.ljust(3).encode()
    found = {}
    for pos in range(0, 4096, 32):
        entry = volume[pos:pos+32]
        if entry[0] != 0 or bytes(c & 127 for c in entry[1:12]) != wanted:
            continue
        extent = (entry[12] & 31) + 32 * (entry[14] & 63)
        blocks = [int.from_bytes(entry[i:i+2], 'little') for i in range(16, 32, 2)]
        found[extent] = b''.join(volume[b*2048:(b+1)*2048] for b in blocks if b)[:entry[15]*128]
    if not found:
        raise ValueError(f'{name} not found in {image.name}')
    return b''.join(found[i] for i in sorted(found))
