#!/usr/bin/env python3
# Sends IPv6 neighbor solicitations for a target address out of an interface
# and waits for a matching neighbor advertisement.
# Usage: solicit.py <ifname> <target> [<seconds>]
# Exits 0 on an advertisement, 1 if none arrives in time (default 10s).
import select
import socket
import struct
import sys
import time

ICMPV6_NS = 135
ICMPV6_NA = 136

ifname, target = sys.argv[1], sys.argv[2]
taddr = socket.inet_pton(socket.AF_INET6, target)
ifindex = socket.if_nametoindex(ifname)
with open(f"/sys/class/net/{ifname}/address") as f:
    hwaddr = bytes.fromhex(f.read().strip().replace(":", ""))

# Solicited-node multicast address ff02::1:ffXX:XXXX of the target.
snma = socket.inet_ntop(
    socket.AF_INET6, bytes.fromhex("ff0200000000000000000001ff") + taddr[13:]
)

sock = socket.socket(socket.AF_INET6, socket.SOCK_RAW, socket.IPPROTO_ICMPV6)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, ifname.encode())
sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_MULTICAST_HOPS, 255)

# The kernel fills in the ICMPv6 checksum. Option 1: source link-layer address.
solicit = struct.pack("!BBHI", ICMPV6_NS, 0, 0, 0) + taddr + bytes([1, 1]) + hwaddr

seconds = float(sys.argv[3]) if len(sys.argv) > 3 else 10
deadline = time.monotonic() + seconds
while time.monotonic() < deadline:
    sock.sendto(solicit, (snma, 0, 0, ifindex))
    end = time.monotonic() + 0.5
    while (left := end - time.monotonic()) > 0:
        if not select.select([sock], [], [], left)[0]:
            break
        packet, (src, *_) = sock.recvfrom(1500)
        if packet[0] == ICMPV6_NA and packet[8:24] == taddr:
            print(f"advertisement for {target} from {src}")
            sys.exit(0)
sys.exit(1)
