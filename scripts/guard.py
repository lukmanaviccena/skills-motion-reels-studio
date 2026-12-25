import re
from pathlib import Path



def require(ok, reason):
    if not ok:
        raise SystemExit(reason)


def resources():
    try:
        return memory_sample()
    except (OSError, KeyError, ValueError):
        return None

def memory_sample():
    if not Path('/proc/meminfo').exists():
        return None
    mem = {k: int(v) // 1024 for k, v in re.findall(r'^(\w+):\s+(\d+)', Path('/proc/meminfo').read_text(), re.M)}
    available = mem['MemAvailable']
    base = Path('/sys/fs/cgroup')
    for limit, used in [('memory.max', 'memory.current'), ('memory/memory.limit_in_bytes', 'memory/memory.usage_in_bytes')]:
        if (base / limit).exists():
            cap = (base / limit).read_text().strip()
            if cap.isdigit():
                available = min(available, (int(cap) - int((base / used).read_text())) // 1024**2)
    return available
