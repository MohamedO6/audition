#!/usr/bin/env python3
"""Open a web page in headless Chrome/Edge and photograph it at real sizes.

Used by quality_gate.py for HTML files and URLs. Standard library only: it
talks to the browser over the DevTools protocol with a minimal WebSocket
client, because the browser's own `--screenshot` flag cannot show a true phone
width and fires before entrance animations finish.
"""
import base64
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request

# 1920x870 and 1366x625 are what is left of common screens once the browser's
# own tabs and address bar are drawn. Layouts tuned only at 16:9 break there.
VIEWPORTS = ((1920, 870), (1600, 900), (1366, 625), (390, 844))
KEYS = {
    "ArrowRight": 39, "ArrowLeft": 37, "ArrowDown": 40, "ArrowUp": 38,
    "PageDown": 34, "PageUp": 33, "Enter": 13, "Space": 32,
}
OVERFLOW_JS = (
    "Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth)"
)


class WebProbeError(Exception):
    """The browser could not be started or driven."""


def find_browser():
    override = os.environ.get("AUDITION_BROWSER")
    if override:
        return override if os.path.isfile(override) else shutil.which(override)
    for name in ("google-chrome", "google-chrome-stable", "chromium",
                 "chromium-browser", "microsoft-edge", "chrome", "msedge"):
        found = shutil.which(name)
        if found:
            return found
    paths = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        root = os.environ.get(var)
        if root:
            paths.append(os.path.join(root, "Google", "Chrome", "Application", "chrome.exe"))
            paths.append(os.path.join(root, "Microsoft", "Edge", "Application", "msedge.exe"))
    return next((p for p in paths if os.path.isfile(p)), None)


def encode_frame(payload, opcode=1, mask=None):
    """One masked client-to-server WebSocket frame."""
    mask = mask or os.urandom(4)
    size = len(payload)
    if size < 126:
        head = struct.pack("!BB", 0x80 | opcode, 0x80 | size)
    elif size < 65536:
        head = struct.pack("!BBH", 0x80 | opcode, 0x80 | 126, size)
    else:
        head = struct.pack("!BBQ", 0x80 | opcode, 0x80 | 127, size)
    return head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload))


def read_message(read):
    """Return (opcode, payload) of the next message, joining fragments.

    `read(n)` must return exactly n bytes.
    """
    opcode, parts = None, []
    while True:
        first, second = read(2)
        size = second & 0x7F
        if size == 126:
            size = struct.unpack("!H", read(2))[0]
        elif size == 127:
            size = struct.unpack("!Q", read(8))[0]
        body = read(size)
        code = first & 0x0F
        if code >= 8:  # control frames may arrive between fragments
            return code, body
        opcode = code or opcode
        parts.append(body)
        if first & 0x80:
            return opcode, b"".join(parts)


class _DevTools:
    def __init__(self, ws_url, timeout=30):
        url = urllib.parse.urlsplit(ws_url)
        self.sock = socket.create_connection((url.hostname, url.port), timeout=timeout)
        self.file = self.sock.makefile("rb")
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall(
            (f"GET {url.path} HTTP/1.1\r\nHost: {url.netloc}\r\nUpgrade: websocket\r\n"
             f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
             "Sec-WebSocket-Version: 13\r\n\r\n").encode()
        )
        if b" 101 " not in self.file.readline():
            raise WebProbeError("browser refused the DevTools connection")
        while self.file.readline() not in (b"\r\n", b""):
            pass
        self.next_id = 0
        self.events = []

    def _read(self, size):
        data = self.file.read(size)
        if len(data) != size:
            raise WebProbeError("browser closed the connection")
        return data

    def call(self, method, **params):
        self.next_id += 1
        wanted = self.next_id
        self.sock.sendall(encode_frame(
            json.dumps({"id": wanted, "method": method, "params": params}).encode()
        ))
        while True:
            opcode, body = read_message(self._read)
            if opcode == 8:
                raise WebProbeError("browser closed the connection")
            if opcode == 9:
                self.sock.sendall(encode_frame(body, opcode=10))
            if opcode not in (1, 2):
                continue
            message = json.loads(body)
            if message.get("id") == wanted:
                if "error" in message:
                    raise WebProbeError(f"{method}: {message['error'].get('message')}")
                return message.get("result", {})
            if "method" in message:
                self.events.append(message)

    def close(self):
        self.file.close()
        self.sock.close()


def page_problems(events):
    """Unique uncaught errors, console errors, and failed requests."""
    urls, found = {}, []
    for event in events:
        name, p = event["method"], event.get("params", {})
        if name == "Network.requestWillBeSent":
            urls[p.get("requestId")] = p.get("request", {}).get("url", "")
        elif name == "Runtime.exceptionThrown":
            d = p.get("exceptionDetails", {})
            text = (d.get("exception") or {}).get("description") or d.get("text", "")
            found.append("uncaught: " + text.splitlines()[0][:200] if text else "uncaught error")
        elif name == "Runtime.consoleAPICalled" and p.get("type") == "error":
            text = " ".join(str(a.get("value", a.get("description", ""))) for a in p.get("args", []))
            found.append("console.error: " + text[:200])
        elif name == "Network.loadingFailed" and not p.get("canceled"):
            url = urls.get(p.get("requestId"), "")
            found.append(f"failed request: {url[:160]} ({p.get('errorText', '')})")
        elif name == "Network.responseReceived":
            r = p.get("response", {})
            if r.get("status", 0) >= 400:
                found.append(f"HTTP {r['status']}: {r.get('url', '')[:160]}")
    return list(dict.fromkeys(found))


