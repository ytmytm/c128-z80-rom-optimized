# Reference assets

ROM, disk and emulator-firmware manifests record exact source URLs, input lengths and SHA-256 digests. Tests verify the disk digests before using a fixture; the builder verifies full ROM inputs.

`1581-system-track.bin` is the unchanged 5,120-byte physical track 40 of official disk 622-5002336 (`disks/stock-1581.d81`), offsets `$61800–$62BFF`. SHA-256: `a6c7607d6c49dcf730a6bcecd54afafe60dbc2dd1b2d20f767faaf5ceaf33aeb`. The VDC harness repacks its disposable FastCPM test disk using this loader; compatibility tests boot the original unmodified disk fixtures.

Copyright remains with the original authors; see [third-party notices](../THIRD-PARTY.md).
