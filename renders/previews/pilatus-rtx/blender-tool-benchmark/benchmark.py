"""Replay two matched Blender tool calls and count their text locally."""
import asyncio
from contextlib import contextmanager
import json
import os
from pathlib import Path
import secrets
import shutil
import site
import socket
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
VENDOR = HERE / 'cli_blender' / 'vendor' / 'blender_mcp'
CLI_SRC = HERE / 'cli_blender' / 'src'
ULTRA = ROOT / 'blender-mcp'
ADDONS = Path(os.environ['APPDATA']) / 'Blender Foundation/Blender/5.3/scripts/addons'
BLENDER = Path('C:/Program Files/Blender Foundation/Blender 5.3/blender.exe')
SOURCE = HERE.parent / 'passenger-mcp/pilatus-3d-passenger.blend'
INSPECT = (
    "import bpy, json\n"
    "names = ('Look to the track', 'Hand', 'Upper sleeve', 'Forearm sleeve')\n"
    "print(json.dumps({n: bpy.data.objects[n].parent.name for n in names}, sort_keys=True))"
)
EDIT = 'from passenger_edit import render_passenger\nprint(render_passenger())'
SCENARIO = 'Adjust the Pilatus passenger eyeline and brace the hand against the seat. Render previews at frames 265, 278 and 329.'
WINDOWS_IMPORTS = f'import site, sys; site.addsitedir({str(HERE / "mcp-v1")!r}); '


def env_for(port):
    return {**os.environ,
            'APPDATA': str(HERE / 'appdata'),
            'BLENDER_USER_RESOURCES': str(HERE / 'blender-user'),
            'BLENDER_PORT': str(port), 'BLENDER_HOST': '127.0.0.1',
            'BLENDER_CLI_PORT': str(port), 'BLENDER_CLI_NO_AUTOSTART': '1',
            'BLENDER_MCP_TOKEN': secrets.token_hex(24), 'BLENDER_MCP_LITE': '1',
            'PYTHONPATH': os.pathsep.join(map(str, (CLI_SRC, VENDOR / 'mcp', HERE / 'mcp-v1', HERE / 'deps', site.getusersitepackages()))),
            'PYTHONUTF8': '1', 'TIKTOKEN_CACHE_DIR': str(HERE / 'tokenizer')}


@contextmanager
def blender_session(arm, run_dir):
    sys.path.insert(0, str(ROOT / 'video_workflows/motion_labs_3d'))
    from gpu_guard import gpu_slot, watch_gpu

    with socket.socket() as host:
        host.bind(('127.0.0.1', 0))
        port = host.getsockname()[1]
    env = env_for(port)
    common = ('import sys; sys.path[:0] = ' + repr(list(map(str, (HERE, ROOT / 'video_workflows', ADDONS)))))
    base = [str(BLENDER), '--background', '--factory-startup', '--gpu-backend', 'vulkan',
            '--debug-gpu-backend-no-fallback', '--gpu-device', '10de/28a1/0',
            '--gpu-device-no-fallback']
    input_scene = run_dir / 'input.blend'
    if input_scene.is_file():
        base.append(str(input_scene))
    if arm == 'ultra':
        launch = ['--python-expr', common + '; from blender_mcp import _axsock; '
                                            f'_axsock.serve_forever("127.0.0.1", {port})']
    else:
        launch = ['--python-expr', common, '--python', str(CLI_SRC / 'blender_cli/_bootstrap.py'),
                  '--', '--addon-dir', str(VENDOR / 'addon'), '--host', '127.0.0.1', '--port', str(port)]

    with gpu_slot() as sample, (run_dir / 'blender.log').open('w', encoding='utf-8') as log:
        start = time.perf_counter()
        proc = subprocess.Popen(base + launch, env=env, stdout=log, stderr=subprocess.STDOUT)
        with watch_gpu(proc, run_dir, sample):
            try:
                while proc.poll() is None and time.perf_counter() - start < 25:
                    try:
                        with socket.create_connection(('127.0.0.1', port), timeout=.3):
                            break
                    except OSError:
                        time.sleep(.10)
                else:
                    raise RuntimeError(f'{arm} Blender bridge could not start. See {log.name}.')
                yield env, time.perf_counter() - start
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=10)


