#ifndef TEMPER_UI_HOST_TEST
#error Negative control must stay in the host simulator
#endif
        /* Deliberately rejected early snapshot. Even with valid GPIO
         * and a fresh previous set, seat and push can change below. */
        if (controls_ok) {
            portENTER_CRITICAL(&s_mux);
            const uint8_t blocked = UI_BIT_BTN_STOP | UI_BIT_BTN_BACK;
            if ((stable & diag_raw & blocked) != blocked || s_knob.pushed)
                s_gate.armed = false;
            s_ui.inputs = stable;
            s_ui.sampling = false;
            portEXIT_CRITICAL(&s_mux);
        }
