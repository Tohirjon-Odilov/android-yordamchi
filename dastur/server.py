#!/usr/bin/env python3
"""Android Yordamchi: telefon, planshet va TV qutilar uchun mahalliy yordamchi.

Faqat Python standart kutubxonasi ishlatiladi. Server faqat 127.0.0.1 da tinglaydi
va har bir so'rovda tasodifiy kalitni talab qiladi.
"""
import base64
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
import zipfile
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import topish

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.expanduser("~"), ".android-yordamchi")
TOKEN = secrets.token_urlsafe(24)
LAUNCHER = "uz.yordamchi.ekran"
MIC = "uz.yordamchi.mikrofon"
IDLE_LIMIT = 15 * 60
last_seen = time.time()
busy = 0
lock = threading.Lock()


class Xato(Exception):
    """Foydalanuvchiga ko'rsatiladigan xato."""


# ---------- ADB ----------

def find_adb():
    exe = "adb.exe" if os.name == "nt" else "adb"
    home = os.path.expanduser("~")
    for path in (
        os.path.join(home, "Library/Android/sdk/platform-tools", exe),
        os.path.join(os.environ.get("LOCALAPPDATA", home), "Android", "Sdk", "platform-tools", exe),
        os.path.join(home, "Android/Sdk/platform-tools", exe),
        shutil.which("adb"),
        os.path.join(DATA, "platform-tools", exe),
    ):
        if path and os.path.isfile(path):
            return path
    return None


ADB = find_adb()
ADB_URL = "https://dl.google.com/android/repository/platform-tools-latest-%s.zip"


def get_adb():
    """Google'ning rasmiy platform-tools to'plamini foydalanuvchi papkasiga yuklaydi."""
    global ADB
    system = {"darwin": "darwin", "win32": "windows"}.get(sys.platform, "linux")
    os.makedirs(DATA, exist_ok=True)
    archive = os.path.join(DATA, "platform-tools.zip")
    try:
        with urllib.request.urlopen(ADB_URL % system, timeout=60) as r, open(archive, "wb") as f:
            shutil.copyfileobj(r, f)
        with zipfile.ZipFile(archive) as z:
            z.extractall(DATA)
    except (OSError, zipfile.BadZipFile):
        raise Xato("ADB yuklanmadi. Internetni tekshirib, qayta bosing.")
    finally:
        if os.path.exists(archive):
            os.remove(archive)
    ADB = find_adb()
    if not ADB:
        raise Xato("ADB yuklandi, lekin ichidan kerakli fayl topilmadi.")
    if os.name != "nt":
        os.chmod(ADB, 0o755)
    return {"ok": True}


def adb(*args, serial=None, timeout=40):
    if not ADB:
        raise Xato("Avval ADB'ni yuklab oling: tugmasi birinchi sahifaning tepasida.")
    cmd = [ADB] + (["-s", serial] if serial else []) + list(args)
    flags = 0x08000000 if os.name == "nt" else 0
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           stdin=subprocess.DEVNULL, timeout=timeout, creationflags=flags)
    except subprocess.TimeoutExpired:
        raise Xato("Qurilma javob bermadi. Ulanishni tekshirib, qayta urinib ko'ring.")
    return p.stdout.decode("utf-8", "replace").replace("\r", "").strip()


def sh(serial, command, timeout=40):
    out = adb("shell", command, serial=serial, timeout=timeout)
    if re.match(r"(adb|error): .*(device|unauthorized|offline|closed)", out):
        raise Xato("Qurilma bilan aloqa uzildi. Ro'yxatni yangilab, qayta ulaning.")
    return out


def soft(serial, command, timeout):
    """Sekin qurilmada bitta hisobot chiqmasa, qolgan tekshiruv to'xtab qolmasin."""
    try:
        return sh(serial, command, timeout)
    except Xato:
        return ""


def prop(serial, name):
    return sh(serial, "getprop " + name)


def devices():
    result = []
    for line in adb("devices", "-l").splitlines():
        m = re.match(r"(\S+)\s+(device|unauthorized|offline|no permissions)\b(.*)", line)
        if not m:
            continue
        serial, state, rest = m.groups()
        model = re.search(r"model:(\S+)", rest)
        result.append({"serial": serial, "state": state,
                       "model": model.group(1).replace("_", " ") if model else serial})
    return result


