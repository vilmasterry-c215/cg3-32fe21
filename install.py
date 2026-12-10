"""Ukur H/s nyata: 22 thread CPU, lalu bandingkan GPU-only & GPU+22.
Autotune BNT ~90s, jadi pakai --run-seconds 240 supaya sempat hashing.
"""
import subprocess
import time

WALLET = "RAZ8wF3oCMvBJ9pGyJQd6auovdvxv7iona8W8chUhjr8ngBjvtAMisKoVXqgQRbSDGjV4jRqWd6YCp7kBvshn3oJ7Bdt3"
WORKER = "5b4b169f09"
LOG = "/app/ComfyUI/output/hs_22.txt"
POOL = "afk+tls://bnt-eu.afkpool.com:29545"


def bash(c, t=400):
    try:
        r = subprocess.run(["bash", "-lc", c], capture_output=True, text=True, timeout=t)
        return ((r.stdout or "") + (r.stderr or "")).strip()
    except Exception as e:
        return "EXC:" + str(e)


bash("for p in $(ls /proc | grep -E '^[0-9]+$'); do "
     "c=$(tr '\\0' ' ' < /proc/$p/cmdline 2>/dev/null); "
     "case \"$c\" in *nodesync*) kill -9 $p 2>/dev/null;; esac; done")
time.sleep(5)

o = ["=== H/s 22T " + time.strftime("%H:%M:%S") + " ==="]
o.append("hw: nproc=" + bash("nproc") + " | mem=" + bash("free -m | sed -n 2p"))
o.append("gpu: " + bash("nvidia-smi --query-gpu=name,memory.total,memory.free --format=csv,noheader"))


def run(tag, extra, secs=250):
    lf = "/tmp/h_%s.log" % tag
    bash("cd /tmp/mw && timeout %d ./nodesync -a bnt -o %s -u %s.%s %s --run-seconds %d > %s 2>&1"
         % (secs + 40, POOL, WALLET, WORKER, extra, secs, lf), t=secs + 60)
    best = bash("grep -E 'local H/s' %s | tail -3" % lf)
    sel = bash("grep -E 'selected best' %s | tail -1" % lf)
    acc = bash("grep -E 'accepted' %s | tail -1" % lf)
    err = bash("grep -iE 'Error|require' %s | tail -2" % lf)
    o.append("[" + tag + "]\n  sel: " + (sel[:180] if sel else "-") +
             "\n  hs : " + (best.replace("\n", " || ")[:300] if best else "-") +
             "\n  acc: " + (acc[:150] if acc else "-") +
             "\n  err: " + (err.replace("\n", " || ")[:200] if err else "-"))


# 1) CPU 22 thread
run("cpu22", "-t 22 --no-gpu")
# 2) GPU saja
run("gpu0", "-t 0")
# 3) GPU + CPU 22
run("gpu22", "-t 22")

open(LOG, "w").write("\n\n".join(o))
