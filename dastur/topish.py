"""Tarmoqda o'zini e'lon qilgan televizorlarni mDNS (Bonjour) orqali topadi.

Qurilmalarga ulanilmaydi: faqat ular o'zi tarqatadigan nom, model va manzil o'qiladi.
"""
import socket
import struct
import time

AIRPLAY = "_airplay._tcp.local"
ATV = "_androidtvremote2._tcp.local"
CAST = "_googlecast._tcp.local"
ADB_TLS = "_adb-tls-connect._tcp.local"
ADB_PAIR = "_adb-tls-pairing._tcp.local"
SERVICES = (AIRPLAY, ATV, CAST, ADB_TLS, ADB_PAIR)
PTR, TXT, SRV, A = 12, 16, 33, 1

APPLE = {
    "AppleTV3,1": "Apple TV (3-avlod)", "AppleTV3,2": "Apple TV (3-avlod)",
    "AppleTV5,3": "Apple TV HD (2015)", "AppleTV6,2": "Apple TV 4K (2017)",
    "AppleTV11,1": "Apple TV 4K (2021)", "AppleTV14,1": "Apple TV 4K (2022)",
}


def encode(name):
    # Nusxa nomida nuqta bo'lishi mumkin, shuning uchun nomlar qismlar ro'yxati sifatida yuradi
    return b"".join(bytes([len(p)]) + p for p in name) + b"\0"


def query(name, kind):
    return struct.pack(">6H", 0, 0, 1, 0, 0, 0) + encode(name) + struct.pack(">2H", kind, 0x8001)


def split(service):
    return tuple(p.encode() for p in service.split("."))


def read_name(data, pos):
    parts, after, jumps = [], None, 0
    while True:
        size = data[pos]
        if size == 0:
            pos += 1
            break
        if size & 0xC0 == 0xC0:
            jumps += 1
            if jumps > 20:
                raise ValueError("buzilgan paket")
            after = after or pos + 2
            pos = struct.unpack(">H", data[pos:pos + 2])[0] & 0x3FFF
        else:
            parts.append(data[pos + 1:pos + 1 + size])
            pos += 1 + size
    return tuple(parts), after or pos


def parse(data, sender, found):
    """Bitta javob paketidagi yozuvlarni found lug'atiga qo'shadi."""
    _, flags, qd, an, ns, ar = struct.unpack(">6H", data[:12])
    if not flags & 0x8000:
        return
    pos = 12
    for _ in range(qd):
        pos = read_name(data, pos)[1] + 4
    for _ in range(an + ns + ar):
        name, pos = read_name(data, pos)
        kind, _, _, size = struct.unpack(">2HIH", data[pos:pos + 10])
        pos += 10
        body = data[pos:pos + size]
        if kind == PTR:
            found["ptr"].setdefault(name, set()).add(read_name(data, pos)[0])
            found["from"][read_name(data, pos)[0]] = sender
        elif kind == SRV and size > 6:
            found["srv"][name] = (struct.unpack(">H", body[4:6])[0], read_name(data, pos + 6)[0])
        elif kind == A and size == 4:
            found["a"][name] = socket.inet_ntoa(body)
        elif kind == TXT:
            fields, i = {}, 0
            while i < len(body):
                key, _, value = body[i + 1:i + 1 + body[i]].decode("utf-8", "replace").partition("=")
                fields[key.lower()] = value
                i += 1 + body[i]
            found["txt"][name] = fields
        pos += size


def collect(my_ip, services=SERVICES, seconds=2.5):
    found = {"ptr": {}, "srv": {}, "txt": {}, "a": {}, "from": {}}
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(my_ip))
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 255)
        sock.bind((my_ip, 0))
        sock.settimeout(0.2)

        def send(name, kind):
            try:
                sock.sendto(query(name, kind), ("224.0.0.251", 5353))
            except OSError:
                pass  # tarmoq uzilgan yoki Mac ruxsat bermagan: ro'yxat bo'sh qoladi

        def listen(until):
            while time.time() < until:
                try:
                    data, sender = sock.recvfrom(9000)
                    parse(data, sender[0], found)
                except socket.timeout:
                    continue
                except (ValueError, IndexError, struct.error):
                    continue  # buzilgan paket
                except OSError:
                    return

        for _ in range(2):
            for s in services:
                send(split(s), PTR)
            listen(time.time() + seconds / 2)
        missing = [n for names in found["ptr"].values() for n in names]
        missing = [(n, k) for n in missing for k, box in ((SRV, "srv"), (TXT, "txt")) if n not in found[box]]
        for name, kind in missing[:80]:
            send(name, kind)
        if missing:
            listen(time.time() + 1)
    finally:
        sock.close()
    return found


def instances(found, service):
    for name in found["ptr"].get(split(service), ()):
        port, host = found["srv"].get(name, (None, None))
        yield {"name": name[0].decode("utf-8", "replace"), "port": port,
               "ip": found["a"].get(host) or found["from"].get(name),
               "txt": found["txt"].get(name, {})}


def summarize(found, my_ip):
    tvs = {}
    cast = {i["ip"]: i["txt"] for i in instances(found, CAST)}
    for i in instances(found, ATV):
        info = cast.get(i["ip"], {})
        tvs[i["ip"]] = {"kind": "android", "ip": i["ip"], "name": info.get("fn") or i["name"],
                        "model": info.get("md", "")}
    for i in instances(found, ADB_TLS):
        tv = tvs.setdefault(i["ip"], {"kind": "android", "ip": i["ip"], "name": "Android qurilma", "model": ""})
        tv["port"] = i["port"]
    for i in instances(found, ADB_PAIR):
        tv = tvs.setdefault(i["ip"], {"kind": "android", "ip": i["ip"], "name": "Android qurilma", "model": ""})
        tv["pair"] = i["port"]
    for i in instances(found, AIRPLAY):
        model = i["txt"].get("model", "")
        if model.startswith("AppleTV"):  # Mac, iPhone va kolonkalar ko'rsatilmaydi
            tvs[i["ip"]] = {"kind": "apple", "ip": i["ip"], "name": i["name"],
                            "model": APPLE.get(model, "Apple TV (" + model + ")"),
                            "version": i["txt"].get("osvers", "")}
    return [tv for ip, tv in sorted(tvs.items(), key=lambda x: str(x[0])) if ip and ip != my_ip]


def televizorlar(my_ip):
    return summarize(collect(my_ip), my_ip)


def adb_port(my_ip, ip):
    """Juftlangan qurilmaning ulanish porti (u har safar o'zgaradi)."""
    for i in instances(collect(my_ip, (ADB_TLS,), 1.6), ADB_TLS):
        if i["ip"] == ip and i["port"]:
            return i["port"]
    return None
