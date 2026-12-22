//! Bench 1 PWM source: a stock Raspberry Pi Pico. GP2 to GP5 = HA, LA, HB, LB. Commands over USB serial.
#![cfg_attr(target_arch = "arm", no_std, no_main)]

#[cfg(not(target_arch = "arm"))]
fn main() {
    eprintln!("Build this for the Pico: see README.md");
}

#[cfg(target_arch = "arm")]
mod pico {
    use core::fmt::Write;
    use core::ptr::addr_of_mut;
    use embedded_hal::digital::OutputPin;
    use rp2040_hal as hal;
    use hal::pac;
    use usb_device::{bus::UsbBusAllocator, prelude::*};
    use wave::{Action, Source, PROGRAM};

    #[link_section = ".boot2"]
    #[no_mangle]
    #[used]
    pub static BOOT2_FIRMWARE: [u8; 256] = rp2040_boot2::BOOT_LOADER_W25Q080;

    const XTAL: u32 = 12_000_000;
    const FIRST_PIN: u8 = 2;
    const PINS: u32 = 0xF << FIRST_PIN;
    const RUN_LED: u32 = 1 << 25;

    /// The DMA reads this two-word cycle round and round; its 8-byte alignment is what the ring needs.
    #[repr(C, align(8))]
    struct Ring([u32; 2]);
    static mut RING: Ring = Ring([0; 2]);

    /// Puts the four outputs low now, whatever the PIO and DMA are doing. Uses only direct register writes.
    fn outputs_low() {
        // SAFETY: single core, no interrupts; these registers are only used by this module.
        let p = unsafe { pac::Peripherals::steal() };
        // Pads leave the PIO first: SIO drives them low.
        p.SIO.gpio_out_clr().write(|w| unsafe { w.bits(PINS) });
        p.SIO.gpio_oe_set().write(|w| unsafe { w.bits(PINS) });
        for n in FIRST_PIN..FIRST_PIN + 4 {
            p.IO_BANK0.gpio(n as usize).gpio_ctrl().write(|w| w.funcsel().sio());
        }
        p.SIO.gpio_out_clr().write(|w| unsafe { w.bits(RUN_LED) });
        // The state machine stops before the abort, so it cannot ask for more data.
        p.PIO0.ctrl().write(|w| unsafe { w.bits(0) });
        p.DMA.chan_abort().write(|w| unsafe { w.bits(1) });
        while p.DMA.chan_abort().read().bits() != 0 {}
        // Erratum RP2040-E13: the abort bit can clear with a transfer still in flight.
        while p.DMA.ch(0).ch_ctrl_trig().read().busy().bit_is_set() {}
    }

