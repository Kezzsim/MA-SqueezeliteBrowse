"""Keep the lab's SlimProto TCP port open during MA/LMS restarts."""

import asyncio
from contextlib import suppress


async def copy(reader, writer):
    while chunk := await reader.read(65536):
        writer.write(chunk)
        await writer.drain()


async def connect():
    # Docker's shared network alias follows whichever server switch.sh started.
    async with asyncio.timeout(25):
        while True:
            try:
                return await asyncio.open_connection("active-server", 3483)
            except OSError:
                await asyncio.sleep(0.25)


async def forward(player, downstream):
    upstream = None
    tasks = set()
    try:
        started = asyncio.get_running_loop().time()
        server, upstream = await connect()
        elapsed = asyncio.get_running_loop().time() - started
        print(f"SlimProto backend connected after {elapsed:.2f}s")
        tasks = {
            asyncio.create_task(copy(player, upstream)),
            asyncio.create_task(copy(server, downstream)),
        }
        # A new server requires a fresh HELO. Never replay packets from a closed session.
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    except TimeoutError:
        print("No SlimProto backend ready within 25s")
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        for writer in (downstream, upstream):
            if writer:
                writer.close()
                with suppress(ConnectionError):
                    await writer.wait_closed()


async def main():
    server = await asyncio.start_server(forward, "0.0.0.0", 3483)
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
