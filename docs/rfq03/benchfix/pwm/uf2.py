"""Turns the built ELF into a UF2 file for the Pico. argv: elf out.uf2"""
import struct, sys
e = open(sys.argv[1], "rb").read()
assert e[:5] == b"\x7fELF\x01"
off, size, num = struct.unpack_from("<I", e, 28)[0], *struct.unpack_from("<HH", e, 42)
img = {}
for i in range(num):
    kind, at, _, load, n = struct.unpack_from("<5I", e, off + i * size)
    if kind == 1:
        for k in range(n): img[load + k] = e[at + k]
base, end = min(img), max(img) + 1
assert base == 0x10000000 and end <= 0x10200000, "image must sit in flash"
data = bytes(img.get(a, 0xFF) for a in range(base, end + -end % 256))
crc = 0xFFFFFFFF
for b in data[:252]:
    crc ^= b << 24
    for _ in range(8): crc = (crc << 1 ^ (0x04C11DB7 if crc >> 31 else 0)) & 0xFFFFFFFF
assert crc == struct.unpack_from("<I", data, 252)[0], "boot block checksum"
n = len(data) // 256
with open(sys.argv[2], "wb") as f:
    for i in range(n):
        f.write(struct.pack("<8I", 0x0A324655, 0x9E5D5157, 0x2000, base + i * 256, 256, i, n, 0xE48BFF56) + data[i * 256:i * 256 + 256].ljust(476, b"\0") + struct.pack("<I", 0x0AB16F30))
print(n * 256, "bytes of flash")
