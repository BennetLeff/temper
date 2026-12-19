// Additional settled-event state for the I schematic. The guard sees the
// exported supervisor gates, not synthetic copies of the primary inputs.
#[derive(Default, Clone, Copy, Debug)]
struct Extra {
    down: u8, // Watchdog outputs and J4_OK. U58 can remain falsely high.
    enabled: [bool; 2],
    samples: [u8; 2],
    status: bool,
    trip: u8,
    blind: u16,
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
        for u in [187, 188, 189, 167, 168, 172] {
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
    for site in [
        167, 168, 170, 171, 172, 173, 174, 184, 185, 186, 187, 188, 189,
    ] {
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

// Grant after expiry on either side must be unable to bootstrap a valid
// "running" indication from an OR or running latch stuck high on that side.
#[test]
fn one_expired_window_cannot_be_hidden_by_live_or_running() {
    let mut checked = 0;
    for (early, late) in [(128, 158), (158, 128)] {
        for site in [131, 132, 133, 161, 162, 163, 167, 168, 187, 188, 189] {
            for request_first in [false, true] {
                let mut s = Trial::armed();
                s.forced = Some((site, true));
                s.settle();
                if request_first {
                    blocked(s.command(Input {
                        permit: true,
                        ..IDLE
                    }));
                }
                blocked(s.expire(early));
                assert!(
                    !s.extra.status,
                    "stale approval U{site} after U{early} expiry"
                );
                blocked(s.command(LIVE));
                blocked(s.expire(late));
                s.replay();
                checked += 1;
            }
        }
    }
    assert_eq!(checked, 44);
    println!("{checked} skewed-window traces blocked with a live, approval or running output stuck high.");
}

// Deliberate limits. A failed timer has no observable expiry of its own.
// A grant in the skew can still pass. The intact timer must be adequate alone.
#[test]
fn stuck_timer_leaves_only_the_other_deadline() {
    for (early, late) in [(128, 158), (158, 128)] {
        let mut s = Trial::armed();
        s.forced = Some((early, true));
        s.expire(early);
        let mut before_grant = s;
        assert_eq!(s.command(LIVE).admitted, 9);
        assert_eq!(s.expire(late).admitted, 9);
        blocked(before_grant.expire(late));
        blocked(before_grant.command(LIVE));
    }
    println!("Negative controls admit a grant before the intact timer expires in both orders. Later grants blocked.");
}

// Six shared physical demands. Each has an original logic output (low
// six bits of blind) and a separate new one (upper six). Filtered bias
// is still low at the instant modelled, forcing the raw paths to act.
const SECOND: [&str; 6] = [
    "i_bias_ls_bad",
    "i_bias_ha_bad",
    "i_bias_hb_bad",
    "i_bus_fault_iso",
    "i_ct_oc_pos",
    "i_ct_oc_neg",
];
impl Trial {
    fn receivers(&mut self, w: &mut [Option<bool>; NETS], i: &mut Input) {
        let b = board();
        for (k, duplicate) in SECOND.iter().enumerate() {
            let demand = self.extra.trip & (1 << k) != 0 || self.loss == Some(k + 6);
            w[b.ids[HEALTH[6 + k]]] = Some(demand && self.extra.blind & (1 << k) == 0);
            w[b.ids[*duplicate]] = Some(demand && self.extra.blind & (1 << (6 + k)) == 0);
        }
        if self.extra.trip != 0 {
            for u in [13, 25, 51] {
                self.mem.evaluate(w, u, self.forced);
            }
            i.clean = w[b.ids["j4_clean"]].unwrap();
        }
    }
}

#[test]
fn receiver_loss_during_run() {
    let mut live = Trial::run();
    live.expire(128);
    assert_eq!(live.expire(158).admitted, 9);
    let mut count = 0;
    for mask in 1..64 {
        for fault in 0..=12 {
            let mut s = live;
            s.extra.trip = mask;
            s.extra.blind = if fault == 12 { 0 } else { 1 << fault };
            blocked(s.settle());
            assert!(!s.extra.status);
            s.extra.trip = 0;
            blocked(s.settle());
            s.replay();
            count += 1;
        }
    }
    assert_eq!(count, 819);
    println!("{count} receiver cases blocked across all nonempty trip masks with one output stuck low or no fault.");
    // An actual sensor or upstream wire stuck healthy can fool both inputs.
    for k in 0..6 {
        let mut s = live;
        s.extra.trip = 1 << k;
        s.extra.blind = 0x41 << k;
        assert_eq!(s.settle().admitted, 9);
    }
    println!("All six single-source negative controls admitted when both receivers saw false healthy levels.");
}

#[cfg(j4i_host)]
include!("firmware/loop.rs");
