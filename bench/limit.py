"""Run experiments without freezing the computer.

python bench/limit.py all [check ...]     score every model of these checks (default: all), one after another
python bench/limit.py run <command ...>   run one command, e.g. run .venv/bin/python bench/pii.py score rules
python bench/limit.py cpu <command ...>   run one command that does not use the GPU, beside the job that does
python bench/limit.py side <command ...>  the same in a second lane, for short checks while a long 'cpu' job runs
python bench/limit.py load                highest and average load so far

Only one job of each kind runs at a time. The total load, other apps included, is read twice a second, and the job makes room to keep it under 90%: on the GPU
by resting after every model layer (pace.py), on the CPU by pausing the job for part of every cycle. When memory runs low,
or the GPU stays busy although the job was told to slow down, the job is stopped; finished sets are saved, so it continues later.

The battery is spared too. Unplugged and below 40%, the job waits. Plugged in, a weak charger can deliver less than the job needs: a 30 W one
let the battery fall from 80% to 7%. So below 40% the job slows down until the battery stops falling, and below 15% it waits for 25%.

GPU load is the GPU time macOS counts for every app. The system's utilization meter is logged too, but it keeps showing
the last busy moment: with steps of 285 ms and a true load of 10% it read 56%.
"""

import csv
import fcntl
import importlib
import os
import re
import signal
import subprocess
import sys
import time
from contextlib import suppress
from pathlib import Path

import psutil

from common import stale
from pace import SHARE

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / ".cache/load.csv"
LIMIT, TARGET = 90, 72  # percent; the job slows down above TARGET, which leaves room for peaks
CYCLE = 0.4  # seconds of running plus pausing
MIN_FREE = 0.15  # share of memory that must stay available
MIN_BATTERY, EMPTY, REFILLED = 40, 15, 25  # percent
THREADS = {True: "6", False: "4"}  # of 14 cores, with and without the GPU; with 8, two of 4,877 readings went above 90%
MOST_GPU = 0.85  # share of the time a job may keep the GPU busy; without this cap, models with heavy layers went above 90% for half a second at a time (30 of 12,000 readings)
STOPPED = -1000
most = 0.5  # share of full speed that the charger allows; kept from one job of a queue to the next
# short checks first, so that results come in early
CHECKS = "language codelang hascode gibberish bias urls secret_scan relevance refusal company injection pii toxicity topics factcheck".split()


def ioreg(name):
    return subprocess.run(["ioreg", "-r", "-l", "-d", "1", "-w", "0", "-c", name], capture_output=True, text=True).stdout


def gpu_meter():
    return max(map(int, re.findall(r'"Device Utilization %"=(\d+)', ioreg("IOAccelerator"))), default=0)


def gpu_seconds():
    """GPU time used so far by each program."""
    parts = re.findall(r"id (0x[0-9a-f]+)(.*?)(?=\+-o |\Z)", ioreg("AGXDeviceUserClient"), re.S)
    return {id: sum(map(int, re.findall(r'"accumulatedGPUTime"=(\d+)', part))) / 1e9 for id, part in parts}


def gpu_load(before, after, seconds):
    """Percent of the time between two readings of gpu_seconds() that the GPU was busy."""
    return min(100 * sum(max(t - before.get(id, 0), 0) for id, t in after.items()) / seconds, 100)


def battery_low(waiting=False):
    battery = psutil.sensors_battery()
    return battery is not None and battery.percent < (MIN_BATTERY if not battery.power_plugged else REFILLED if waiting else EMPTY)


def spare_power(most):
    """The share of full speed a job may use so that the battery does not fall below MIN_BATTERY. Steps of 5 to 10%, as macOS updates the current only about once a minute."""
    battery = psutil.sensors_battery()
    if battery is None or battery.percent >= MIN_BATTERY:
        return 1.0
    milliamps = int(re.search(r'"Amperage" = (\d+)', ioreg("AppleSmartBattery"))[1])
    if milliamps >= 2**63:  # a negative number: the battery is drained
        milliamps -= 2**64
    return min(max(most + (0.05 if milliamps > 300 else -0.1 if milliamps < -300 else -0.05 if milliamps < 0 else 0), 0.1), 1.0)


def nudge(value, load, low, high):
    """Less work when the load is above target, half as much at once when it is near the limit, a little more when it is below."""
    if load > LIMIT - 6:
        return max(value / 2, low)
    return min(max(value + (-0.05 if load > TARGET + 6 else -0.01 if load > TARGET else 0.01), low), high)