    fn start(cycle: [u32; 2], count: u32) {
        outputs_low();
        // SAFETY: as above; the DMA is stopped, so nothing reads RING.
        let p = unsafe { pac::Peripherals::steal() };
        unsafe { addr_of_mut!(RING).write_volatile(Ring(cycle)) };
        let sm = p.PIO0.sm(0);
        // Program in slots 0 to 5, 4 output pins, autopull at 32 bits shifting right, full 125 MHz clock.
        for (i, op) in PROGRAM.iter().enumerate() {
            p.PIO0.instr_mem(i).write(|w| unsafe { w.bits(*op as u32) });
        }
        sm.sm_clkdiv().write(|w| unsafe { w.int().bits(1).frac().bits(0) });
        sm.sm_execctrl().write(|w| unsafe { w.wrap_bottom().bits(0).wrap_top().bits(5) });
        // Turning FIFO join on and off empties the queue; the pulls below do too, so nothing old can play again.
        sm.sm_shiftctrl().write(|w| unsafe { w.bits(1 << 31) }); // FJOIN_RX
        sm.sm_shiftctrl().write(|w| unsafe { w.bits(0) });
        for _ in 0..8 {
            sm.sm_instr().write(|w| unsafe { w.bits(0x8080) }); // pull noblock
            cortex_m::asm::delay(4);
        }
        sm.sm_shiftctrl().write(|w| unsafe { w.autopull().set_bit().out_shiftdir().set_bit().pull_thresh().bits(0) });
        sm.sm_pinctrl().write(|w| unsafe { w.out_base().bits(FIRST_PIN).out_count().bits(4).set_base().bits(FIRST_PIN).set_count().bits(4) });
        p.PIO0.ctrl().write(|w| unsafe { w.sm_restart().bits(1).clkdiv_restart().bits(1) });
        // Pins low and outputs, then jump to 0, while the machine is stopped.
        for op in [0xE000u32, 0xE08F, 0x0000] {
            sm.sm_instr().write(|w| unsafe { w.bits(op) });
        }
        for n in FIRST_PIN..FIRST_PIN + 4 {
            p.IO_BANK0.gpio(n as usize).gpio_ctrl().write(|w| w.funcsel().pio0());
        }
        let ch = p.DMA.ch(0);
        ch.ch_read_addr().write(|w| unsafe { w.bits(addr_of_mut!(RING) as u32) });
        ch.ch_write_addr().write(|w| unsafe { w.bits(p.PIO0.txf(0).as_ptr() as u32) });
        // Every cycle is two words, so an exact count always ends on the zero half of a full cycle.
        ch.ch_trans_count().write(|w| unsafe { w.bits(count.saturating_mul(2) & !1) });
        core::sync::atomic::compiler_fence(core::sync::atomic::Ordering::SeqCst);
        ch.ch_ctrl_trig().write(|w| unsafe {
            w.treq_sel().bits(0).chain_to().bits(0).ring_size().bits(3).ring_sel().clear_bit().incr_read().set_bit().incr_write().clear_bit();
            w.data_size().size_word().en().set_bit()
        });
        p.SIO.gpio_out_set().write(|w| unsafe { w.bits(RUN_LED) });
        p.PIO0.ctrl().write(|w| unsafe { w.sm_enable().bits(1) });
    }

    /// Each word is one complete half cycle, on time and dead time, so a mix of old and new words is still safe.
    fn update(cycle: [u32; 2]) {
        // SAFETY: aligned 32-bit writes are atomic; the DMA only reads.
        unsafe {
            addr_of_mut!(RING.0[0]).write_volatile(cycle[0]);
            addr_of_mut!(RING.0[1]).write_volatile(cycle[1]);
        }
    }

    fn sent() -> bool {
        // SAFETY: read only.
        let p = unsafe { pac::Peripherals::steal() };
        let dma = p.DMA.ch(0).ch_ctrl_trig().read().busy().bit_is_clear();
        let addr = || p.PIO0.sm(0).sm_addr().read().bits();
        // Address 0 twice running means it is waiting there, not passing through on the last word.
        dma && p.PIO0.fstat().read().txempty().bits() & 1 == 1 && addr() == 0 && addr() == 0
    }

    #[panic_handler]
    fn panic(_: &core::panic::PanicInfo) -> ! {
        outputs_low();
        loop {
            cortex_m::asm::nop();
        }
    }

    #[cortex_m_rt::exception]
    unsafe fn HardFault(_: &cortex_m_rt::ExceptionFrame) -> ! {
        outputs_low();
        loop {
            cortex_m::asm::nop();
        }
    }

    /// Reply text; a reply that does not fit is cut, never waited for.
    struct Text([u8; 512], usize);
    impl Write for Text {
        fn write_str(&mut self, s: &str) -> core::fmt::Result {
            for b in s.bytes() {
                if self.1 < self.0.len() {
                    self.0[self.1] = b;
                    self.1 += 1;
                }
            }
            Ok(())
        }
    }

