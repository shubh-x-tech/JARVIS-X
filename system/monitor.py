import platform
import time
import psutil

_START_TIME = time.time()

def get_system_stats():
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage("C:\\")
    boot_time = psutil.boot_time()
    uptime_seconds = int(time.time() - boot_time)

    return {
        "cpu": psutil.cpu_percent(interval=None),
        "ram": memory.percent,
        "ram_used": memory.used / (1024 ** 3),
        "ram_total": memory.total / (1024 ** 3),
        "disk": disk.percent,
        "disk_used": disk.used / (1024 ** 3),
        "disk_total": disk.total / (1024 ** 3),
        "os": platform.system(),
        "os_version": platform.version(),
        "processor": platform.processor(),
        "uptime": uptime_seconds
    }
