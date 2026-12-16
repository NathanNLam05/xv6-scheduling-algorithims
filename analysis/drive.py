import os, pty, select, subprocess, sys, time

out_path = sys.argv[1]
cmds = sys.argv[2:]
master, slave = pty.openpty()
proc = subprocess.Popen(["make", "qemu"], stdin=slave, stdout=slave, stderr=slave, close_fds=True)
os.close(slave)
log = open(out_path, "wb")

def read_until(marker, timeout):
    buf = b""
    end = time.time() + timeout
    while time.time() < end:
        r, _, _ = select.select([master], [], [], 0.2)
        if r:
            try:
                chunk = os.read(master, 4096)
            except OSError:
                break
            buf += chunk
            log.write(chunk)
            log.flush()
            if marker in buf:
                return True
    return False

ok = read_until(b"init: starting sh", 120) and read_until(b"$ ", 30)
for c in cmds:
    if not ok:
        break
    os.write(master, c.encode() + b"\n")
    ok = read_until(b"\n$ ", 1800)
    log.write(("\n#### END %s ok=%s\n" % (c, ok)).encode())
os.write(master, b"\x01x")
time.sleep(2)
proc.kill()
print("done ok=%s" % ok)