def check_serial(serial):
    if serial not in [d["serial"] for d in devices() if d["state"] == "device"]:
        raise Xato("Qurilma ulanmagan yoki ekranida ruxsat berilmagan.")
    return serial


# ---------- O'zgarishlar tarixi (hammasini qaytarish uchun) ----------

def state_path(serial):
    ident = prop(serial, "ro.serialno") or serial
    model = prop(serial, "ro.product.model")
    name = re.sub(r"[^A-Za-z0-9_.-]", "_", model + "-" + ident)
    return os.path.join(DATA, name + ".json")


def load_state(serial):
    try:
        with open(state_path(serial), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"disabled": {}, "anim": None, "home": None}


def save_state(serial, state):
    os.makedirs(DATA, exist_ok=True)
    path = state_path(serial)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)


# ---------- Topish va ulanish ----------

def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))  # paket yuborilmaydi, faqat tarmoq kartasi aniqlanadi
        return s.getsockname()[0]
    except OSError:
        raise Xato("Kompyuter Wi-Fi tarmog'iga ulanmagan.")
    finally:
        s.close()


def scan():
    me = local_ip()
    base = me.rsplit(".", 1)[0]

    def probe(ip):
        try:
            socket.create_connection((ip, 5555), 1.0).close()
            return ip
        except OSError:
            return None

    ips = ["%s.%d" % (base, i) for i in range(1, 255)]
    with ThreadPoolExecutor(65) as pool:
        named = pool.submit(topish.televizorlar, me)
        ports = [ip for ip in pool.map(probe, ips) if ip and ip != me]
        tvs = named.result()
    for tv in tvs:
        if tv["ip"] in ports and tv["kind"] == "android":
            tv["port"] = 5555
    known = {tv["ip"] for tv in tvs}
    tvs += [{"kind": "android", "ip": ip, "name": "Android qurilma", "model": "", "port": 5555}
            for ip in ports if ip not in known]
    return {"me": me, "tvs": tvs}


def clean_addr(addr, default_port=None):
    addr = (addr or "").strip()
    if default_port and ":" not in addr:
        addr += ":" + default_port
    m = re.match(r"^(\d{1,3}(?:\.\d{1,3}){3}):(\d{1,5})$", addr)
    if not m or any(int(x) > 255 for x in m.group(1).split(".")):
        raise Xato("Manzil 192.168.1.25 yoki 192.168.1.25:5555 ko'rinishida bo'lishi kerak.")
    return addr


def connect(addr):
    addr = clean_addr(addr, "5555")
    out = adb("connect", addr, timeout=20)
    if "failed to authenticate" in out or any(
            d["serial"] == addr and d["state"] == "unauthorized" for d in devices()):
        return {"serial": addr, "waiting": True}
    if "connected to" not in out:
        if not addr.endswith(":5555"):
            raise Xato("Ulanib bo'lmadi. Bu qurilma avval kod bilan juftlanishi kerak: Wireless debugging ichida "
                       "\"Pair device with pairing code\"ni oching va qayta qidiring.")
        raise Xato("Ulanib bo'lmadi. Qurilmada tarmoq orqali debugging yoqilganini va "
                   "ikkalasi bitta Wi-Fi'da ekanini tekshiring.")
    return {"serial": addr}


def pair(addr, code):
    addr = clean_addr(addr)
    if not re.match(r"^\d{6}$", code or ""):
        raise Xato("Kod 6 ta raqamdan iborat.")
    out = adb("pair", addr, code, timeout=30)
    if "Successfully paired" not in out:
        raise Xato("Juftlash o'tmadi. Kod va port telefon oynasidagi bilan bir xilmi, tekshiring.")
    ip = addr.split(":")[0]
    for _ in range(4):  # juftlangach ulanish porti alohida e'lon qilinadi
        port = topish.adb_port(local_ip(), ip)
        if port:
            return connect("%s:%d" % (ip, port))
    return {"ok": True}


# ---------- Diagnostika ----------

def num(pattern, text, default=None):
    m = re.search(pattern, text, re.M)
    return int(m.group(1)) if m else default