async def ultra_calls(env, folder):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    requests = [{'name': 'execute_blender_code', 'arguments': {'code': code}} for code in (INSPECT, EDIT)]
    exchanges = []
    with (folder / 'gateway.log').open('w', encoding='utf-8') as log:
        gateway = (WINDOWS_IMPORTS + f'sys.path.insert(0, {str(ULTRA)!r}); '
                   f'import runpy; runpy.run_path({str(ULTRA / "mcp_server.py")!r}, run_name="__main__")')
        server = StdioServerParameters(command=sys.executable, args=['-c', gateway], env=env)
        async with stdio_client(server, errlog=log) as (reader, writer):
            async with ClientSession(reader, writer) as session:
                await session.initialize()
                available = (await session.list_tools()).tools
                schemas = [tool.model_dump(mode='json', exclude_none=True) for tool in available]
                for request in requests:
                    start = time.perf_counter()
                    reply = await session.call_tool(request['name'], request['arguments'])
                    response = '\n'.join(part.text for part in reply.content)
                    if reply.isError:
                        raise RuntimeError(response)
                    exchanges.append({'request': request, 'response': response, 'seconds': time.perf_counter() - start})
    return schemas, exchanges


def cli_calls(env):
    executable = [sys.executable, '-c', WINDOWS_IMPORTS + 'from blender_cli.cli import main; main()']
    help_text = subprocess.check_output(executable + ['--help'], env=env, encoding='utf-8')
    exchanges = []
    for code in (INSPECT, EDIT):
        args = ['exec', '-c', code]
        start = time.perf_counter()
        response = subprocess.run(executable + args, env=env, capture_output=True, encoding='utf-8', timeout=90)
        if response.returncode:
            raise RuntimeError(response.stdout + response.stderr)
        exchanges.append({'request': ['blender-cli', *args], 'response': response.stdout + response.stderr,
                          'seconds': time.perf_counter() - start})
    return help_text, exchanges


def main():
    os.environ['TIKTOKEN_CACHE_DIR'] = str(HERE / 'tokenizer')
    sys.path[:0] = [str(HERE / 'mcp-v1'), str(HERE / 'deps')]
    site.addsitedir(str(HERE / 'mcp-v1'))
    import tiktoken

    encode = tiktoken.get_encoding('o200k_base').encode_ordinary

    def count(value):
        text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, separators=(',', ':'))
        return len(encode(text))

    root = HERE / time.strftime('run-%Y%m%d-%H%M%S')
    root.mkdir()
    results = {}
    # Alternate run order to avoid always giving one tool the warmed shader cache.
    for repeat, order in enumerate((('ultra', 'cli'), ('cli', 'ultra'), ('ultra', 'cli')), 1):
        for arm in order:
            print(f'Running {arm}, replicate {repeat}', flush=True)
            folder = root / f'{arm}-{repeat}'
            folder.mkdir()
            shutil.copyfile(SOURCE, folder / 'input.blend')
            with blender_session(arm, folder) as (env, boot_seconds):
                schema, calls = asyncio.run(ultra_calls(env, folder)) if arm == 'ultra' else cli_calls(env)
            assert 'Forearm sleeve' in calls[0]['response'], calls[0]['response']
            assert 'NVIDIA GeForce RTX 4050 Laptop GPU' in calls[1]['response'], calls[1]['response']
            assert all((folder / f'frame-{frame}.png').stat().st_size > 1000 for frame in (265, 278, 329))
            trip = [count(call['request']) + count(call['response']) for call in calls]
            used_tools = [tool for tool in schema if tool['name'] == 'execute_blender_code'] if arm == 'ultra' else []
            entry = {'arm': arm, 'replicate': repeat, 'startup_seconds': boot_seconds,
                     'tools_exposed': len(schema) if arm == 'ultra' else None,
                     'discovery_tokens': count(schema), 'used_tool_schema_tokens': count(used_tools) if used_tools else 0,
                     'prompt_tokens': count(SCENARIO), 'call_tokens': trip, 'calls': calls}
            results[folder.name] = entry
            (root / 'report.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
            (folder / 'discovery.txt').write_text(schema if arm == 'cli' else json.dumps(schema, indent=2), encoding='utf-8')
            print(f'{folder.name}: {trip} exchange tokens, discovery {count(schema)}, '
                  f'edit and render {calls[1]["seconds"]:.2f}s', flush=True)
    assert len(results) == 6
    print(root)


if __name__ == '__main__':
    main()
