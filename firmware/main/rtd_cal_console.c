/**
 * @file rtd_cal_console.c
 * @brief Bench console hook for the CR-2 pan-RTD gain calibration (rtd_cal.h, rtd_service.h).
 *
 * The firmware had no console command mechanism, so this is the smallest one: the monitor task polls the
 * USB-Serial-JTAG console (stdin; without the driver installed its VFS reads never block) for one line,
 * rtd_cal_parse() decodes it (host-tested), and the command is queued for the control task, which owns
 * rtd_service and runs it there. Commands (one per line):
 *     rtdcal pan <r_cal_ohm> [n]   e.g. "rtdcal pan 175.856" with the known resistor on J3, 4-wire
 *     rtdcal pan clear
 *     rtdcal pan show
 * The gate (power stage provably off) is rtd_service's, not this file's.
 *
 * The same reader serves the bench bring-up console (diag_console.c): each line goes to it first and only a
 * line it does not claim (first token not "diag") reaches rtd_cal_parse(), so "rtdcal ..." is unchanged.
 * This is the only STDIN_FILENO reader in the firmware.
 */
#include "rtd_cal_console.h"

#include <math.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#include "diag_console.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "rtd_cal.h"
#include "rtd_service.h"

extern bool read_bay_temperature(float *temp_c); /* thermal_io.c, monitor task */

static const char *TAG = "rtdcal";
static QueueHandle_t s_q;
static char s_line[64];
static size_t s_len;
static bool s_overflow;

bool rtd_cal_console_init(void)
{
    s_q = xQueueCreate(2, sizeof(rtd_cal_cmd_t));
    return s_q != NULL;
}

static void usage(void)
{
    ESP_LOGW(TAG, "usage: rtdcal pan <r_cal_ohm> [n %u..%u, default %u] | rtdcal pan clear | rtdcal pan show",
             (unsigned)RTD_CAL_N_MIN, (unsigned)RTD_CAL_N_MAX, (unsigned)RTD_CAL_N_DEFAULT);
}

static void line_done(void)
{
    s_line[s_len] = '\0';
    if (diag_console_line(s_line, s_overflow)) { /* "diag ..." (monitor task, like this reader) */
        s_len = 0;
        s_overflow = false;
        return;
    }
    rtd_cal_cmd_t c;
    rtd_cal_cmd_kind_t k = s_overflow ? RTD_CAL_CMD_INVALID : rtd_cal_parse(s_line, &c);
    if (s_overflow && strncmp(s_line, "rtdcal", 6) != 0) k = RTD_CAL_CMD_NONE;
    s_len = 0;
    s_overflow = false;
    if (k == RTD_CAL_CMD_NONE) return;
    if (k == RTD_CAL_CMD_INVALID) {
        usage();
        return;
    }
    float bay = NAN;
    c.board_temp_c = (k == RTD_CAL_CMD_START && read_bay_temperature(&bay)) ? bay : NAN;
    if (s_q == NULL || xQueueSend(s_q, &c, 0) != pdTRUE) ESP_LOGW(TAG, "busy: command dropped");
}

void rtd_cal_console_poll(void)
{
    char buf[32];
    for (int rounds = 0; rounds < 4; rounds++) {
        ssize_t n = read(STDIN_FILENO, buf, sizeof buf);
        if (n <= 0) return;
        for (ssize_t i = 0; i < n; i++) {
            char ch = buf[i];
            if (ch == '\n' || ch == '\r') {
                if (s_len > 0 || s_overflow) line_done();
            } else if (ch == '\0') {
                s_overflow = true; /* never accept a valid prefix of a binary line */
            } else if (s_len + 1 < sizeof s_line) {
                s_line[s_len++] = ch;
            } else {
                s_overflow = true;
            }
        }
    }
}

static void show(void)
{
    float g = 1.0f;
    rtd_cal_reject_t why = RTD_CAL_REJECT_NONE;
    rtd_cal_state_t st = rtd_service_cal_state(RTD_CAL_CH_PAN, &g, &why);
    ESP_LOGI(TAG, "pan: %s, gain %.7f%s%s", rtd_cal_state_name(st), (double)g,
             st == RTD_CAL_REJECTED ? ", reason " : "", st == RTD_CAL_REJECTED ? rtd_cal_reject_name(why) : "");
}

void rtd_cal_console_control_tick(void)
{
    rtd_cal_cmd_t c;
    if (s_q != NULL && xQueueReceive(s_q, &c, 0) == pdTRUE) {
        rtd_cal_run_t r;
        switch (c.kind) {
        case RTD_CAL_CMD_START:
            r = rtd_service_cal_start(c.channel, c.r_cal_ohm, c.n, c.board_temp_c);
            if (r == RTD_CAL_RUN_RUNNING)
                ESP_LOGI(TAG, "pan: sampling %u conversions of %.4f ohm (~%u ms)", (unsigned)c.n,
                         (double)c.r_cal_ohm, (unsigned)(c.n * 167u / 10u));
            else
                ESP_LOGW(TAG, "pan: %s", rtd_cal_run_name(r));
            break;
        case RTD_CAL_CMD_CLEAR:
            r = rtd_service_cal_clear(c.channel);
            ESP_LOGW(TAG, "pan clear: %s", rtd_cal_run_name(r));
            show();
            break;
        case RTD_CAL_CMD_SHOW:
        default:
            show();
            break;
        }
    }
    rtd_cal_report_t rep;
    if (rtd_service_cal_result(&rep)) {
        ESP_LOGI(TAG, "pan run: %s; n %u, code mean %.4f, sigma %.3f LSB (min %u max %u), 3 sigma/sqrt(n) %.3f LSB "
                      "= %.4f K at 250 C; gain now %.7f%s",
                 rtd_cal_run_name(rep.result), (unsigned)rep.n, (double)rep.code_mean, (double)rep.code_sigma,
                 (unsigned)rep.code_min, (unsigned)rep.code_max, (double)rep.mean_3sigma_lsb,
                 (double)rep.resolution_k_250c, (double)rep.gain,
                 rep.result == RTD_CAL_RUN_FAULT ? " (07h fault during sampling)" : "");
        if (rep.result == RTD_CAL_RUN_OK && rep.code_sigma < 0.5f)
            ESP_LOGW(TAG, "pan run: code sigma below 0.5 LSB: the mean does not dither, residual up to 0.020 K "
                          "at 250 C");
    }
}
