PETSCII_TO_ASCII = {
    0x00: ord('@'), 0x01: ord('a'), 0x02: ord('b'), 0x03: ord('c'),
    0x04: ord('d'), 0x05: ord('e'), 0x06: ord('f'), 0x07: ord('g'),
    0x08: ord('h'), 0x09: ord('i'), 0x0a: ord('j'), 0x0b: ord('k'),
    0x0c: ord('l'), 0x0d: ord('m'), 0x0e: ord('n'), 0x0f: ord('o'),
    0x10: ord('p'), 0x11: ord('q'), 0x12: ord('r'), 0x13: ord('s'),
    0x14: ord('t'), 0x15: ord('u'), 0x16: ord('v'), 0x17: ord('w'),
    0x18: ord('x'), 0x19: ord('y'), 0x1a: ord('z'), 0x1b: ord('['),
    0x1c: ord('\\'), 0x1d: ord(']'), 0x1e: ord('^'), 0x1f: ord('_'),
}

ASCII_TO_PETSCII = {v: k for k, v in PETSCII_TO_ASCII.items()}

class Encoder:
    def __init__(self, platform="ascii"):
        self.platform = platform.lower()

    def encode(self, text):
        if self.platform == "c64":
            return self._to_petscii(text)
        elif self.platform == "amiga":
            return self._to_iso8859_1(text)
        else:
            return text.encode("ascii", errors="replace")

    def decode(self, data):
        if self.platform == "c64":
            return self._from_petscii(data)
        elif self.platform == "amiga":
            return self._from_iso8859_1(data)
        else:
            return data.decode("ascii", errors="replace")

    def _to_petscii(self, text):
        result = bytearray()
        for char in text:
            code = ord(char)
            if code in ASCII_TO_PETSCII:
                result.append(ASCII_TO_PETSCII[code])
            elif code < 128:
                result.append(code)
            else:
                result.append(ord('?'))
        return bytes(result)

    def _from_petscii(self, data):
        result = []
        for byte in data:
            if byte in PETSCII_TO_ASCII:
                result.append(chr(PETSCII_TO_ASCII[byte]))
            elif byte < 128:
                result.append(chr(byte))
            else:
                result.append('?')
        return ''.join(result)

    def _to_iso8859_1(self, text):
        return text.encode("iso-8859-1", errors="replace")

    def _from_iso8859_1(self, data):
        return data.decode("iso-8859-1", errors="replace")