def _start(browser, profile):
    args = [
        browser, "--headless=new", "--remote-debugging-port=0",
        f"--user-data-dir={profile}", "--no-first-run", "--no-default-browser-check",
        "--hide-scrollbars", "--mute-audio",
        # Otherwise every run downloads tens of megabytes of browser components.
        "--disable-component-update", "--disable-background-networking", "about:blank",
    ]
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        args.insert(1, "--no-sandbox")  # Chrome will not start as root without it
    # Temporary files go into the profile, which is deleted afterwards.
    env = {**os.environ, "TEMP": profile, "TMP": profile, "TMPDIR": profile}
    proc = subprocess.Popen(
        args, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    port_file = os.path.join(profile, "DevToolsActivePort")
    deadline = time.time() + 30
    while time.time() < deadline and proc.poll() is None:
        try:
            with open(port_file, encoding="ascii") as f:
                port = int(f.readline())
            local = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with local.open(f"http://127.0.0.1:{port}/json", timeout=5) as r:
                pages = json.load(r)
            return proc, next(p["webSocketDebuggerUrl"] for p in pages if p["type"] == "page")
        except (OSError, ValueError, StopIteration):
            time.sleep(0.1)
    proc.kill()
    raise WebProbeError("headless browser did not start")


def probe(target, out, press=None, steps=0, settle=2.5, viewports=VIEWPORTS):
    """Screenshot `target` at each viewport, pressing `press` `steps` times.

    Returns {"shots": [...], "problems": [...], "overflow": [...]}.
    """
    if press and press not in KEYS:
        raise WebProbeError(f"unknown key '{press}' (use one of: {', '.join(KEYS)})")
    browser = find_browser()
    if not browser:
        raise WebProbeError("no Chrome, Chromium, or Edge found (set AUDITION_BROWSER)")
    if "://" not in target:
        target = "file://" + urllib.request.pathname2url(os.path.abspath(target))
        target = target.replace("file://///", "file:///")
    os.makedirs(out, exist_ok=True)
    for old in os.listdir(out):  # shots from an earlier round would mislead
        if old.startswith("web_") and old.endswith(".png"):
            os.remove(os.path.join(out, old))
    profile = tempfile.mkdtemp(prefix="profile_", dir=os.path.abspath(out))
    proc = tools = None
    shots, overflow = [], []
    try:
        proc, ws_url = _start(browser, profile)
        tools = _DevTools(ws_url)
        for domain in ("Page", "Runtime", "Network"):
            tools.call(f"{domain}.enable")
        for width, height in viewports:
            tools.call("Emulation.setDeviceMetricsOverride", width=width, height=height,
                       deviceScaleFactor=1, mobile=width < 600)
            result = tools.call("Page.navigate", url=target)
            if result.get("errorText"):
                raise WebProbeError(f"page did not load: {result['errorText']}")
            for step in range(steps + 1 if press else 1):
                if step:
                    key = {"key": " " if press == "Space" else press, "code": press,
                           "windowsVirtualKeyCode": KEYS[press]}
                    tools.call("Input.dispatchKeyEvent", type="keyDown", **key)
                    tools.call("Input.dispatchKeyEvent", type="keyUp", **key)
                time.sleep(settle)
                extra = tools.call("Runtime.evaluate", expression=OVERFLOW_JS,
                                   returnByValue=True).get("result", {}).get("value") or 0
                label = f"{width}x{height}" + (f" step {step}" if press else "")
                if extra > 1:
                    overflow.append(f"{label}: {int(extra)}px wider than the window")
                data = tools.call("Page.captureScreenshot", format="png")["data"]
                path = os.path.join(out, f"web_{width}x{height}_{step}.png")
                with open(path, "wb") as f:
                    f.write(base64.b64decode(data))
                shots.append({"view": label, "path": path})
        return {"shots": shots, "problems": page_problems(tools.events), "overflow": overflow}
    except (OSError, ValueError) as exc:
        raise WebProbeError(str(exc) or type(exc).__name__) from exc
    finally:
        if tools:
            try:
                tools.call("Browser.close")
            except (OSError, ValueError, WebProbeError):
                pass
            tools.close()
        if proc:
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        for _ in range(20):  # Windows releases the profile a moment after exit
            shutil.rmtree(profile, ignore_errors=True)
            if not os.path.exists(profile):
                break
            time.sleep(0.25)


if __name__ == "__main__":
    sys.exit("Use: audition.py gate <page.html or URL>")
