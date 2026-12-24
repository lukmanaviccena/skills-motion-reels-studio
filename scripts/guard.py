import re
import shutil
import time
from pathlib import Path



def require(ok, reason):
    if not ok:
        raise SystemExit(reason)


def resources(folder):
    require(shutil.disk_usage(folder).free >= 5 * 1024**3, 'Disk tersisa kurang dari 5 GiB')
    if not Path('/proc/meminfo').exists():
        return None
    mem = {k: int(v) // 1024 for k, v in re.findall(r'^(\w+):\s+(\d+)', Path('/proc/meminfo').read_text(), re.M)}
    available = mem['MemAvailable']
    require(not mem['SwapTotal'] or mem['SwapFree'] >= 150, 'Swap tersisa kurang dari 150 MiB')
    base = Path('/sys/fs/cgroup')
    if (base / 'memory.swap.max').exists():
        limit = (base / 'memory.swap.max').read_text().strip()
        if limit.isdigit() and int(limit):
            require(int(limit) - int((base / 'memory.swap.current').read_text()) >= 150 * 1024**2, 'Swap cgroup kurang dari 150 MiB')
    for limit, used in [('memory.max', 'memory.current'), ('memory/memory.limit_in_bytes', 'memory/memory.usage_in_bytes')]:
        if (base / limit).exists():
            cap = (base / limit).read_text().strip()
            if cap.isdigit():
                available = min(available, (int(cap) - int((base / used).read_text())) // 1024**2)
    require(available >= 100, 'RAM kritis, pekerjaan dihentikan')
    return available



def preflight(folder, minimum):
    for retry in range(4):
        ram = resources(folder)
        if ram is None or ram >= minimum:
            return ram
        require(retry < 3, f'RAM tersedia {ram} MiB, perlu {minimum} MiB. Tunda render.')
        time.sleep(30)
