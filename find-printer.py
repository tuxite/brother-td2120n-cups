#!/usr/bin/env python3
"""Find Brother TD printers on the local network with mDNS (Bonjour), no extra package.

Prints one CUPS URI per printer found, e.g.
    socket://BRN0080771234AB.local:9100    Brother TD-2120N

The URI uses the printer's .local host name, so it keeps working when DHCP
gives the printer a new address (needs avahi-daemon + nss-mdns, as on most
desktop distributions).

Usage: python3 find-printer.py [--all] [--timeout SECONDS]
       --all: list every raw-port (port 9100) printer, not only the TD series
"""
import argparse
import socket
import struct
import time

SERVICE = "_pdl-datastream._tcp.local"
MDNS = ("224.0.0.251", 5353)
PTR, TXT, SRV = 12, 16, 33


def query(name, qtype):
    header = struct.pack(">HHHHHH", 0, 0, 1, 0, 0, 0)
    labels = b"".join(bytes([len(p)]) + p.encode() for p in name.split(".")) + b"\0"
    return header + labels + struct.pack(">HH", qtype, 0x8001)   # QU: unicast reply


def read_name(data, pos):
    """Read a (possibly compressed) DNS name, return (name, position after it)."""
    parts, end, jumps = [], None, 0
    while True:
        length = data[pos]
        if length & 0xC0 == 0xC0:           # pointer
            if end is None:
                end = pos + 2
            pos = ((length & 0x3F) << 8) | data[pos + 1]
            jumps += 1
            if jumps > 20:
                raise ValueError("loop in DNS name")
            continue
        if length == 0:
            return ".".join(parts), (end if end is not None else pos + 1)
        parts.append(data[pos + 1:pos + 1 + length].decode("utf-8", "replace"))
        pos += 1 + length


def records(data):
    """Yield (name, type, rdata offset, rdata length) for every record of a reply."""
    _, flags, qd, an, ns, ar = struct.unpack(">HHHHHH", data[:12])
    pos = 12
    for _ in range(qd):
        _, pos = read_name(data, pos)
        pos += 4
    for _ in range(an + ns + ar):
        name, pos = read_name(data, pos)
        rtype, _, _, rdlen = struct.unpack(">HHIH", data[pos:pos + 10])
        pos += 10
        yield name, rtype, pos, rdlen
        pos += rdlen


def discover(timeout):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 255)
    sock.settimeout(0.3)
    sock.sendto(query(SERVICE, PTR), MDNS)
    instances = {}                          # instance -> {"host":..., "port":..., "ty":...}
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            data, _ = sock.recvfrom(9000)
        except socket.timeout:
            continue
        try:
            for name, rtype, pos, rdlen in records(data):
                if rtype == PTR and name.lower() == SERVICE.lower():
                    instances.setdefault(read_name(data, pos)[0], {})
                elif rtype == SRV and name.lower().endswith(SERVICE.lower()):
                    port = struct.unpack(">H", data[pos + 4:pos + 6])[0]
                    host = read_name(data, pos + 6)[0]
                    instances.setdefault(name, {}).update(host=host, port=port)
                elif rtype == TXT and name.lower().endswith(SERVICE.lower()):
                    end, p = pos + rdlen, pos
                    while p < end:
                        n = data[p]
                        key, _, value = data[p + 1:p + 1 + n].decode("utf-8", "replace").partition("=")
                        if key.lower() == "ty":
                            instances.setdefault(name, {})["ty"] = value
                        p += 1 + n
        except (IndexError, ValueError, struct.error):
            continue                        # malformed packet: ignore
    return instances


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--all", action="store_true", help="list every port 9100 printer")
    parser.add_argument("--timeout", type=float, default=3.0)
    args = parser.parse_args()

    found = 0
    for instance, info in sorted(discover(args.timeout).items()):
        if "host" not in info:
            continue
        label = info.get("ty") or instance.split("." + SERVICE)[0]
        if not args.all and "TD-" not in label:
            continue
        print("socket://{}:{}\t{}".format(info["host"].rstrip("."), info["port"], label))
        found += 1
    return 0 if found else 1


if __name__ == "__main__":
    raise SystemExit(main())