def limited(command, lane="run"):
    """Run a command under the limits. Returns its exit code, or STOPPED."""
    global most
    on_gpu = lane == "run"
    env = os.environ | {"LIMITED": "1", "PYTORCH_MPS_HIGH_WATERMARK_RATIO": "0.4"}
    env |= {"HF_HOME": str(ROOT / ".cache/hf"), "TLDEXTRACT_CACHE": str(ROOT / ".cache/tldextract")}  # downloads stay in this folder, whatever the job imports first
    env |= dict.fromkeys(["OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "RAYON_NUM_THREADS", "GOMAXPROCS", "LOKY_MAX_CPU_COUNT"], THREADS[on_gpu])
    with open(ROOT / f".cache/limit.{lane}.lock", "w") as lock, open(LOG, "a", newline="") as log:
        fcntl.flock(lock, fcntl.LOCK_EX)
        share, running, gpu_average, logged = 0.5, 0.5, 0.0, time.time()  # share: GPU busy time; running: CPU time between pauses
        checked = 0.0  # when the battery was last looked at
        if on_gpu:
            SHARE.write_text(str(share))
        used, read_at = gpu_seconds(), time.time()
        job = subprocess.Popen(["nice", "-n", "10", *command], env=env, cwd=ROOT, start_new_session=True)

        def send(sig):
            with suppress(ProcessLookupError, PermissionError):  # it may have just ended
                os.killpg(job.pid, sig)

        try:
            while job.poll() is None:
                if battery_low():
                    send(signal.SIGSTOP)
                    print("battery low, waiting", flush=True)
                    while battery_low(waiting=True):
                        time.sleep(30)
                    send(signal.SIGCONT)
                if time.time() - checked > 60:
                    most, checked = spare_power(most), time.time()
                if running < 1:
                    send(signal.SIGSTOP)
                    time.sleep((1 - running) * CYCLE)
                    send(signal.SIGCONT)
                time.sleep(running * CYCLE)
                before, last, used, read_at = used, read_at, gpu_seconds(), time.time()
                gpu, cpu, free = gpu_load(before, used, read_at - last), psutil.cpu_percent(), psutil.virtual_memory().available / psutil.virtual_memory().total
                gpu_average = 0.7 * gpu_average + 0.3 * gpu
                running = nudge(running, cpu, 0.1, most)
                if on_gpu:
                    share = nudge(share, gpu_average, 0.1, MOST_GPU * most)
                    fresh = SHARE.with_suffix(".new")
                    fresh.write_text(f"{share:.2f}")
                    fresh.replace(SHARE)  # swapped in whole, so the job never reads half a number
                csv.writer(log).writerow([round(time.time(), 1), round(gpu), cpu, round(100 * free), round(share, 2), round(running, 2), " ".join(command)[:120], gpu_meter()])
                if free < MIN_FREE or (gpu_average > LIMIT - 2 and share <= 0.1):
                    print(f"STOPPED: {100 * free:.0f}% memory free, GPU at {gpu_average:.0f}%: {' '.join(command)}", flush=True)
                    return STOPPED
                if time.time() - logged > 10:
                    log.flush()
                    logged = time.time()
            return job.returncode
        finally:
            send(signal.SIGTERM)
            send(signal.SIGCONT)
            job.wait()


def everything(checks):
    checks = checks or CHECKS
    modules = [importlib.import_module(c) for c in checks]  # all at once, so that a later edit cannot break a running queue
    for check, module in zip(checks, modules):
        if check == "pii":
            yield [".venv-llmguard/bin/python", "bench/pii_llmguard.py"]
        for model in module.MODELS:
            if stale(module.CHECK, ROOT / "results" / module.CHECK / ("spans" if check in ("pii", "company") else "scores") / model):
                yield [".venv/bin/python", f"bench/{check}.py", "score", model]


def load_report():
    rows = [(float(r[1]), float(r[2]), float(r[7]), float(r[3])) for r in csv.reader(open(LOG)) if len(r) == 8]
    for name, values in zip(("GPU", "CPU", "GPU meter"), zip(*rows)):
        over = sum(v >= LIMIT for v in values)
        print(f"{name}: average {sum(values) / len(values):.0f}%, highest {max(values):.0f}%, at or above {LIMIT}%: {over} of {len(values)} readings")
    print(f"free memory: lowest {min(r[3] for r in rows):.0f}%")


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))  # so that the job is ended too
    action, *args = sys.argv[1:]
    if action == "load":
        load_report()
    elif action in ("run", "cpu", "side"):
        sys.exit(limited(args, action) % 256)
    elif action == "all":
        failed = []
        for command in everything(args):
            for wait in (0, 60, 300):
                time.sleep(wait)
                code = limited(command)
                if code != STOPPED:
                    break
            if code:
                failed.append(f"{' '.join(command)} (exit {code})")
                print("FAILED", failed[-1], flush=True)
        print("all done,", len(failed), "failed", *failed, sep="\n")
