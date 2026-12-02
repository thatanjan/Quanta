"""Pure EDID byte parser (no I/O). Input is the raw EDID blob."""

from __future__ import annotations


def _parse_edid(data: bytes) -> dict:
    """Extract PNP manufacturer id, manufacture date and HDR EOTFs from
    a raw EDID blob (block 0 + CEA-861 extension blocks)."""
    info: dict = {"mfg": "", "date": "", "hdr": []}

    # Manufacturer ID: bytes 8-9 big-endian; bit 15 reserved, then three
    # 5-bit ASCII letters (offset 0x40) at shifts 10, 5, 0.
    v = (data[8] << 8) | data[9]
    letters = [(v >> 10) & 0x1F, (v >> 5) & 0x1F, v & 0x1F]
    info["mfg"] = "".join(chr(0x40 + c) for c in letters if 1 <= c <= 26)

    week, year = data[16], data[17] + 1990
    if 1 <= week <= 255:
        info["date"] = f"{year}, week {week}"
    elif year >= 1990:
        info["date"] = str(year)

    # CEA-861 extension blocks: HDR video data block (tag 6) lists EOTFs.
    ext_count = data[126] if len(data) >= 127 else 0
    for i in range(ext_count):
        off = 128 * (i + 1)
        if off + 4 > len(data) or data[off] != 0x02:
            continue
        p = off + 3
        for _ in range((data[off + 2] >> 4) & 0x0F):
            if p >= off + 128:
                break
            header = data[p]
            tag, length = header >> 5, header & 0x7F
            if tag == 6 and length >= 1 and p + 1 < off + 128:
                eotf = data[p + 1]
                if eotf & 0x01:
                    info["hdr"].append("Traditional Gamma")
                if eotf & 0x02:
                    info["hdr"].append("HDR10 (PQ)")
                if eotf & 0x04:
                    info["hdr"].append("HLG")
            p += 1 + length
    return info
