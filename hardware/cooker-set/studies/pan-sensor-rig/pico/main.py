# Pico: reads three MAX31856 boards, holds the heater block at a set temperature, prints CSV over USB.
# NOT the safety device: the separate limit controller with its own thermocouple is. Never run on real hardware yet.
# Wiring: SCK GP18, SDI(MOSI) GP19, SDO(MISO) GP16; CS cap GP17, CS ref GP20, CS block GP21; heater switch ON pin GP15; buzzer GP14.
import sys, time, select
from machine import Pin, SPI

HEAT_PERIOD = 2.0      # s, slow on/off
MAX_SET = 310.0        # C, no set point above this is taken
SILENCE = 30.0         # s without a word from the computer: heater off
KP, KI = 0.02, 0.00004  # share of full power per K, and per K s
NAMES = ("cap", "ref", "block")


class TC:
    """MAX31856, type K, 60 Hz filter, always converting, open-circuit test on"""
    def __init__(self, spi, cs):
        self.spi, self.cs = spi, Pin(cs, Pin.OUT, value=1)
        self.write(0x01, 0x03); self.write(0x00, 0x90)
    def write(self, reg, v):
        self.cs(0); self.spi.write(bytes([reg | 0x80, v])); self.cs(1)
    def read(self):
        """degrees C, or None on any fault"""
        self.cs(0); self.spi.write(b"\x00"); b = self.spi.read(16); self.cs(1)     # all registers in one go: our own two settings prove that the board answers, so 0 C may be 0 C
        if b[0] != 0x90 or b[1] != 0x03: return None                               # a board that is not there, or has lost its settings
        b = b[12:]
        if b[3]: return None                                                       # fault bits
        v = (b[0] << 16 | b[1] << 8 | b[2]) >> 5
        if v & 0x40000: v -= 0x80000
        return v / 128


class Heater:
    """PI on the block. Any doubt: off, and stays off until a new set point is given"""
    def __init__(self):
        self.set, self.i, self.stop, self.heard = 0.0, 0.0, "", 0.0; self.t0 = self.T0 = None; self.last = None; self.low = False
    def word(self, line, now):
        self.heard = now; w = line.strip().split()
        if len(w) == 2 and w[0] == "S":
            try: v = float(w[1])
            except ValueError: return
            if 0 <= v <= MAX_SET: self.set, self.i, self.stop, self.t0, self.low = v, 0.0, "", None, False
    def trip(self, why): self.set, self.stop = 0.0, why; return 0.0
    def power(self, T, now):
        """share 0 to 1"""
        dt = 0 if self.last is None else now - self.last; self.last = now
        if not self.set: return 0.0
        if T is None: return self.trip("BLOCK SENSOR")
        if now - self.heard > SILENCE: return self.trip("COMPUTER SILENT")
        if T < self.set + 2: self.low = True                      # it has been down to the set point once
        if self.low and T > self.set + 15: return self.trip("TOO HOT")
        e = self.set - T; p = KP * e + self.i
        if 0 < p < 1: self.i = min(1, max(0, self.i + KI * e * dt))
        p = min(1, max(0, p))
        # full power for 5 minutes must warm the block by 1 K, or its thermocouple has fallen out
        if self.t0 is None or p < .95 or T > self.T0 + 1: self.t0, self.T0 = now, T
        elif now - self.t0 > 300: return self.trip("NOT WARMING")
        return p


def main():
    spi = SPI(0, baudrate=1000000, polarity=0, phase=1, sck=Pin(18), mosi=Pin(19), miso=Pin(16))
    tc = [TC(spi, n) for n in (17, 20, 21)]; out = Pin(15, Pin.OUT, value=0); bell = Pin(14, Pin.OUT, value=0)
    h = Heater(); poll = select.poll(); poll.register(sys.stdin, select.POLLIN); t0 = time.ticks_ms(); now = 0.0; prev = t0; buf = ""
    print("t_s,T_cap,T_ref,T_block,set,power,stop")
    try:
        while True:
            t = time.ticks_ms(); now += time.ticks_diff(t, prev) / 1000; prev = t
            while poll.poll(0):
                c = sys.stdin.read(1)
                if c in "\r\n": h.word(buf, now); buf = ""
                else: buf = (buf + c)[-20:]
            T = [x.read() for x in tc]; p = h.power(T[2], now); out((now % HEAT_PERIOD) < p * HEAT_PERIOD); bell(1 if h.stop else 0)
            print("%.2f,%s,%.0f,%.2f,%s" % (now, ",".join("" if x is None else "%.3f" % x for x in T), h.set, p, h.stop))
            time.sleep_ms(max(0, 200 - time.ticks_diff(time.ticks_ms(), t)))
    finally:
        out(0)


if __name__ == "__main__": main()
