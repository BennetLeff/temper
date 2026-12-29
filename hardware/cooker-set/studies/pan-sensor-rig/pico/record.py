#!/usr/bin/env python3
"""Saves one run and holds the heater. Needs: pip install pyserial. Not tried on a real board.
python3 record.py --port /dev/tty.usbmodem1101 --test pan --sample iron --set 250 [--note "second time"]
Ctrl-C ends the run and turns the heater off. Closing the lid or pulling the cable does so too, after 30 s."""
import argparse, os, time
import serial
a = argparse.ArgumentParser(); a.add_argument("--port", required=True); a.add_argument("--test", required=True, choices=("match", "pan", "step", "dirt", "push", "cycle", "oven", "ring")); a.add_argument("--sample", required=True); a.add_argument("--set", type=float, default=0.); a.add_argument("--note", default=""); a.add_argument("--dir", default="data")
q = a.parse_args(); os.makedirs(q.dir, exist_ok=True); name = f"{q.dir}/{q.test}_{q.sample}_{q.set:.0f}_{time.strftime('%Y%m%d-%H%M%S')}.csv"
with serial.Serial(q.port, 115200, timeout=1) as s, open(name, "x") as f:
    f.write(f"# test={q.test}\n# sample={q.sample}\n# set={q.set:g}\n# note={q.note}\n# start={time.strftime('%Y-%m-%d %H:%M:%S')}\nt_s,T_cap,T_ref,T_block,set,power,stop\n"); s.write(f"S {q.set:g}\n".encode()); last = 0
    try:
        while True:
            l = s.readline().decode(errors="replace").strip(); now = time.time()
            if l.count(",") == 6 and l[0].isdigit():
                f.write(l + "\n"); f.flush()
                if now - last > 5: s.write(b"\n"); last = now; print("\r" + l + "      ", end="", flush=True)
                if l.split(",")[6]: print("\nHEATER STOPPED:", l.split(",")[6]); break
    except KeyboardInterrupt: pass
    finally: s.write(b"S 0\n"); print("\nsaved", name)