    #[hal::entry]
    fn main() -> ! {
        let mut p = pac::Peripherals::take().unwrap();
        let mut watchdog = hal::Watchdog::new(p.WATCHDOG);
        let clocks = hal::clocks::init_clocks_and_plls(XTAL, p.XOSC, p.CLOCKS, p.PLL_SYS, p.PLL_USB, &mut p.RESETS, &mut watchdog).ok().unwrap();
        let sio = hal::Sio::new(p.SIO);
        let pins = hal::gpio::Pins::new(p.IO_BANK0, p.PADS_BANK0, sio.gpio_bank0, &mut p.RESETS);
        // Pads keep their reset pull-down; drive them low before anything else exists.
        let mut ha = pins.gpio2.into_push_pull_output_in_state(hal::gpio::PinState::Low);
        let mut la = pins.gpio3.into_push_pull_output_in_state(hal::gpio::PinState::Low);
        let mut hb = pins.gpio4.into_push_pull_output_in_state(hal::gpio::PinState::Low);
        let mut lb = pins.gpio5.into_push_pull_output_in_state(hal::gpio::PinState::Low);
        let mut led = pins.gpio25.into_push_pull_output_in_state(hal::gpio::PinState::Low);
        let _ = (ha.set_low(), la.set_low(), hb.set_low(), lb.set_low(), led.set_low());
        for bit in [2u32, 10] {
            // SAFETY: DMA (2) and PIO0 (10) come out of reset; nothing else uses them.
            let r = unsafe { &*pac::RESETS::ptr() };
            r.reset().modify(|v, w| unsafe { w.bits(v.bits() & !(1 << bit)) });
            while r.reset_done().read().bits() & (1 << bit) == 0 {}
        }
        outputs_low();

        let bus = UsbBusAllocator::new(hal::usb::UsbBus::new(p.USBCTRL_REGS, p.USBCTRL_DPRAM, clocks.usb_clock, true, &mut p.RESETS));
        let mut serial = usbd_serial::SerialPort::new(&bus);
        let mut usb = UsbDeviceBuilder::new(&bus, UsbVidPid(0x2E8A, 0x000A))
            .strings(&[StringDescriptors::default().manufacturer("Bench").product("Bench 1 PWM source")])
            .unwrap()
            .device_class(usbd_serial::USB_CLASS_CDC)
            .max_packet_size_0(64)
            .unwrap()
            .build();

        let mut src = Source::default();
        let mut line = [0u8; 40];
        let mut n = 0;
        let mut after_cr = false;
        let mut text = Text([0; 512], 0);
        // From here a hang resets the chip within 50 ms, which floats the pins; their pull-downs and the box hold them low.
        watchdog.start(hal::fugit::ExtU32::millis(50));
        loop {
            watchdog.feed();
            usb.poll(&mut [&mut serial]);
            // The host closing the port, a pulled cable or a sleeping host all stop the outputs.
            if (usb.state() != UsbDeviceState::Configured || !serial.dtr()) && src.running.is_some() {
                outputs_low();
                src.finished();
                n = 0;
            }
            if src.running.is_some() && sent() {
                outputs_low();
                src.finished();
                src.report(&mut text);
            }
            let mut buf = [0u8; 32];
            let got = serial.read(&mut buf).unwrap_or(0);
            for &b in &buf[..got] {
                match b {
                    b'\r' | b'\n' => {
                        // Too long, or not text, counts as unknown: it stops.
                        let s = if n <= line.len() { core::str::from_utf8(&line[..n]).unwrap_or("?") } else { "?" };
                        // The LF of a CR LF pair is not a second, empty line.
                        if !(b == b'\n' && after_cr) {
                            match src.command(s, &mut text) {
                                Action::None => {}
                                Action::Stop => outputs_low(),
                                // Never one pulse for a program that has not opened the port properly.
                                Action::Start(..) if !serial.dtr() => {
                                    outputs_low();
                                    src.finished();
                                    let _ = text.write_str("refused: this program did not open the port with DTR\r\n");
                                }
                                Action::Start(c, k) => start(c, k),
                                Action::Update(c) => update(c),
                            }
                        }
                        n = 0;
                    }
                    _ => {
                        if n < line.len() {
                            line[n] = b;
                        }
                        n = (n + 1).min(line.len() + 1);
                    }
                }
                after_cr = b == b'\r';
            }
            if text.1 > 0 {
                if let Ok(k) = serial.write(&text.0[..text.1]) {
                    text.0.copy_within(k..text.1, 0);
                    text.1 -= k;
                }
            }
        }
    }
}
