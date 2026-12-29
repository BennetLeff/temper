#!/usr/bin/env python3
"""Fault injection for the UI board Rev 2 drivers: each mutant is a deliberate bug that the host tests
must catch (zapote/ui-board DECISIONS U20-U25; tests test_ui_qual.c, test_tmag5170.c, test_knob.c,
test_tmp122.c, test_platform_logic.c).

For each mutant the source file is copied to a temporary directory, one exact text replacement is
applied (it must match exactly once), the matching test is compiled against the mutated copy with the
system C compiler, and run. KILLED = the test failed. A mutant that survives, does not apply or does
not compile fails this script.

    python3 firmware/test/mutants_ui_rev2.py          # all mutants
    python3 firmware/test/mutants_ui_rev2.py -k tmag  # names containing "tmag"
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

FW = Path(__file__).resolve().parent.parent
CFLAGS = ["-std=c99", "-UNDEBUG", "-Wall", "-Wextra", "-Werror", "-O0"]

# test name -> (test source, other sources, include dirs, extra link flags)
SUITES = {
    "ui_qual": ("test/test_ui_qual.c", ["components/platform/ui_qual.c", "components/sensors/rtd_food_service.c",
                                        "components/sensors/rtd_food.c", "components/sensors/rtd_convert.c"],
                ["components/platform/include", "main/platform", "components/sensors/include",
                 "components/hal/include"], ["-lm"]),
    "tmag5170": ("test/test_tmag5170.c", ["components/sensors/tmag5170.c"],
                 ["components/sensors/include"], ["-lm"]),
    "knob": ("test/test_knob.c", ["components/sensors/knob.c"], ["components/sensors/include"], ["-lm"]),
    "tmp122": ("test/test_tmp122.c", ["components/sensors/tmp122.c"], ["components/sensors/include"], ["-lm"]),
    "probe_loop": ("test/test_probe_loop.c", ["components/control/probe_loop.c", "test/unity/unity.c"], ["components/control", "test"], ["-lm"]),
    "ui_panel": ("test/test_ui_panel.c",
                 ["main/platform/ui_panel.c", "components/sensors/knob.c", "components/platform/platform_logic.c",
                  "components/sensors/max31865.c", "components/sensors/rtd_convert.c",
                  "components/hal/mock/hal_init_mock.c", "components/hal/mock/mock_gpio.c", "components/hal/mock/mock_adc.c",
                  "components/hal/mock/mock_pwm.c", "components/hal/mock/mock_spi.c", "components/hal/mock/mock_timer.c"],
                 ["components/platform/include", "components/sensors/include", "components/hal/include",
                  "components/power/include", "main/platform", "main", "."], ["-lm"]),
    "platform_logic": ("test/test_platform_logic.c",
                       ["components/platform/platform_logic.c", "components/sensors/max31865.c",
                        "components/sensors/rtd_convert.c", "components/hal/mock/hal_init_mock.c",
                        "components/hal/mock/mock_gpio.c", "components/hal/mock/mock_adc.c",
                        "components/hal/mock/mock_pwm.c", "components/hal/mock/mock_spi.c",
                        "components/hal/mock/mock_timer.c"],
                       ["components/platform/include", "components/sensors/include", "components/hal/include",
                        "components/power/include", "."], ["-lm"]),
}

# (name, suite, file, old, new)
MUTANTS = [
    # --- U20/U21 transport
    ("qual_select_clears_both_gps", "ui_qual", "components/platform/ui_qual.c",
     "v = (uint8_t)(v & ~SELECT_BIT[dev]);", "v = (uint8_t)(v & ~(SELECT_BIT[dev] | UI_BIT_TMAG_CS | UI_BIT_TMP_CS));"),
    ("qual_select_wrong_gp", "ui_qual", "components/platform/ui_qual.c",
     "[UI_QUAL_TMAG5170] = (uint8_t)UI_BIT_TMAG_CS,", "[UI_QUAL_TMAG5170] = (uint8_t)UI_BIT_TMP_CS,"),
    ("qual_buzzer_bit_dropped", "ui_qual", "components/platform/ui_qual.c",
     "return (uint8_t)(UI_EXP_OLAT_IDLE | (buzzer_on ? UI_BIT_BUZZER : 0u));", "(void)buzzer_on; return (uint8_t)UI_EXP_OLAT_IDLE;"),
    ("qual_no_release_after_failure", "ui_qual", "components/platform/ui_qual.c",
     "bool released = ops->exp_write(ops->ctx, MCP23S08_OLAT, ui_qual_olat_idle(buzzer_on));",
     "bool released = ok && ops->exp_write(ops->ctx, MCP23S08_OLAT, ui_qual_olat_idle(buzzer_on));"),
    ("qual_unlock_before_release", "ui_qual", "components/platform/ui_qual.c",
     "    bool released = ops->exp_write(ops->ctx, MCP23S08_OLAT, ui_qual_olat_idle(buzzer_on));\n    ops->bus_unlock(ops->ctx);",
     "    ops->bus_unlock(ops->ctx);\n    bool released = ops->exp_write(ops->ctx, MCP23S08_OLAT, ui_qual_olat_idle(buzzer_on));"),
    ("qual_no_settle_before_frame", "ui_qual", "components/platform/ui_qual.c",
     "        ops->delay_us(ops->ctx, UI_QUAL_SETTLE_US);\n        ok = ops->xfer_nocs",
     "        ok = ops->xfer_nocs"),
    ("qual_no_settle_after_frame", "ui_qual", "components/platform/ui_qual.c",
     "        ok = ops->xfer_nocs(ops->ctx, tx, rx, bits);\n        ops->delay_us(ops->ctx, UI_QUAL_SETTLE_US);",
     "        ok = ops->xfer_nocs(ops->ctx, tx, rx, bits);"),
    ("qual_tmag_24_bits", "ui_qual", "components/platform/ui_qual.c",
     "case UI_QUAL_TMAG5170: return 32u;", "case UI_QUAL_TMAG5170: return 24u;"),
    ("qual_configure_iodir_before_olat", "ui_qual", "components/platform/ui_qual.c",
     "ops->exp_write(ops->ctx, MCP23S08_IOCON, 0x00u) &&",
     "ops->exp_write(ops->ctx, MCP23S08_IOCON, 0x00u) && ops->exp_write(ops->ctx, MCP23S08_IODIR, UI_EXP_IODIR) &&"),
    ("qual_configure_no_readback", "ui_qual", "components/platform/ui_qual.c",
     "return ok && iodir == UI_EXP_IODIR && gppu == UI_EXP_GPPU && olat == ui_qual_olat_idle(false);",
     "(void)iodir; (void)gppu; (void)olat; return ok;"),
    ("food_select_wrong_gp", "ui_qual", "components/platform/ui_qual.c",
     "[UI_QUAL_FOOD] = (uint8_t)UI_BIT_FOOD_CS,", "[UI_QUAL_FOOD] = (uint8_t)UI_BIT_TMP_CS,"),
    ("food_not_released", "ui_qual", "components/platform/ui_qual.c",
     "selected ? ui_qual_olat_select(UI_QUAL_FOOD, buzzer_on) : ui_qual_olat_idle(buzzer_on)",
     "ui_qual_olat_select(UI_QUAL_FOOD, buzzer_on)"),
    ("food_buzzer_dropped", "ui_qual", "components/platform/ui_qual.c",
     "ui_qual_olat_select(UI_QUAL_FOOD, buzzer_on)", "ui_qual_olat_select(UI_QUAL_FOOD, false)"),
    ("food_no_settle", "ui_qual", "components/platform/ui_qual.c",
     "    if (selected) ops->delay_us(ops->ctx, UI_QUAL_SETTLE_US);\n", ""),
    ("food_cable_added", "ui_qual", "components/sensors/rtd_food.c", "r_ohm - p->lead_ohm", "r_ohm + p->lead_ohm"),
    ("qual_reset_on_one_mismatch", "ui_qual", "components/platform/ui_qual.c",
     "if (++w->mismatches >= 2u) {", "if (++w->mismatches >= 1u) {"),
    ("qual_reset_never", "ui_qual", "components/platform/ui_qual.c",
     "if (++w->mismatches >= 2u) {", "if (++w->mismatches >= 200u) {"),
    ("link_reset_does_not_latch_stop", "platform_logic", "components/platform/platform_logic.c",
     "    l->ok = false;\n    l->stop_latched = true;", "    l->ok = false;"),
    # --- TMAG5170
    ("tmag_crc_init_zero", "tmag5170", "components/sensors/tmag5170.c", "uint8_t crc = 0xFu;", "uint8_t crc = 0x0u;"),
    ("tmag_crc_wrong_poly", "tmag5170", "components/sensors/tmag5170.c", "(inv ? 0x3u : 0x0u)", "(inv ? 0x5u : 0x0u)"),
    ("tmag_crc_includes_low_nibble", "tmag5170", "components/sensors/tmag5170.c",
     "uint32_t d = frame & ~0xFu;", "uint32_t d = frame;"),
    ("tmag_crc_not_checked", "tmag5170", "components/sensors/tmag5170.c",
     "if (!r->crc_ok) return TMAG5170_ERR_CRC;", ""),
    ("tmag_prev_crc_ignored", "tmag5170", "components/sensors/tmag5170.c",
     "if (r->prev_crc_err || r->alert || r->error_stat)", "if (r->alert || r->error_stat)"),
    ("tmag_cfg_reset_ignored", "tmag5170", "components/sensors/tmag5170.c",
     "if (r->cfg_reset) return TMAG5170_ERR_RESET;", ""),
    ("tmag_read_bit_missing", "tmag5170", "components/sensors/tmag5170.c",
     "uint32_t f = (read ? 0x80000000u : 0u)", "uint32_t f = (read ? 0x00000000u : 0u)"),
    ("tmag_set_count_unchecked", "tmag5170", "components/sensors/tmag5170.c",
     "        e = TMAG5170_ERR_SET_COUNT;", "        e = TMAG5170_OK;"),
    ("tmag_no_straddle_retry", "tmag5170", "components/sensors/tmag5170.c",
     "    if (e == TMAG5170_ERR_SET_COUNT) {\n        d->n_retry++;\n        e = tmag5170_read_set(d, out);\n    }",
     "    if (e == TMAG5170_ERR_SET_COUNT) {\n        d->n_retry++;\n    }"),
    ("tmag_no_window_check", "tmag5170", "components/sensors/tmag5170.c",
     "(uint32_t)(t1 - t0) > TMAG5170_SET_WINDOW_MAX_US", "(uint32_t)(t1 - t0) > 0xFFFFFFF0u"),
    ("tmag_no_stale_check", "tmag5170", "components/sensors/tmag5170.c",
     "if (stale) e = TMAG5170_ERR_STALE;", "(void)stale;"),
    ("tmag_no_rdy_check", "tmag5170", "components/sensors/tmag5170.c",
     "!(r[0].data & TMAG5170_CONV_RDY)", "false"),
    ("tmag_no_saturation_check", "tmag5170", "components/sensors/tmag5170.c",
     "e = TMAG5170_ERR_SATURATED;", "e = TMAG5170_OK;"),
    ("tmag_device_config_first", "tmag5170", "components/sensors/tmag5170.c",
     "    if (e == TMAG5170_OK) e = wr_verify(d, TMAG5170_REG_SENSOR_CONFIG, TMAG5170_SENSOR_CONFIG);",
     "    if (e == TMAG5170_OK) e = wr_verify(d, TMAG5170_REG_DEVICE_CONFIG, TMAG5170_DEVICE_CONFIG_RUN);\n"
     "    if (e == TMAG5170_OK) e = wr_verify(d, TMAG5170_REG_SENSOR_CONFIG, TMAG5170_SENSOR_CONFIG);"),
    ("tmag_no_readback_compare", "tmag5170", "components/sensors/tmag5170.c",
     "if (e == TMAG5170_OK && r.data != v) e = TMAG5170_ERR_READBACK;", ""),
    ("tmag_variant_unchecked", "tmag5170", "components/sensors/tmag5170.c",
     "e = TMAG5170_ERR_VARIANT;", "e = TMAG5170_OK;"),
    ("tmag_afe_faults_ignored", "tmag5170", "components/sensors/tmag5170.c",
     "(afe.data & TMAG5170_AFE_FAULTS) || ", ""),
    ("tmag_opstate_unchecked", "tmag5170", "components/sensors/tmag5170.c",
     "!= TMAG5170_OPSTAT_CONTINUOUS)", "== 99u)"),
    ("tmag_die_range_unchecked", "tmag5170", "components/sensors/tmag5170.c",
     "if (t < TMAG5170_DIE_MIN_C || t > TMAG5170_DIE_MAX_C) {", "if (t != t) {"),
    ("tmag_diag_never", "tmag5170", "components/sensors/tmag5170.c",
     "++d->polls_since_diag >= TMAG5170_DIAG_EVERY", "++d->polls_since_diag >= 100000u"),
    ("tmag_no_reinit_after_bad_run", "tmag5170", "components/sensors/tmag5170.c",
     "if (++d->bad_run >= TMAG5170_REINIT_AFTER_BAD) {", "if (++d->bad_run >= 100000u) {"),
    ("tmag_reinit_not_rate_limited", "tmag5170", "components/sensors/tmag5170.c",
     "if (d->init_tried && (uint32_t)(now_ms - d->last_init_ms) < TMAG5170_REINIT_MS) {", "if (0) {"),
    ("tmag_field_unsigned", "tmag5170", "components/sensors/tmag5170.c",
     "return (float)(int16_t)code * TMAG5170_RANGE_MT / 32768.0f;", "return (float)code * TMAG5170_RANGE_MT / 32768.0f;"),
    # --- knob
    ("knob_no_hysteresis", "knob", "components/sensors/knob.c",
     "while (d >= KNOB_STEP_DEG + KNOB_HYST_DEG) {", "while (d >= KNOB_STEP_DEG) {"),
    ("knob_direction_ignored", "knob", "components/sensors/knob.c", "out->steps = KNOB_CW_SIGN * raw;", "out->steps = raw;"),
    ("knob_one_step_per_sample", "knob", "components/sensors/knob.c",
     "            while (d >= KNOB_STEP_DEG + KNOB_HYST_DEG) {", "            if (d >= KNOB_STEP_DEG + KNOB_HYST_DEG) {"),
    ("knob_no_wrap", "knob", "components/sensors/knob.c", "    while (d > 180.0f) d -= 360.0f;\n", ""),
    ("knob_removal_ignored", "knob", "components/sensors/knob.c", "if (b < KNOB_REMOVAL_MT) {", "if (b < 0.0f) {"),
    ("knob_never_lost", "knob", "components/sensors/knob.c",
     "if (dt >= KNOB_LOST_MS) set_state(k, KNOB_ABSENT, out);", ""),
    ("knob_invalid_tolerated_while_present", "knob", "components/sensors/knob.c",
     "    if (!valid) { /* SPEC line 50", "    if (!valid && k->state != KNOB_PRESENT) { /* SPEC line 50"),
    ("knob_invalid_does_not_restart_acquisition", "knob", "components/sensors/knob.c",
     "    if (!valid) { /* SPEC line 50", "    if (!valid && k->state != KNOB_ACQUIRING) { /* SPEC line 50"),
    # --- a probe that fell out of the food gets no more heat (probe_loop.c)
    ("probe_fall_not_held", "probe_loop", "components/control/probe_loop.c",
     "    if (fell && isfinite(p->held_sp_c)) p->pan_sp_c = fminf(p->pan_sp_c, fmaxf(p->held_sp_c, target_c));\n    else", "   "),
    ("probe_no_limit_over_target", "probe_loop", "components/control/probe_loop.c",
     "p->pan_sp_c = fminf(p->pan_sp_c, target_c + PROBE_OVER_C);", "(void)0;"),
    ("probe_no_limit_at_the_target", "probe_loop", "components/control/probe_loop.c",
     "if (fell || p->stalled || p->was_c >= target_c - PROBE_REACHED_C)", "if (fell || p->stalled)"),
    ("probe_stall_ignored", "probe_loop", "components/control/probe_loop.c",
     "    if ((uint32_t)(now_ms - p->top_ms) > p->stall_ms) p->stalled = true;\n", ""),
    ("probe_late_degree_counts", "probe_loop", "components/control/probe_loop.c", "p->stalled = took > p->stall_ms;", "p->stalled = false;"),
    ("probe_fall_restarts_the_clock", "probe_loop", "components/control/probe_loop.c",
     "    if (fell && probe_c < p->idle_ref_c) p->idle_ref_c = probe_c;", "    if (0) p->idle_ref_c = probe_c;"),
    ("probe_cooling_down_is_a_fall", "probe_loop", "components/control/probe_loop.c",
     "fminf(fmaxf(p->was_c, probe_c), fmaxf(probe_c, target_c));", "fmaxf(p->was_c, probe_c);"),
    ("probe_new_target_forgets_the_fall", "probe_loop", "components/control/probe_loop.c",
     "p->was_c = p->fell ? fmaxf(p->was_c, probe_c) : ", "p->was_c = "),
    ("probe_doubt_never", "probe_loop", "components/control/probe_loop.c", "return p->fell && (uint32_t)", "return false && p->fell && (uint32_t)"),
    # --- what the buttons, the knob and the probe mean (ui_panel.c)
    ("panel_stop_inverted", "ui_panel", "main/platform/ui_panel.c", "case BUTTON_STOP: return down(", "case BUTTON_STOP: return !down("),
    ("panel_back_inverted", "ui_panel", "main/platform/ui_panel.c", "case BUTTON_BACK: return down(", "case BUTTON_BACK: return !down("),
    ("panel_stop_reads_back", "ui_panel", "main/platform/ui_panel.c",
     "case BUTTON_STOP: return down(p->inputs, UI_BIT_BTN_STOP);", "case BUTTON_STOP: return down(p->inputs, UI_BIT_BTN_BACK);"),
    ("panel_start_past_the_gate", "ui_panel", "main/platform/ui_panel.c",
     "return knob_gate_take_start(&p->gate, now_ms, down(p->inputs, UI_BIT_BTN_START));", "return down(p->inputs, UI_BIT_BTN_START);"),
    ("panel_lost_is_no_stop", "ui_panel", "main/platform/ui_panel.c",
     "    if (button == BUTTON_STOP && platform_ui_link_take_stop(&p->link)) return true;\n", ""),
    ("panel_no_knob_is_no_stop", "ui_panel", "main/platform/ui_panel.c",
     "    if (button == BUTTON_STOP && knob_gate_take_stop(&p->gate, now_ms)) return true;\n", ""),
    ("panel_absent_keeps_the_gate", "ui_panel", "main/platform/ui_panel.c", "if (polled || !present)", "if (polled && present)"),
    ("panel_stop_not_among_others", "ui_panel", "main/platform/ui_panel.c", "now_down[HELD_STOP] || now_down[HELD_BACK]", "now_down[HELD_BACK]"),
    ("panel_disabled_ignored", "ui_panel", "main/platform/ui_panel.c", " || !(p->enabled & 1u << (unsigned)button)", ""),
    ("panel_words_at_once", "ui_panel", "main/platform/ui_panel.c", ">= UI_HELD_MS", ">= 50u"),
    ("panel_words_never", "ui_panel", "main/platform/ui_panel.c", "return LET_GO[k];", "return LET_GO[k][0] ? NULL : \"\";"),
    ("panel_steps_kept_without_knob", "ui_panel", "main/platform/ui_panel.c", "        p->steps = 0; /* no knob", "        /* no knob"),
    ("panel_old_probe_reading_kept", "ui_panel", "main/platform/ui_panel.c",
     " && (int32_t)(now_ms - at_ms) < (int32_t)UI_FOOD_FRESH_MS;", ";\n    (void)at_ms;\n    (void)now_ms;"),
    ("panel_bad_probe_state_used", "ui_panel", "main/platform/ui_panel.c", "state == RTD_FOOD_OK && isfinite(t_c)", "(int)state >= 0 && isfinite(t_c)"),
    # --- knob heating interlock (knob_gate)
    ("gate_no_latch", "knob", "components/sensors/knob.c",
     "    if (g->seated) g->stop_pending = true;\n", ""),
    ("gate_latch_never_taken", "knob", "components/sensors/knob.c",
     "    bool stop = !g->seated || g->stop_pending;\n    g->stop_pending = false;",
     "    bool stop = !g->seated || g->stop_pending;"),
    ("gate_stop_only_latched", "knob", "components/sensors/knob.c",
     "bool stop = !g->seated || g->stop_pending;", "bool stop = g->stop_pending;"),
    ("gate_keeps_armed", "knob", "components/sensors/knob.c",
     "    g->seated = g->armed = g->released = g->press = false;", "    g->seated = false;"),
    ("gate_arms_without_release", "knob", "components/sensors/knob.c",
     "went_down && g->armed && g->first && !g->unused;", "went_down && g->first && !g->unused;"),
    ("gate_arms_at_once", "knob", "components/sensors/knob.c",
     "if ((uint32_t)(now_ms - g->released_ms) >= KNOB_RELEASE_MS) g->armed = true;", "g->armed = true;"),
    ("gate_start_ignores_press", "knob", "components/sensors/knob.c",
     "return g->seated && g->press && (uint32_t)(now_ms - g->press_ms) <= KNOB_PRESS_MS;", "return g->seated;"),
    ("gate_old_press_counts", "knob", "components/sensors/knob.c",
     "g->press && (uint32_t)(now_ms - g->press_ms) <= KNOB_PRESS_MS;", "g->press;"),
    ("gate_press_counts_twice", "knob", "components/sensors/knob.c",
     "    g->press = false;\n    g->unused = false;", "    g->unused = false;"),
    ("gate_stays_armed_after_press", "knob", "components/sensors/knob.c",
     "    g->armed = g->released = false; /* one press", "    g->released = false; /* one press"),
    ("gate_release_not_restarted", "knob", "components/sensors/knob.c",
     "    g->armed = g->released = false; /* one press", "    g->armed = false; /* one press"),
    ("gate_stop_after_start_ignored", "knob", "components/sensors/knob.c",
     "    if (others_down) g->press = false;\n", ""),
    ("gate_no_stale_check", "knob", "components/sensors/knob.c",
     "(uint32_t)(now_ms - g->last_sample_ms) < KNOB_LOST_MS) return false;",
     "(uint32_t)(now_ms - g->last_sample_ms) < 0xFFFFFFFFu) return false;"),
    ("gate_stall_sample_reseats", "knob", "components/sensors/knob.c",
     "    if (!seated || stalled) {", "    if (!seated) {\n        (void)stalled;"),
    ("gate_start_keeps_old_latch", "knob", "components/sensors/knob.c",
     "    g->stop_pending = false;\n    g->press = false;", "    g->press = false;"),
    ("gate_refused_start_clears_latch", "knob", "components/sensors/knob.c",
     "    if (!pressed || !knob_gate_start_permitted(g, now_ms)) return false;",
     "    if (!pressed || !knob_gate_start_permitted(g, now_ms)) { g->stop_pending = false; return false; }"),
    ("gate_boot_armed", "knob", "components/sensors/knob.c",
     "    g->last_sample_ms = g->begin_ms = g->down_ms = now_ms;\n}", "    g->last_sample_ms = g->begin_ms = g->down_ms = now_ms;\n    g->seated = g->armed = true;\n}"),
    ("knob_acquires_at_once", "knob", "components/sensors/knob.c",
     ">= KNOB_ACQUIRE_MS) {", ">= 0u) {"),
    ("knob_acquire_ignores_stability", "knob", "components/sensors/knob.c",
     "if (fabsf(b - k->run_b0) > KNOB_ACQ_STABLE_FRAC * k->run_b0) {", "if (0) {"),
    ("knob_stale_reference_on_acquire", "knob", "components/sensors/knob.c",
     "            k->ref_deg = a; /* fresh reference", "            /* k->ref_deg = a; */ /* fresh reference"),
    ("knob_no_jump_guard", "knob", "components/sensors/knob.c", "if (fabsf(jump) > KNOB_MAX_JUMP_DEG) {", "if (fabsf(jump) > 1000.0f) {"),
    ("knob_baseline_tracks_push", "knob", "components/sensors/knob.c", "        if (!k->pushed) {\n            float alpha",
     "        if (1) {\n            float alpha"),
    ("knob_push_absolute", "knob", "components/sensors/knob.c",
     "b > k->baseline_mt * (1.0f + KNOB_PUSH_RISE)", "b > 60.0f"),
    ("knob_no_push_release_hysteresis", "knob", "components/sensors/knob.c",
     "b < k->baseline_mt * (1.0f + KNOB_PUSH_RELEASE)", "b < k->baseline_mt * (1.0f + KNOB_PUSH_RISE)"),
    # --- TMP122
    ("tmp_unsigned_decode", "tmp122", "components/sensors/tmp122.c",
     "int16_t code = (int16_t)(word & TMP122_TEMP_MASK);", "int32_t code = (int32_t)(word & TMP122_TEMP_MASK);"),
    ("tmp_marker_ignored", "tmp122", "components/sensors/tmp122.c",
     "if ((word & TMP122_MARKER_BIT) == 0u) return TMP122_ERR_MARKER;", ""),
    ("tmp_stuck_high_accepted", "tmp122", "components/sensors/tmp122.c",
     "        return TMP122_ERR_STUCK_HIGH;", "        (void)0;"),
    ("tmp_stuck_low_accepted", "tmp122", "components/sensors/tmp122.c",
     "if (word == 0x0000u) return TMP122_ERR_STUCK_LOW;", ""),
    ("tmp_range_unchecked", "tmp122", "components/sensors/tmp122.c",
     "if (t < TMP122_MIN_VALID_C || t > TMP122_MAX_VALID_C) return TMP122_ERR_RANGE;", ""),
    ("tmp_wrong_lsb", "tmp122", "components/sensors/tmp122.c", "float t = (float)(code / 8) * TMP122_LSB_C;",
     "float t = (float)(code / 16) * TMP122_LSB_C;"),
    ("tmp_no_first_conversion_wait", "tmp122", "components/sensors/tmp122.c",
     "if ((uint32_t)(now_ms - s->since_ms) < TMP122_CONV_MAX_MS) return;", ""),
    ("tmp_never_stale", "tmp122", "components/sensors/tmp122.c",
     "(uint32_t)(now_ms - s->last_good_ms) >= TMP122_STALE_MS", "(uint32_t)(now_ms - s->last_good_ms) >= 0xFFFFFFF0u"),
    ("tmp_derate_fails_open", "tmp122", "components/sensors/tmp122.c",
     "return tmp122_svc_get(s, now_ms, &t) ? t : TMP122_FAILSAFE_HOT_C;", "(void)tmp122_svc_get(s, now_ms, &t); return 0.0f;"),
    ("tmp_bad_word_replaces_reading", "tmp122", "components/sensors/tmp122.c",
     "        s->n_fail++;\n        return;", "        s->n_fail++;"),
    ("tmp_reinit_keeps_reading", "tmp122", "components/sensors/tmp122.c",
     "    s->have = false;\n    s->temp_c = NAN;", "    s->temp_c = NAN;"),
]


def build_and_run(suite: str, mutated: dict[str, Path], work: Path) -> tuple[str, str]:
    test, others, incs, link = SUITES[suite]
    srcs = [str(mutated.get(f, FW / f)) for f in [test] + others]
    exe = work / f"m_{suite}"
    cmd = ["cc", *CFLAGS, *[f"-I{FW / i}" for i in incs], "-o", str(exe), *srcs, *link]
    cp = subprocess.run(cmd, capture_output=True, text=True, cwd=FW / "test")
    if cp.returncode != 0:
        return "COMPILE", cp.stderr.strip().splitlines()[0] if cp.stderr else ""
    try:
        rp = subprocess.run([str(exe)], capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        return "KILLED", "timeout"
    if rp.returncode != 0:
        last = (rp.stderr.strip().splitlines() or rp.stdout.strip().splitlines() or [""])[-1]
        return "KILLED", last
    return "SURVIVED", ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="", help="only mutants whose name contains this")
    args = ap.parse_args()
    bad = 0
    n = 0
    with tempfile.TemporaryDirectory() as td:
        work = Path(td)
        # the unmutated suites must pass first
        for suite in SUITES:
            status, why = build_and_run(suite, {}, work)
            if status != "SURVIVED":
                print(f"BASELINE {suite}: {status} {why}")
                return 1
        for name, suite, f, old, new in MUTANTS:
            if args.k and args.k not in name:
                continue
            n += 1
            text = (FW / f).read_text()
            if text.count(old) != 1:
                print(f"NOT-APPLIED {name}: pattern found {text.count(old)} times")
                bad += 1
                continue
            mdir = work / name
            mdir.mkdir()
            shutil.copytree(FW / Path(f).parent, mdir / "src", dirs_exist_ok=True)
            mfile = mdir / "src" / Path(f).name
            mfile.write_text(text.replace(old, new))
            status, why = build_and_run(suite, {f: mfile}, work)
            print(f"{status:9s} {name:45s} {why[:90]}")
            if status != "KILLED":
                bad += 1
    print(f"{n - bad}/{n} mutants killed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
