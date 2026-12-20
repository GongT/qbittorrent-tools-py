from collections.abc import Buffer


_DIM = "2"
_RED = "38;5;9"
_RESET = "\x1b[0m"


def _color(text: str, code: str) -> str:
    return f"\x1b[{code}m{text}{_RESET}"


def _as_bytes(data: Buffer) -> bytes:
    return bytes(data)


def _ascii(data: bytes) -> str:
    return "".join(chr(byte) if 0x20 <= byte <= 0x7E else "." for byte in data)


def _hex_group(chunk: bytes) -> str:
    cells: list[str] = []
    for index in range(16):
        if index >= len(chunk):
            cells.append("  ")
        else:
            text = f"{chunk[index]:02x}"
            if index % 2 == 1:
                text = _color(text, _DIM)
            cells.append(text)
    return "".join(cells[:8]) + "  " + "".join(cells[8:])


def hexdump(data: Buffer) -> str:
    # 将字节数据转换为十六进制字符串表示，每行最多 16 字节，
    # 每 8 字节分为一组，并在右侧附加 ASCII 表示。
    data = _as_bytes(data)
    lines: list[str] = []

    for offset in range(0, len(data), 16):
        chunk = data[offset : offset + 16]
        hex_part = _hex_group(chunk)
        lines.append(f"{offset:08x}  {hex_part}  |{_ascii(chunk):<16}|")

    return "\n".join(lines)


def hexcompare(data1: Buffer, data2: Buffer) -> str:
    data1 = _as_bytes(data1)
    data2 = _as_bytes(data2)
    lines: list[str] = []

    for offset in range(0, max(len(data1), len(data2)), 16):
        chunk1 = data1[offset : offset + 16]
        chunk2 = data2[offset : offset + 16]

        def hex_block(chunk: bytes, other: bytes) -> str:
            cells: list[str] = []
            for index in range(16):
                if index >= len(chunk):
                    cells.append("  ")
                else:
                    differs = index >= len(other) or chunk[index] != other[index]
                    code = _RED if differs else _DIM
                    cells.append(_color(f"{chunk[index]:02x}", code))
            return "".join(cells[:8]) + "  " + "".join(cells[8:])

        def ascii_block(chunk: bytes, other: bytes) -> str:
            cells: list[str] = []
            for index in range(16):
                if index >= len(chunk):
                    cells.append(" ")
                else:
                    differs = index >= len(other) or chunk[index] != other[index]
                    code = _RED if differs else _DIM
                    ascii_char = (
                        chr(chunk[index])
                        if 0x20 <= chunk[index] <= 0x7E
                        else "."
                    )
                    cells.append(_color(ascii_char, code))
            return "".join(cells)

        old_hex = hex_block(chunk1, chunk2)
        new_hex = hex_block(chunk2, chunk1)
        old_ascii = ascii_block(chunk1, chunk2)
        new_ascii = ascii_block(chunk2, chunk1)
        lines.append(
            f"{offset:08x}  {old_hex}  {new_hex}  "
            f"|{old_ascii}| {new_ascii}|"
        )

    return "\n".join(lines)
