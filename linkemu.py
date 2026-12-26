"""User-space link emulator: TCP proxy adding one-way delay and a rate limit per direction.
Usage: python3 linkemu.py <listen_port> <target_port> <rtt_ms> <rate_mbit>  (rate 0 = unlimited)
Models propagation delay and serialization at a bottleneck. Does NOT model packet loss,
TCP congestion control on the emulated path, or MTU segmentation."""
import asyncio, sys, time
LP, TP, RTT, RATE = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
D = RTT / 2000.0
async def pipe(reader, writer):
    q = asyncio.Queue(); link_free = [0.0]
    async def sender():
        while True:
            item = await q.get()
            if item is None: break
            due, data = item
            dt = due - time.monotonic()
            if dt > 0: await asyncio.sleep(dt)
            writer.write(data); await writer.drain()
        try: writer.close()
        except Exception: pass
    st = asyncio.create_task(sender())
    try:
        while True:
            data = await reader.read(65536)
            if not data: break
            t = time.monotonic()
            start = max(t, link_free[0])
            link_free[0] = start + (len(data) * 8 / (RATE * 1e6) if RATE > 0 else 0)
            await q.put((link_free[0] + D, data))
    except Exception: pass
    await q.put(None); await st
async def handle(cr, cw):
    sr, sw = await asyncio.open_connection('127.0.0.1', TP)
    for s in (cw.get_extra_info('socket'), sw.get_extra_info('socket')):
        import socket; s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    await asyncio.gather(pipe(cr, sw), pipe(sr, cw))
async def main():
    srv = await asyncio.start_server(handle, '127.0.0.1', LP)
    print("PROXY READY", flush=True)
    async with srv: await srv.serve_forever()
asyncio.run(main())
