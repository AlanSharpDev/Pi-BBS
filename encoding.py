# Debug logging
def debug_log(msg):
    with open("debug.log", "a") as f:
        f.write(msg + "\n")

PETSCII_TO_ASCII = {
    # Control/Special codes
    0x00: ord('@'), 0x0d: ord('\n'),  # Return
    0x08: ord('\b'), 0x09: ord('\t'), # Backspace, Tab

    # Letters (unshifted/lowercase graphics mode)
    0x01: ord('a'), 0x02: ord('b'), 0x03: ord('c'), 0x04: ord('d'),
    0x05: ord('e'), 0x06: ord('f'), 0x07: ord('g'), 0x08: ord('h'),
    0x09: ord('i'), 0x0a: ord('j'), 0x0b: ord('k'), 0x0c: ord('l'),
    0x0d: ord('m'), 0x0e: ord('n'), 0x0f: ord('o'), 0x10: ord('p'),
    0x11: ord('q'), 0x12: ord('r'), 0x13: ord('s'), 0x14: ord('t'),
    0x15: ord('u'), 0x16: ord('v'), 0x17: ord('w'), 0x18: ord('x'),
    0x19: ord('y'), 0x1a: ord('z'), 0x1b: ord('['), 0x1c: ord('\\'),
    0x1d: ord(']'), 0x1e: ord('^'), 0x1f: ord('_'),

    # Standard ASCII printable chars (0x20-0x7F mostly map directly)
    0x20: ord(' '), 0x21: ord('!'), 0x22: ord('"'), 0x23: ord('#'),
    0x24: ord('$'), 0x25: ord('%'), 0x26: ord('&'), 0x27: ord("'"),
    0x28: ord('('), 0x29: ord(')'), 0x2a: ord('*'), 0x2b: ord('+'),
    0x2c: ord(','), 0x2d: ord('-'), 0x2e: ord('.'), 0x2f: ord('/'),

    # Numbers
    0x30: ord('0'), 0x31: ord('1'), 0x32: ord('2'), 0x33: ord('3'),
    0x34: ord('4'), 0x35: ord('5'), 0x36: ord('6'), 0x37: ord('7'),
    0x38: ord('8'), 0x39: ord('9'),

    0x3a: ord(':'), 0x3b: ord(';'), 0x3c: ord('<'), 0x3d: ord('='),
    0x3e: ord('>'), 0x3f: ord('?'),

    # Shifted letters (uppercase on C64 keyboard)
    0x41: ord('A'), 0x42: ord('B'), 0x43: ord('C'), 0x44: ord('D'),
    0x45: ord('E'), 0x46: ord('F'), 0x47: ord('G'), 0x48: ord('H'),
    0x49: ord('I'), 0x4a: ord('J'), 0x4b: ord('K'), 0x4c: ord('L'),
    0x4d: ord('M'), 0x4e: ord('N'), 0x4f: ord('O'), 0x50: ord('P'),
    0x51: ord('Q'), 0x52: ord('R'), 0x53: ord('S'), 0x54: ord('T'),
    0x55: ord('U'), 0x56: ord('V'), 0x57: ord('W'), 0x58: ord('X'),
    0x59: ord('Y'), 0x5a: ord('Z'), 0x5b: ord('{'), 0x5c: ord('|'),
    0x5d: ord('}'), 0x5e: ord('~'),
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
        """Convert ASCII/UTF-8 text to PETSCII bytes for C64 display."""
        result = bytearray()
        for char in text:
            code = ord(char)
            # Try direct PETSCII mapping first
            if code in ASCII_TO_PETSCII:
                result.append(ASCII_TO_PETSCII[code])
            # For uppercase letters, use shifted codes
            elif 65 <= code <= 90:  # A-Z
                result.append(code)  # Direct mapping works for A-Z
            # For lowercase, convert to graphics (unshifted) codes
            elif 97 <= code <= 122:  # a-z
                result.append(code - 32)  # Convert to PETSCII lowercase codes
            # For other chars, try to find in map or use as-is
            elif code < 128:
                result.append(code)
            else:
                result.append(ord('?'))
        return bytes(result)

    def _from_petscii(self, data):
        """Convert PETSCII bytes from C64 to ASCII text."""
        result = []
        byte_map = []
        for byte in data:
            # Check if byte is in our PETSCII mapping
            if byte in PETSCII_TO_ASCII:
                ascii_code = PETSCII_TO_ASCII[byte]
                char = chr(ascii_code)
                result.append(char)
                byte_map.append(f"0x{byte:02x}→'{char}'")
            # Handle unmapped PETSCII graphics chars
            elif 128 <= byte <= 255:
                # High PETSCII (graphics) - try to approximate
                result.append('?')
                byte_map.append(f"0x{byte:02x}→'?'(unmapped_graphics)")
            # Standard ASCII range
            elif byte < 128:
                char = chr(byte)
                result.append(char)
                byte_map.append(f"0x{byte:02x}→'{char}'(ascii)")
            else:
                result.append('?')
                byte_map.append(f"0x{byte:02x}→'?'(unknown)")

        text = ''.join(result)
        debug_log(f"[PETSCII_DECODE] {' '.join(byte_map)} → '{text}'")
        return text

    def _to_iso8859_1(self, text):
        return text.encode("iso-8859-1", errors="replace")

    def _from_iso8859_1(self, data):
        return data.decode("iso-8859-1", errors="replace")
