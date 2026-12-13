#!/usr/bin/env python3
"""Local HTTP -> HTTPS RPC shim for gnokey behind an egress proxy.

Some sandboxes route egress through an HTTP CONNECT proxy that gnokey's
RPC client cannot use directly (TLS handshake errors). This shim listens
on 127.0.0.1:26658 as plain HTTP, and for each connection opens a
CONNECT tunnel through $https_proxy to the Onyx RPC, wraps it in TLS
(verifying the real hostname), and pipes bytes both ways.

Usage:
    python3 scripts/rpc_shim.py &          # then use:
    gnokey query ... -remote http://127.0.0.1:26658
    gnokey maketx ... -remote http://127.0.0.1:26658 -chainid onyx-1

If your network reaches the RPC directly, you do not need this shim;
use -remote https://rpc.onyx.testnets.gno.land:443 instead.
"""
import os
import select
import socket
import ssl
import sys
import threading
from urllib.parse import urlparse

UPSTREAM_HOST = os.environ.get("GNOMES_RPC_HOST", "rpc.onyx.testnets.gno.land")
UPSTREAM_PORT = int(os.environ.get("GNOMES_RPC_PORT", "443"))
LISTEN = ("127.0.0.1", int(os.environ.get("GNOMES_SHIM_PORT", "26658")))


def open_upstream() -> ssl.SSLSocket:
    proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
    if proxy:
        p = urlparse(proxy)
        sock = socket.create_connection((p.hostname, p.port), timeout=30)
        req = f"CONNECT {UPSTREAM_HOST}:{UPSTREAM_PORT} HTTP/1.1\r\nHost: {UPSTREAM_HOST}:{UPSTREAM_PORT}\r\n"
        if p.username:
            import base64

            cred = base64.b64encode(f"{p.username}:{p.password}".encode()).decode()
            req += f"Proxy-Authorization: Basic {cred}\r\n"
        req += "\r\n"
        sock.sendall(req.encode())
        resp = b""
        while b"\r\n\r\n" not in resp:
            chunk = sock.recv(4096)
            if not chunk:
                raise ConnectionError("proxy closed during CONNECT")
            resp += chunk
        if b" 200 " not in resp.split(b"\r\n", 1)[0]:
            raise ConnectionError(f"CONNECT failed: {resp[:120]!r}")
    else:
        sock = socket.create_connection((UPSTREAM_HOST, UPSTREAM_PORT), timeout=30)
    ctx = ssl.create_default_context()
    ctx.set_alpn_protocols(["http/1.1"])
    return ctx.wrap_socket(sock, server_hostname=UPSTREAM_HOST)


def pipe(a: socket.socket, b: socket.socket) -> None:
    try:
        while True:
            r, _, _ = select.select([a, b], [], [], 60)
            if not r:
                break
            for s in r:
                data = s.recv(65536)
                if not data:
                    return
                (b if s is a else a).sendall(data)
    except OSError:
        pass
    finally:
        for s in (a, b):
            try:
                s.close()
            except OSError:
                pass


def handle(client: socket.socket, upstream: ssl.SSLSocket) -> None:
    # Rewrite the Host header: the upstream load balancer routes by vhost
    # and 404s on "Host: 127.0.0.1:26658".
    buf = b""
    try:
        while b"\r\n\r\n" not in buf and len(buf) < 65536:
            chunk = client.recv(65536)
            if not chunk:
                client.close(); upstream.close(); return
            buf += chunk
        head, _, rest = buf.partition(b"\r\n\r\n")
        lines = head.split(b"\r\n")
        lines = [l for l in lines if not l.lower().startswith(b"host:")]
        lines.insert(1, f"Host: {UPSTREAM_HOST}".encode())
        lines=[l for l in lines if not l.lower().startswith(b"user-agent:")]
        lines.insert(2, b"User-Agent: curl/8.5.0")
        if not any(l.lower().startswith(b"accept:") for l in lines):
            lines.insert(3, b"Accept: */*")
        lines=[l for l in lines if not l.lower().startswith(b"connection:")]
        lines.append(b"Connection: close")
        upstream.sendall(b"\r\n".join(lines) + b"\r\n\r\n" + rest)
    except OSError:
        client.close(); upstream.close(); return
    pipe(client, upstream)


def main() -> int:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(LISTEN)
    srv.listen(16)
    print(f"shim listening on http://{LISTEN[0]}:{LISTEN[1]} -> https://{UPSTREAM_HOST}:{UPSTREAM_PORT}",
          file=sys.stderr)
    while True:
        client, _ = srv.accept()
        try:
            upstream = open_upstream()
        except Exception as e:  # noqa: BLE001 - report and keep serving
            print(f"upstream error: {e}", file=sys.stderr)
            client.close()
            continue
        threading.Thread(target=handle, args=(client, upstream), daemon=True).start()


if __name__ == "__main__":
    raise SystemExit(main())
