"""Run one heavy job at a time, and stop it when it hangs.

    python3 guarded_run.py --lock /tmp/render.lock --stall 70 -- blender -b scene.blend -f 1

Several terminals or agents that share a computer all start their renders through this, with the same --lock. A job waits for its turn. When the job and
everything it started use no processor time for --stall seconds, it is stopped and the exit code is 124, so one jammed render cannot hold the machine.
A healthy GPU render can use very little processor time: on macOS the graphics chip is asked too, and a busy chip buys the job four times as long.
On other systems raise --stall above your longest quiet stretch. macOS and Linux only (it uses `ps`).
"""
import argparse
import fcntl
import re
import subprocess
import sys
import time


def family(pid):
    """the job and all processes below it, with their processor seconds"""
    rows = [l.split(None, 2) for l in subprocess.run(["ps", "-A", "-o", "pid=,ppid=,time="], capture_output=True, text=True).stdout.splitlines()]
    kids, cpu = {}, {}
    for p, q, t in rows:
        kids.setdefault(int(q), []).append(int(p))
        day, _, clock = t.strip().rpartition("-")
        s = 0.0
        for part in clock.split(":"):
            s = s * 60 + float(part)
        cpu[int(p)] = s + 86400 * int(day or 0)
    todo, all_ = [pid], []
    while todo:
        p = todo.pop()
        all_.append(p)
        todo += kids.get(p, [])
    return all_, sum(cpu.get(p, 0) for p in all_)


def gpu_busy():
    if sys.platform != "darwin":
        return False
    r = subprocess.run(["ioreg", "-r", "-d", "1", "-c", "IOAccelerator"], capture_output=True, text=True).stdout
    m = re.search(r'"Device Utilization %"=(\d+)', r)
    return bool(m) and int(m.group(1)) >= 25


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--lock", required=True, help="a file that everybody who shares the machine uses")
    a.add_argument("--stall", type=float, default=70)
    a.add_argument("command", nargs=argparse.REMAINDER)
    o = a.parse_args()
    cmd = o.command[1:] if o.command[:1] == ["--"] else o.command
    if not cmd:
        a.error("nothing to run")
    with open(o.lock, "a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        job = subprocess.Popen(["nice", "-n", "10"] + cmd)
        last, since = -1.0, time.time()
        try:
            while job.poll() is None:
                time.sleep(min(2.0, o.stall / 5))
                pids, used = family(job.pid)
                quiet = time.time() - since
                if used > last + 0.5 or used < last:
                    last, since = used, time.time()
                elif quiet > 4 * o.stall or (quiet > o.stall and not gpu_busy()):
                    print("STUCK: no work done for %d s, stopped" % quiet, file=sys.stderr)
                    for sig in ("-TERM", "-KILL"):
                        subprocess.run(["kill", sig] + [str(p) for p in pids[::-1]], stderr=subprocess.DEVNULL)
                        time.sleep(1)
                    job.wait()
                    return 124
        except KeyboardInterrupt:
            subprocess.run(["kill"] + [str(p) for p in family(job.pid)[0][::-1]], stderr=subprocess.DEVNULL)
            return 130
        return job.returncode


if __name__ == "__main__":
    sys.exit(main())
