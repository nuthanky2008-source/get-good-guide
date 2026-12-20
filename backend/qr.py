"""Zero-dependency QR Code (Model 2, Byte mode, ECC-L) SVG generator."""

from __future__ import annotations

# GF(256) tables for Reed-Solomon (primitive poly 0x11D)
_EXP = [0] * 512
_LOG = [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _EXP[_LOG[a] + _LOG[b]]


def _rs_gen_poly(degree: int) -> list[int]:
    poly = [1]
    for i in range(degree):
        # Multiply poly by (x - alpha^i) = (x + alpha^i) in GF(256)
        nxt = [0] * (len(poly) + 1)
        a = _EXP[i]
        for j, c in enumerate(poly):
            nxt[j] ^= c
            nxt[j + 1] ^= _gf_mul(c, a)
        poly = nxt
    return poly


def _rs_remainder(data: list[int], ec_count: int) -> list[int]:
    gen = _rs_gen_poly(ec_count)
    res = list(data) + [0] * ec_count
    for i in range(len(data)):
        coef = res[i]
        if coef != 0:
            for j in range(1, len(gen)):
                res[i + j] ^= _gf_mul(gen[j], coef)
    return res[len(data) :]


# (version, total_data_codewords, ec_codewords_per_block, alignment_centers)
# All using 1 block for ECC-L (Versions 1..5 cover up to 106 bytes)
_VERSIONS = [
    (1, 19, 7, []),
    (2, 34, 10, [6, 18]),
    (3, 55, 15, [6, 22]),
    (4, 80, 20, [6, 26]),
    (5, 108, 26, [6, 30]),
]

# Precomputed 15-bit format info for ECC-L (01) and masks 0..7 with BCH + XOR 0x5412
_FORMAT_BITS_L = [
    0x77C4,  # mask 0
    0x72F3,  # mask 1
    0x7DAA,  # mask 2
    0x789D,  # mask 3
    0x662F,  # mask 4
    0x6318,  # mask 5
    0x6C41,  # mask 6
    0x6976,  # mask 7
]


def encode_qr_matrix(text: str) -> list[list[int]]:
    raw = text.encode("utf-8")
    chosen = None
    for v, data_cw, ec_cw, align in _VERSIONS:
        # 4 bits mode + 8 bits len + data + 4 bits terminator
        if len(raw) + 2 <= data_cw:
            chosen = (v, data_cw, ec_cw, align)
            break
    if not chosen:
        raise ValueError("URL too long for compact QR encoder (max 106 bytes).")

    version, data_cw, ec_cw, align = chosen
    size = 17 + 4 * version

    # Build bit stream: Byte mode (0100), 8-bit length, payload, terminator, pad bytes
    bits: list[int] = []

    def push_bits(val: int, count: int) -> None:
        for b in range(count - 1, -1, -1):
            bits.append((val >> b) & 1)

    push_bits(0b0100, 4)
    push_bits(len(raw), 8)
    for byte in raw:
        push_bits(byte, 8)
    # Terminator (up to 4 zero bits)
    term = min(4, data_cw * 8 - len(bits))
    push_bits(0, term)
    while len(bits) % 8 != 0:
        bits.append(0)
    codewords = [
        sum(bits[i + j] << (7 - j) for j in range(8))
        for i in range(0, len(bits), 8)
    ]
    pad_bytes = (0xEC, 0x11)
    p_idx = 0
    while len(codewords) < data_cw:
        codewords.append(pad_bytes[p_idx % 2])
        p_idx += 1

    ec = _rs_remainder(codewords, ec_cw)
    all_cw = codewords + ec
    stream_bits: list[int] = []
    for cw in all_cw:
        for b in range(7, -1, -1):
            stream_bits.append((cw >> b) & 1)

    # Initialize matrix (-1 = empty, 0 = white, 1 = black) and function mask
    grid = [[-1] * size for _ in range(size)]
    is_func = [[False] * size for _ in range(size)]

    def set_func(r: int, c: int, val: int) -> None:
        if 0 <= r < size and 0 <= c < size:
            grid[r][c] = val
            is_func[r][c] = True

    def place_finder(r0: int, c0: int) -> None:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = r0 + dr, c0 + dc
                if not (0 <= r < size and 0 <= c < size):
                    continue
                if dr in (-1, 7) or dc in (-1, 7):
                    set_func(r, c, 0)
                elif dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4):
                    set_func(r, c, 1)
                else:
                    set_func(r, c, 0)

    place_finder(0, 0)
    place_finder(0, size - 7)
    place_finder(size - 7, 0)

    # Alignment pattern(s)
    for ar in align:
        for ac in align:
            if (ar == 6 and ac == 6) or (ar == 6 and ac == size - 7) or (ar == size - 7 and ac == 6):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    val = 1 if (abs(dr) == 2 or abs(dc) == 2 or (dr == 0 and dc == 0)) else 0
                    set_func(ar + dr, ac + dc, val)

    # Timing patterns
    for i in range(8, size - 8):
        val = 1 if i % 2 == 0 else 0
        if not is_func[6][i]:
            set_func(6, i, val)
        if not is_func[i][6]:
            set_func(i, 6, val)

    # Dark module & reserve format info areas
    set_func(size - 8, 8, 1)
    for i in range(9):
        if not is_func[8][i]:
            set_func(8, i, 0)
        if not is_func[i][8]:
            set_func(i, 8, 0)
    for i in range(8):
        set_func(8, size - 1 - i, 0)
        if i < 7:
            set_func(size - 1 - i, 8, 0)

    # Place data bits zig-zag bottom-to-top, right-to-left
    bit_idx = 0
    upward = True
    col = size - 1
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not is_func[r][c]:
                    b = stream_bits[bit_idx] if bit_idx < len(stream_bits) else 0
                    bit_idx += 1
                    # Apply Mask 0: (r + c) % 2 == 0
                    if (r + c) % 2 == 0:
                        b ^= 1
                    grid[r][c] = b
        upward = not upward
        col -= 2

    # Write format bits for Mask 0, ECC-L
    fmt = _FORMAT_BITS_L[0]
    for i in range(15):
        bit = (fmt >> (14 - i)) & 1
        # Horizontal / top-left
        if i < 6:
            grid[8][i] = bit
        elif i < 8:
            grid[8][i + 1] = bit
        else:
            grid[8][size - 15 + i] = bit
        # Vertical
        if i < 8:
            grid[size - 1 - i][8] = bit
        elif i == 8:
            grid[7][8] = bit
        else:
            grid[14 - i][8] = bit

    return grid


def qr_svg(text: str, module_px: int = 6, quiet: int = 4) -> str:
    grid = encode_qr_matrix(text)
    size = len(grid)
    total = (size + 2 * quiet) * module_px
    rects = [
        f'<rect x="{(c + quiet) * module_px}" y="{(r + quiet) * module_px}" width="{module_px}" height="{module_px}"/>'
        for r in range(size)
        for c in range(size)
        if grid[r][c] == 1
    ]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total} {total}" '
        f'width="{total}" height="{total}" shape-rendering="crispEdges">'
        f'<rect width="100%" height="100%" fill="#FFFFFF"/>'
        f'<g fill="#1F1B1A">{"".join(rects)}</g>'
        f'</svg>'
    )