def disk_kb(serial):
    """Yangi Android'da KB, 5-6 versiyalarda "12.5G" ko'rinishidagi jadvalni o'qiydi."""
    unit = {"K": 1, "M": 1024, "G": 1024 ** 2, "T": 1024 ** 3}
    for command in ("df -k /data 2>/dev/null", "df /data 2>/dev/null"):
        for line in reversed(sh(serial, command).splitlines()):
            m = re.search(r"\s([\d.]+)([KMGT]?)\s+([\d.]+)([KMGT]?)\s+([\d.]+)([KMGT]?)(?=\s|$)", line)
            if m:
                size = [float(m.group(i)) * unit[m.group(i + 1) or "K"] for i in (1, 3, 5)]
                return {"total": int(size[0]), "free": int(size[2])}
    return None


def info(serial):
    p = dict(re.findall(r"^\[(.+?)\]: \[(.*?)\]$", sh(serial, "getprop"), re.M))
    mem = sh(serial, "cat /proc/meminfo")
    total = num(r"^MemTotal:\s+(\d+)", mem, 0)
    avail = num(r"^MemAvailable:\s+(\d+)", mem)
    if avail is None:
        avail = num(r"^MemFree:\s+(\d+)", mem, 0) + num(r"^Cached:\s+(\d+)", mem, 0)
    disk = disk_kb(serial)
    bat = sh(serial, "dumpsys battery")
    battery = None
    if "present: true" in bat:
        health = {2: "yaxshi", 3: "qizib ketgan", 4: "ishdan chiqqan", 5: "kuchlanish yuqori",
                  6: "nosoz", 7: "sovuq"}.get(num(r"^\s*health: (\d+)", bat), "noma'lum")
        battery = {"level": num(r"^\s*level: (\d+)", bat), "health": health,
                   "temp": (num(r"^\s*temperature: (-?\d+)", bat, 0)) / 10}

    cpu = []
    for m in re.finditer(r"^\s*([\d.]+)% \d+/([^:\s]+)", soft(serial, "dumpsys cpuinfo", 60), re.M):
        if float(m.group(1)) >= 3:
            cpu.append({"name": m.group(2), "value": float(m.group(1))})
    memtext = soft(serial, "dumpsys meminfo", 90)
    block = re.search(r"Total PSS by process:\n(.*?)\n\s*\n", memtext, re.S)
    ram = []
    for m in re.finditer(r"^\s*([\d,]+)\s*(?:K|kB): (\S+) \(pid", block.group(1) if block else "", re.M):
        ram.append({"name": m.group(2), "value": int(m.group(1).replace(",", "")) // 1024})

    crashes = {}
    drop = soft(serial, "dumpsys dropbox 2>/dev/null", 60)
    for m in re.finditer(r"(data_app|system_app|system_server)_(crash|anr|native_crash)\b[^\n]*\n\s*Process: ([\w.:]+)", drop):
        key = (m.group(3), "javob bermagan" if m.group(2) == "anr" else "qulagan")
        crashes[key] = crashes.get(key, 0) + 1
    crash_list = [{"name": k[0], "kind": k[1], "value": v}
                  for k, v in sorted(crashes.items(), key=lambda x: -x[1])[:8]]

    # Yozish tezligi: 32 MB vaqtinchalik fayl, darhol o'chiriladi
    speed = None
    if disk and disk["free"] > 200 * 1024:
        start = time.time()
        out = soft(serial, "dd if=/dev/zero of=/data/local/tmp/yordamchi.bin bs=1048576 count=32 && sync; "
                         "rm -f /data/local/tmp/yordamchi.bin", 90)
        if "32+0" in out:
            speed = round(32 / max(time.time() - start, 0.01))

    tv = "tv" in p.get("ro.build.characteristics", "") or \
        "android.software.leanback" in sh(serial, "pm list features")
    result = {
        "model": (p.get("ro.product.manufacturer", "") + " " + p.get("ro.product.model", "")).strip(),
        "android": p.get("ro.build.version.release", "?"), "sdk": int(p.get("ro.build.version.sdk", "0") or 0),
        "patch": p.get("ro.build.version.security_patch", ""),
        "chip": p.get("ro.soc.model") or p.get("ro.board.platform") or p.get("ro.hardware", "?"),
        "abi": p.get("ro.product.cpu.abi", "?"),
        "cores": num(r"(\d+)", sh(serial, "grep -c ^processor /proc/cpuinfo"), 0),
        "tv": tv, "ram_total": total // 1024, "ram_free": avail // 1024,
        "disk_total": disk["total"] // 1024 if disk else 0, "disk_free": disk["free"] // 1024 if disk else 0,
        "battery": battery, "cpu": cpu[:6], "ram": ram[:8], "crashes": crash_list, "speed": speed,
    }
    result["advice"] = advise(result)
    return result


def advise(r):
    out = []

    def add(level, title, text):
        out.append({"level": level, "title": title, "text": text})

    if r["disk_total"]:
        free = 100 * r["disk_free"] / r["disk_total"]
        if free < 10:
            add("bad", "Xotira deyarli to'lgan", "Bo'sh joy %d%%. Qotishning eng ko'p uchraydigan sababi shu. "
                "Video va keraksiz ilovalarni o'chirib, kamida 15%% bo'shating." % free)
        elif free < 20:
            add("warn", "Xotirada joy kam", "Bo'sh joy %d%%. 20%% dan ko'p bo'lsa, qurilma tezroq ishlaydi." % free)
    if r["ram_total"] and r["ram_total"] < 2100:
        add("warn", "Operativ xotira kichik", "Jami %d MB. Bir vaqtda kam ilova oching, keraksizlarini "
            "Tozalash bo'limida o'chiring." % r["ram_total"])
    elif r["ram_total"] and r["ram_free"] < r["ram_total"] * 0.15:
        add("warn", "Operativ xotira band", "Bo'sh qismi %d MB. Quyidagi ro'yxatda eng ko'p joy olgan "
            "ilovalarga qarang." % r["ram_free"])
    for c in r["cpu"]:
        if c["value"] >= 25 and "." in c["name"]:  # nomida nuqta borlar ilova, qolgani tizim jarayoni
            add("warn", c["name"] + " protsessorni band qilyapti",
                "Yuklama %d%%. Qurilma bo'sh turganda ham shunday bo'lsa, sababchi shu ilova." % c["value"])
    for c in r["crashes"]:
        if c["value"] >= 3:
            add("warn", c["name"] + " tez-tez " + ("qotgan" if c["kind"] == "javob bermagan" else "qulagan"),
                "%d marta. Uni yangilang yoki o'chirib qayta o'rnating." % c["value"])
    b = r["battery"]
    if b and b["temp"] >= 43:
        add("bad", "Qurilma qizigan", "Batareya %.0f°C. Qiziganda tizim tezlikni o'zi pasaytiradi." % b["temp"])
    if b and b["health"] not in ("yaxshi", "noma'lum"):
        add("bad", "Batareya holati: " + b["health"], "Ustaga ko'rsatish kerak.")
    if r["speed"] is not None and r["speed"] < 25:
        add("warn", "Xotira chipi sekin", "Yozish tezligi taxminan %d MB/s. Bu temirga bog'liq, dastur bilan "
            "to'liq tuzalmaydi." % r["speed"])
    if not out:
        add("good", "Jiddiy muammo ko'rinmadi", "Sekinlik sezilsa, Tezlashtirish bo'limidan boshlang.")
    return out


# ---------- Ilovalarni tozalash ----------

def catalog():
    with open(os.path.join(HERE, "ilovalar.json"), encoding="utf-8") as f:
        return json.load(f)


def packages(serial, flag=""):
    return set(re.findall(r"^package:(\S+)$", sh(serial, "pm list packages " + flag), re.M))


def in_use(serial):
    """Hozir ishlatilayotgan muhim ilovalar: bularni o'chirib bo'lmaydi."""
    text = sh(serial, "settings get secure default_input_method; settings get secure sms_default_application; "
                      "settings get secure dialer_default_application; "
                      "cmd package resolve-activity --brief -c android.intent.category.HOME "
                      "-a android.intent.action.MAIN 2>/dev/null")
    used = set(re.findall(r"^([\w.]+)(?:/|$)", text, re.M))
    for role in ("DIALER", "SMS", "HOME", "BROWSER"):
        used |= set(re.findall(r"[\w.]+", sh(serial, "cmd role get-role-holders android.app.role.%s 2>/dev/null" % role))) \
            if role != "BROWSER" else set()
    return used


def apps(serial):
    installed, active, used = packages(serial), packages(serial, "-e"), in_use(serial)
    state = load_state(serial)
    result = []
    for group in catalog():
        for pkg, name, note in group["apps"]:
            if pkg in active and pkg not in used:
                result.append({"pkg": pkg, "name": name, "note": note, "group": group["name"],
                               "safe": group["safe"]})
    off = [{"pkg": k, "name": v.get("name", k)} for k, v in state["disabled"].items()]
    return {"apps": result, "disabled": off, "total": len(installed)}


def disable(serial, pkgs):
    known = {a[0]: a[1] for g in catalog() for a in g["apps"]}
    used, state = in_use(serial), load_state(serial)
    done, failed = [], []
    for pkg in pkgs:
        if pkg not in known or pkg in used:
            failed.append(pkg)
            continue
        out = sh(serial, "pm disable-user --user 0 " + pkg)
        if "new state: disabled" in out:
            method = "disable"
        elif "Success" in sh(serial, "pm uninstall -k --user 0 " + pkg):
            method = "uninstall"
        else:
            failed.append(known[pkg])
            continue
        state["disabled"][pkg] = {"name": known[pkg], "method": method}
        save_state(serial, state)
        done.append(known[pkg])
    return {"done": done, "failed": failed}


def restore(serial, pkgs):
    state = load_state(serial)
    done, failed = [], []
    for pkg in pkgs:
        entry = state["disabled"].get(pkg)
        if not entry:
            continue
        if entry["method"] == "disable":
            ok = "new state: enabled" in sh(serial, "pm enable --user 0 " + pkg)
        else:
            out = sh(serial, "cmd package install-existing --user 0 %s || pm install-existing %s" % (pkg, pkg))
            ok = "installed for user" in out
        if ok:
            del state["disabled"][pkg]
            save_state(serial, state)
            done.append(entry["name"])
        else:
            failed.append(entry["name"])
    return {"done": done, "failed": failed}


# ---------- Tezlashtirish ----------

ANIM = ("window_animation_scale", "transition_animation_scale", "animator_duration_scale")


def animation(serial, fast):
    state = load_state(serial)
    if fast:
        if state["anim"] is None:
            state["anim"] = {k: sh(serial, "settings get global " + k) for k in ANIM}
            save_state(serial, state)
        for k in ANIM:
            sh(serial, "settings put global %s 0.5" % k)
        if sh(serial, "settings get global " + ANIM[0]) != "0.5":
            raise Xato("Qurilma sozlamani o'zgartirishga ruxsat bermadi. Xiaomi'da dasturchi sozlamalaridan "
                       "\"USB debugging (Security settings)\" ni ham yoqing.")
    elif state["anim"] is not None:
        for k, v in state["anim"].items():
            if re.match(r"^[\d.]+$", v):
                sh(serial, "settings put global %s %s" % (k, v))
            else:
                sh(serial, "settings delete global " + k)
        state["anim"] = None
        save_state(serial, state)
    return {"fast": state["anim"] is not None}


def free_kb(serial):
    return (disk_kb(serial) or {"free": 0})["free"]


def clear_cache(serial):
    before = free_kb(serial)
    sh(serial, "pm trim-caches 999999999999", 180)
    time.sleep(2)
    return {"freed": max(0, (free_kb(serial) - before) // 1024)}


def optimize(serial):
    if int(prop(serial, "ro.build.version.sdk") or 0) < 24:
        raise Xato("Bu amal Android 7 va undan yangi versiyalarda ishlaydi.")
    out = sh(serial, "cmd package compile -m speed-profile -a", 1800)
    if "Success" not in out:
        raise Xato("Qurilma bu amalni qo'llab-quvvatlamadi.")
    return {"ok": True}


# ---------- TV bosh ekrani ----------

def install(serial, apk, pkg):
    out = adb("install", "-r", os.path.join(HERE, "apk", apk), serial=serial, timeout=180)
    if "Success" not in out:
        reason = re.search(r"INSTALL_\w+", out)
        if reason and reason.group(0) == "INSTALL_FAILED_USER_RESTRICTED":
            raise Xato("Telefon o'rnatishni to'xtatdi. Dasturchi sozlamalarida \"Install via USB\" (USB orqali "
                       "o'rnatish) ni yoqing, qayta bosing va telefonda chiqqan so'rovga ruxsat bering.")
        raise Xato("Ilova o'rnatilmadi (%s). Qurilma ekranida so'rov chiqqan bo'lsa, ruxsat bering."
                   % (reason.group(0) if reason else "ruxsat berilmadi"))
    if pkg not in packages(serial):
        raise Xato("Ilova o'rnatilmadi.")


def current_home(serial):
    out = sh(serial, "cmd package resolve-activity --brief -a android.intent.action.MAIN "
                     "-c android.intent.category.HOME 2>/dev/null")
    m = re.search(r"^([\w.]+/[\w.$]+)$", out, re.M)
    return m.group(1) if m else ""


def show_home(serial):
    """Home tugmasini bosib, bizning ekran haqiqatan ochilganini tekshiradi."""
    sh(serial, "input keyevent 224; input keyevent 3")
    for _ in range(8):
        time.sleep(1)
        top = sh(serial, "dumpsys activity activities 2>/dev/null | grep -E 'ResumedActivity|mFocusedActivity'")
        if LAUNCHER + "/" in top and current_home(serial).startswith(LAUNCHER):
            return True
    return False


def launcher_on(serial, replace=False):
    state = load_state(serial)
    before = current_home(serial)
    install(serial, "ekran.apk", LAUNCHER)
    if before and not before.startswith((LAUNCHER, "android/")):
        state["home"] = before
        save_state(serial, state)
    sh(serial, "cmd package set-home-activity --user 0 %s/.Ekran 2>/dev/null" % LAUNCHER)
    if show_home(serial):
        return {"active": True}
    # Android TV'da zavod ekranining ustuvorligi yuqori: uni vaqtincha o'chirmasdan almashtirib bo'lmaydi
    old = current_home(serial).split("/")[0]
    if not old or old in ("android", LAUNCHER):
        return {"active": False}
    if not replace:
        return {"active": False, "old": old}
    for _ in range(3):
        old = current_home(serial).split("/")[0]
        if not old or old in ("android", LAUNCHER) or "settings" in old:
            break
        state.setdefault("home_disabled", []).append(old)
        save_state(serial, state)  # o'chirishdan oldin yoziladi, aloqa uzilsa ham qaytarish mumkin
        if "new state: disabled" not in sh(serial, "pm disable-user --user 0 " + old):
            break
    if show_home(serial):
        return {"active": True}
    enable_old_home(serial, state)
    sh(serial, "input keyevent 3")
    raise Xato("Bu quti bosh ekranni almashtirishga yo'l qo'ymadi. Zavod ekrani joyiga qaytarildi, "
               "qolgan bo'limlar ishlayveradi.")


def enable_old_home(serial, state):
    for pkg in list(state.get("home_disabled", [])):
        sh(serial, "pm enable --user 0 " + pkg)
        if pkg not in packages(serial, "-e"):
            raise Xato("Zavod bosh ekranini yoqib bo'lmadi. Qurilmani o'chirib yoqing va qayta bosing.")
        state["home_disabled"].remove(pkg)
        save_state(serial, state)


def launcher_off(serial):
    state = load_state(serial)
    enable_old_home(serial, state)  # avval eskisi yoqiladi, keyin yangisi o'chiriladi
    if state.get("home"):
        sh(serial, "cmd package set-home-activity --user 0 '%s' 2>/dev/null" % state["home"])
    if LAUNCHER in packages(serial):
        adb("uninstall", LAUNCHER, serial=serial)
    state["home"] = None
    save_state(serial, state)
    sh(serial, "input keyevent 3")
    return {"active": False}


# ---------- Mikrofon ----------

def mic_test(serial):
    install(serial, "mikrofon.apk", MIC)
    sh(serial, "pm grant %s android.permission.RECORD_AUDIO 2>/dev/null" % MIC)
    sh(serial, "input keyevent 224")
    run = secrets.token_hex(4)
    sh(serial, "am start -S -n %s/.Sinov --es run %s" % (MIC, run))
    results, finished, end = [], False, time.time() + 45
    while time.time() < end and not finished:
        time.sleep(1.5)
        results = []
        for line in sh(serial, "logcat -d -s YORDAMCHI_MIC:I").splitlines():
            m = re.search(r"YORDAMCHI_MIC\s*(?:\(\s*\d+\))?:\s*%s (.*)$" % run, line)
            if m and m.group(1) == "TAMOM":
                finished = True
            elif m:
                results.append(json.loads(m.group(1)))
    if not finished:
        raise Xato("Sinov tugamadi. Telefon qulfini ochib, ekranda chiqqan so'rovga ruxsat bering va qayta bosing.")
    folder = os.path.join(DATA, "ovoz")
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    for r in results:
        dest = os.path.join(folder, r["key"] + ".wav")
        adb("pull", "/sdcard/Android/data/%s/files/%s.wav" % (MIC, r["key"]), dest, serial=serial)
        if os.path.isfile(dest):
            with open(dest, "rb") as f:
                r["wav"] = base64.b64encode(f.read()).decode()
    shutil.rmtree(folder, ignore_errors=True)
    adb("uninstall", MIC, serial=serial)
    return {"results": results, "verdict": mic_verdict(results, int(prop(serial, "ro.build.version.sdk") or 0))}


def mic_verdict(results, sdk=31):
    ok = [r for r in results if not r.get("error")]
    heard = [r for r in ok if r["peak"] > -30]
    weak = [r for r in ok if -50 < r["peak"] <= -30]
    if not ok:
        return {"level": "bad", "title": "Tizim ovoz yozishni boshlay olmadi",
                "text": "Telefonni o'chirib yoqing va qayta sinang. Takrorlansa, sabab tizimda yoki audio chipda."}
    if all(r["zero"] for r in ok):
        return {"level": "bad", "title": "Mikrofondan umuman signal kelmadi",
                "text": ("Avval Sozlamalar > Maxfiylik ichida mikrofonga ruxsat yoqilganini tekshiring. Yoqilgan "
                         "bo'lsa, sabab" if sdk >= 31 else "Telefonni o'chirib yoqib, qayta sinang. Takrorlansa, "
                         "sabab") + " ko'proq temirda: mikrofon, shleyf yoki audio chip."}
    if len(heard) == len(results):
        return {"level": "good", "title": "Mikrofon ovozni eshityapti",
                "text": "Yozuvlarni tinglab ko'ring. Ovoz toza bo'lsa, mikrofon sog'lom, muammo ilova ruxsatida "
                        "yoki qo'ng'iroq sozlamasida."}
    if heard:
        return {"level": "warn", "title": "Ba'zi rejimlar eshityapti, ba'zilari yo'q",
                "text": "Telefonda bir nechta mikrofon bo'lsa, ulardan biri ishlamayotgan bo'lishi mumkin. "
                        "Yozuvlarni solishtirib tinglang va shu natijani ustaga ko'rsating."}
    if weak:
        return {"level": "warn", "title": "Ovoz juda past",
                "text": "Mikrofon teshigi tiqilgan yoki g'ilof yopib turgan bo'lishi mumkin. Tozalab, telefonga "
                        "yaqinroq gapirib qayta sinang."}
    return {"level": "bad", "title": "Deyarli faqat shovqin yozildi",
            "text": "Sinov paytida baland gapirgan bo'lsangiz, tizim ishlayapti, lekin mikrofon ovozni olmayapti. "
                    "Bu ko'proq temir nosozligiga o'xshaydi."}


# ---------- Hammasini qaytarish ----------

def undo_all(serial):
    r = restore(serial, list(load_state(serial)["disabled"]))
    animation(serial, False)
    if LAUNCHER in packages(serial) or load_state(serial).get("home_disabled"):
        launcher_off(serial)
    return r


def status(serial):
    s = load_state(serial)
    return {"fast": s["anim"] is not None, "disabled": len(s["disabled"]),
            "launcher": LAUNCHER in packages(serial) or bool(s.get("home_disabled"))}


# ---------- Uzoq amallar: brauzer so'rovni uzib qo'ymasligi uchun fonda bajariladi ----------

jobs = {}


def start_job(func):
    job = {"done": threading.Event(), "code": 200, "result": None}
    ident = secrets.token_hex(8)

    def work():
        global busy, last_seen
        with lock:
            busy += 1
        try:
            job["result"] = func()
        except Xato as e:
            job["code"], job["result"] = 400, {"error": str(e)}
        except Exception as e:  # kutilmagan xato ham oynada ko'rinsin
            job["code"], job["result"] = 500, {"error": "Kutilmagan xato: %s: %s" % (type(e).__name__, e)}
        finally:
            with lock:
                busy -= 1
                last_seen = time.time()
            job["done"].set()

    jobs[ident] = job
    threading.Thread(target=work, daemon=True).start()
    return ident


def wait_job(ident):
    job = jobs.get(ident)
    if not job:
        return 404, {"error": "Amal topilmadi. Qayta urinib ko'ring."}
    if not job["done"].wait(15):
        return 200, {"job": ident}
    jobs.pop(ident, None)
    return job["code"], job["result"]


ACTIONS = {
    "devices": lambda b: {"devices": devices()} if ADB else {"devices": [], "noadb": True},
    "get_adb": lambda b: get_adb(),
    "scan": lambda b: scan(),
    "connect": lambda b: connect(b.get("addr")),
    "pair": lambda b: pair(b.get("addr"), b.get("code")),
    "ping": lambda b: {"ok": True},
}
DEVICE_ACTIONS = {
    "info": lambda s, b: info(s),
    "apps": lambda s, b: apps(s),
    "disable": lambda s, b: disable(s, b.get("pkgs", [])),
    "restore": lambda s, b: restore(s, b.get("pkgs", [])),
    "animation": lambda s, b: animation(s, bool(b.get("fast"))),
    "cache": lambda s, b: clear_cache(s),
    "optimize": lambda s, b: optimize(s),
    "launcher_on": lambda s, b: launcher_on(s, bool(b.get("replace"))),
    "launcher_off": lambda s, b: launcher_off(s),
    "mic": lambda s, b: mic_test(s),
    "undo": lambda s, b: undo_all(s),
    "status": lambda s, b: status(s),
}


# Android ilova holatini diskka 10 soniyagacha kechikib yozadi. Kutilmasa, quti rozetkadan
# uzilganda o'zgarishlar yo'qoladi.
SAVED = {"disable", "restore", "launcher_on", "launcher_off", "undo"}


def device_action(name, body):
    serial = check_serial(body.get("serial"))
    result = DEVICE_ACTIONS[name](serial, body)
    if name in SAVED and not result.get("old"):
        time.sleep(12)
        soft(serial, "sync", 30)
    return result


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        return self.headers.get("Host") == "127.0.0.1:%d" % self.server.server_port

    def do_GET(self):
        if self.local() and self.path == "/":
            with open(os.path.join(HERE, "oyna.html"), "rb") as f:
                return self.reply(200, f.read(), "text/html")
        self.reply(404, {"error": "Topilmadi"})

    def do_POST(self):
        global last_seen
        if not self.local() or not secrets.compare_digest(self.headers.get("X-Kalit", ""), TOKEN):
            return self.reply(403, {"error": "Bu oyna eskirgan. Dasturni qayta oching."})
        name = self.path.rsplit("/", 1)[-1]
        last_seen = time.time()
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            if name == "job":
                ident = body.get("job")
            elif name in ACTIONS:
                ident = start_job(lambda: ACTIONS[name](body))
            elif name in DEVICE_ACTIONS:
                ident = start_job(lambda: device_action(name, body))
            else:
                return self.reply(404, {"error": "Topilmadi"})
            self.reply(*wait_job(ident))
        except (BrokenPipeError, ConnectionResetError):
            pass


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    url = "http://127.0.0.1:%d/#%s" % (server.server_port, TOKEN)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print("Android Yordamchi ochildi:", url, flush=True)
    if "--oynasiz" not in sys.argv:
        webbrowser.open(url)
    try:
        while busy or time.time() - last_seen < IDLE_LIMIT:
            time.sleep(5)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
