// Additional settled-event state for the I schematic. The guard sees the
// exported supervisor gates, not synthetic copies of the primary inputs.
#[derive(Default, Clone, Copy, Debug)]
struct Extra {
    down: u8, // Watchdog outputs and J4_OK. U58 can remain falsely high.
    enabled: [bool; 2],
    samples: [u8; 2],
    status: bool,
}

impl Trial {
    fn tick(&mut self) -> Seen {
        for (count, enable) in self.extra.samples.iter_mut().zip(self.extra.enabled) {
            *count = if enable { (*count + 1).min(4) } else { 0 };
        }
        self.settle()
    }

    fn settle_i(&mut self, w: &mut [Option<bool>; NETS], i: Input) -> bool {
        let b = board();
        for u in [167, 168, 172] {
            self.mem.evaluate(w, u, self.forced);
        }
        // No primary guard-internal faults in this history exploration.
        // Separate exhaustive checks include the intermediate buffer faults.
        let first = i.ok_a && i.ok_b && i.por && i.clean && i.clear_n;
        w[b.ids["g_clear_a"]] = Some(first);
        w[b.ids["i_first_b"]] = Some(first);
        for u in [173, 185, 186] {
            self.mem.evaluate(w, u, self.forced);
        }
        self.extra.enabled = ["i_reset_a", "i_reset_b"].map(|n| w[b.ids[n]].unwrap());
        self.drive = self.extra.enabled == [true, true];
        for (k, n) in ["i_stable_a", "i_stable_b"].into_iter().enumerate() {
            if !self.extra.enabled[k] {
                self.extra.samples[k] = 0;
            }
            w[b.ids[n]] = Some(self.extra.samples[k] == 4);
        }
        self.mem.evaluate(w, 108, self.forced);
        let observations = [
            "i_ok_a",
            "i_ok_b",
            "h_target",
            "h_aggregate_ok",
            "i_clock_ok",
            "i_health",
            "i_second_b",
            "g_clear_b",
        ];
        let faults: [Fault; 8] =
            std::array::from_fn(|k| (Witness(k), w[b.ids[observations[k]]].unwrap()));
        self.last = b.guard.simulate(self.last.s, i, &faults);
        w[b.ids["i_dis_released"]] = Some(self.last.s.a);
        w[b.ids["h_mask_ready"]] = Some(self.last.s.b);
        self.mem.evaluate(w, 184, self.forced);
        self.extra.status = w[b.ids["i_armed"]].unwrap();
        let old = self.arm;
        self.arm = w[b.ids["h_clock_src"]].unwrap();
        old != self.arm
    }
}

#[test]
fn expire_one_channel_with_one_stuck_approval() {
    for (site, timer) in [(133, 128), (163, 158), (167, 128), (168, 158)] {
        let mut s = Trial::armed();
        assert!(s.extra.status);
        s.forced = Some((site, true));
        blocked(s.expire(timer));
        assert!(!s.extra.status && !s.last.s.b);
        blocked(s.command(LIVE));
        s.replay();
    }
}
#[test]
fn failed_u58_cannot_hide_heartbeat_or_ok_loss() {
    for down in [1, 2, 4, 5, 7] {
        for mut s in [Trial::armed(), Trial::run()] {
            assert!(s.extra.status && s.input.clear_n);
            s.extra.down = down;
            blocked(s.settle());
            assert!(!s.extra.status);
            s.extra.down = 0;
            s.cross();
            blocked(s.command(LIVE));
            s.replay();
        }
    }
}
#[test]
fn status_only_after_four_edges_and_through_grant() {
    let mut s = Trial::idle();
    s.keys(3);
    for n in 1..=4 {
        blocked(s.tick());
        assert_eq!(s.extra.status, n == 4);
    }
    assert!(s.extra.status && !s.last.report);
    blocked(s.command(Input {
        permit: true,
        ..IDLE
    }));
    assert!(s.extra.status);
    assert!(s.command(LIVE).report && s.extra.status);
    blocked(s.command(IDLE));
    assert!(!s.extra.status);
}
#[test]
fn extra_output_withdrawal() {
    for site in [167, 168, 170, 171, 172, 173, 174, 184, 185, 186] {
        for level in [false, true] {
            for mut s in [Trial::armed(), Trial::run()] {
                if !s.input.permit {
                    blocked(s.command(Input {
                        permit: true,
                        ..IDLE
                    }));
                }
                s.forced = Some((site, level));
                s.settle();
                blocked(s.command(IDLE));
                s.replay();
            }
        }
    }
}
