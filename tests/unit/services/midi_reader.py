"""A small Standard MIDI File reader, enough to check what the writer wrote."""

import struct

Event = tuple[int, str, bytes]


def read(data: bytes) -> tuple[int, int, list[list[Event]]]:
    """The format, the ticks per quarter and each track as ``(tick, kind, payload)`` events.

    The kind is ``meta:XX`` (the type in hex), ``on`` or ``off`` (``on:N`` and ``off:N`` on a channel above 0) or ``program``
    (its payload is the channel and the program); a note's payload is its key and velocity."""
    assert data[:4] == b"MThd"
    _, fmt, count, division = struct.unpack(">IHHH", data[4:14])
    tracks: list[list[Event]] = []
    at = 14
    for _ in range(count):
        assert data[at : at + 4] == b"MTrk"
        (size,) = struct.unpack(">I", data[at + 4 : at + 8])
        body, at = data[at + 8 : at + 8 + size], at + 8 + size
        tracks.append(_events(body))
    assert at == len(data)
    return fmt, division, tracks


def _vlq(body: bytes, at: int) -> tuple[int, int]:
    value = 0
    while True:
        byte = body[at]
        at += 1
        value = (value << 7) | (byte & 0x7F)
        if not byte & 0x80:
            return value, at


def _events(body: bytes) -> list[Event]:
    events: list[Event] = []
    at = tick = 0
    while at < len(body):
        delta, at = _vlq(body, at)
        tick += delta
        status = body[at]
        if status == 0xFF:
            kind = body[at + 1]
            size, at = _vlq(body, at + 2)
            events.append((tick, f"meta:{kind:02x}", body[at : at + size]))
            at += size
        elif status & 0xF0 == 0xC0:
            events.append((tick, "program", bytes([status & 0x0F, body[at + 1]])))
            at += 2
        else:
            kind, channel = ("on" if status & 0xF0 == 0x90 else "off"), status & 0x0F
            events.append(
                (tick, kind if channel == 0 else f"{kind}:{channel}", body[at + 1 : at + 3])
            )
            at += 3
    return events
