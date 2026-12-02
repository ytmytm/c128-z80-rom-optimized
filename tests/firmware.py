"""Select bundled firmware, including unused ROM slots required by older VICE."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def firmware_args(kernal=None):
    assets = root / 'assets/emulator'
    kernal = kernal or root / 'assets/roms/kernal.318020-05.bin'
    args = ['-kernal', kernal]
    # VICE 3.6 loads every regional slot at startup even on the default machine.
    # Tests use the default PAL model; unused slots need no locale-specific ROM.
    for suffix in ('de', 'fi', 'fr', 'it', 'no', 'se', 'ch'):
        args += ['-kernal'+suffix, kernal]
    for name in ('chargen', 'chargde', 'chargfr', 'chargse', 'chargch', 'chargno'):
        args += ['-'+name, assets/'chargen.bin']
    for name in ('basiclo', 'basichi', 'basic64', 'kernal64'):
        args += ['-'+name, assets/(name+'.bin')]
    args += ['-dos1571', assets/'1571.bin', '-dos1581', assets/'1581.bin']
    return args
