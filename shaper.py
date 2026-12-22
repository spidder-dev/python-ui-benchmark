"""A slow network between the browser and an app, for every kind of traffic.

Chrome's own network emulation (DevTools, CDP Network.emulateNetworkConditions) delays page requests
but not WebSocket messages, so apps that talk over a WebSocket looked faster on a slow network than
they are. This proxy slows everything the same way, at the TCP level:

- every byte waits half the round trip in each direction (so a request and its answer take one round
  trip, and a WebSocket message and its reply too);
- each direction is one shared link with a fixed bandwidth, so files queue behind each other as on a
  real connection;
- a new connection waits one round trip before any data flows, as a TCP handshake does.

    python3 shaper.py LISTEN_PORT UPSTREAM_PORT CONTROL_PORT

The profile is switched while it runs, so an app keeps one address for every test:

    curl http://127.0.0.1:CONTROL_PORT/desktop     # no delay (the default)
    curl http://127.0.0.1:CONTROL_PORT/phone       # 150 ms round trip, 1.6 Mbps down, 750 kbps up
    curl http://127.0.0.1:CONTROL_PORT/far         # 300 ms round trip, 10 Mbps down, 5 Mbps up
"""
import asyncio
import sys

PROFILES = {   # round trip (s), down (bit/s), up (bit/s)
    "desktop": (0.0, None, None),
    "phone": (0.150, 1.6e6, 750e3),
    "far": (0.300, 10e6, 5e6),
}
CHUNK = 4096


class Link:
    """One direction of the connection: a queue with a bandwidth, then a fixed delay."""

    def __init__(self, bps, delay):
        self.bps, self.delay, self.free_at = bps, delay, 0.0

    def deliver_at(self, n):
        now = asyncio.get_running_loop().time()
        if not self.bps:
            return now + self.delay
        start = max(now, self.free_at)
        self.free_at = start + n * 8 / self.bps
        return self.free_at + self.delay


class Network:
    def __init__(self):
        self.use("desktop")

    def use(self, name):
        rtt, down, up = PROFILES[name]
        self.name, self.rtt = name, rtt
        self.down, self.up = Link(down, rtt / 2), Link(up, rtt / 2)


net = Network()


async def pipe(reader, writer, link):
    queue = asyncio.Queue()
    loop = asyncio.get_running_loop()

    async def receive():
        while True:
            data = await reader.read(CHUNK)
            await queue.put((link.deliver_at(len(data)) if data else loop.time() + link.delay, data))
            if not data:
                return

    async def send():
        while True:
            at, data = await queue.get()
            wait = at - loop.time()
            if wait > 0:
                await asyncio.sleep(wait)
            if not data:
                if writer.can_write_eof():
                    writer.write_eof()
                return
            writer.write(data)
            await writer.drain()

    await asyncio.gather(receive(), send())


async def handle(client_reader, client_writer, upstream):
    rtt, down, up = net.rtt, net.down, net.up
    try:
        if rtt:
            await asyncio.sleep(rtt)   # the TCP handshake's round trip
        server_reader, server_writer = await asyncio.open_connection("127.0.0.1", upstream)
    except OSError:
        client_writer.close()
        return
    try:
        await asyncio.gather(pipe(client_reader, server_writer, up), pipe(server_reader, client_writer, down))
    except (ConnectionError, OSError):
        pass
    finally:
        for w in (client_writer, server_writer):
            w.close()


async def control(reader, writer):
    line = (await reader.readline()).decode("latin-1")
    name = line.split(" ")[1].strip("/") if " " in line else ""
    if name in PROFILES:
        net.use(name)
        body, status = f"{name}\n", "200 OK"
    else:
        body, status = f"profiles: {', '.join(PROFILES)}; now {net.name}\n", "404 Not Found" if name else "200 OK"
    writer.write(f"HTTP/1.1 {status}\r\nContent-Length: {len(body)}\r\nConnection: close\r\n\r\n{body}".encode())
    await writer.drain()
    writer.close()


async def main(listen, upstream, ctl):
    s1 = await asyncio.start_server(lambda r, w: handle(r, w, upstream), "127.0.0.1", listen)
    s2 = await asyncio.start_server(control, "127.0.0.1", ctl)
    async with s1, s2:
        await asyncio.gather(s1.serve_forever(), s2.serve_forever())


if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])))
