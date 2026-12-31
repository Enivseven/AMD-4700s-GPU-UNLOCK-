"""Bounded userspace heartbeat over an existing SSH connection. No GPU access."""
import argparse
import os
import select
import sys
import time

def send(seconds):
    start = time.monotonic()
    for i in range(4 * seconds):
        time.sleep(max(0, start + i / 4 - time.monotonic()))
        print(i, round((time.monotonic() - start) * 1000), flush=True)
    print("END", flush=True)

def receive(seconds, path):
    start = time.monotonic()
    count = 0
    data = b""
    with open(path, "x", opener=lambda name, flags: os.open(name, flags, 0o600)) as f:
        def save(row):
            print(round((time.monotonic()-start)*1000), row, file=f, flush=True)
            os.fsync(f.fileno())
        save("START")
        while time.monotonic() - start < seconds + 10:
            if not select.select([0], [], [], 3)[0]:
                save("TIMEOUT")
                return 1
            chunk = os.read(0, 4096)
            if not chunk:
                save("EOF_BEFORE_END")
                return 1
            data += chunk
            while b"\n" in data:
                row, data = data.split(b"\n", 1)
                if row == b"END" and count == seconds * 4:
                    save("COMPLETE")
                    return 0
                fields = row.split()
                if len(fields)!=2 or not all(v.isdigit() and len(v)<=10 for v in fields) or int(fields[0])!=count:
                    save("BAD_SEQUENCE")
                    return 1
                save(f"{count} {int(fields[1])}")
                count += 1
            if len(data)>64:
                save("BAD_ROW")
                return 1
        save("DEADLINE")
        return 1

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("send","receive"))
    parser.add_argument("seconds", type=int)
    parser.add_argument("path", nargs="?")
    args=parser.parse_args()
    if not 1<=args.seconds<=300 or (args.mode=="receive")!=bool(args.path):
        parser.error("Use send SECONDS or receive SECONDS NEW_FILE for 1 to 300 seconds")
    if args.mode=="send":
        send(args.seconds)
    else:
        sys.exit(receive(args.seconds,args.path))
