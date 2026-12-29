# (g) C11: 1.5 mm pads for a probe, on the top. Each sits on its net's own track or beside its own via. The print says what it is
for k, (what, n, x, y, sx, sy) in enumerate((
        ("GND", "selv_gnd", 142.5, 48.3, 0, 0), ("15V", "V15_BLW", 139.75, 48.75, 0, 0), ("15V LOGIC", "v15_selv", 62.75, 86, 0, 0), ("12V1", "V_BLOWER", 162.75, 38.5, 0, 0), ("12V2", "V12_FAN2", 151.75, 48, 0, 0),
        ("5V", "V5_UI", 127.25, 45, 125.463, 45.085), ("3V3", "v3v3", 171, 63.25, 0, 0), ("GND", "selv_gnd", 60.5, 72.5, 0, 0), ("GND", "selv_gnd", 189, 80, 0, 0),
        ("OK", "all_good", 44, 50.5, 0, 0), ("LATCH", "PERMIT_LATCH", 33.25, 53.5, 0, 0), ("PERMIT", "permit", 67.25, 57.75, 0, 0), ("RUN EN", "RUN_EN", 209.5, 81, 0, 0), ("WDI", "IL_WDI", 71.5, 52.75, 0, 0),
        ("WDT", "wdt_good", 65.75, 60.25, 0, 0), ("BIAS", "bias_good_j4", 220.5, 72, 0, 0), ("BUS FAULT", "bus_fault", 47.25, 47.25, 0, 0), ("CT", "ct_mon", 36.25, 58.75, 0, 0), ("2V5", "ref2v5", 54.5, 81, 0, 0),
        ("EN 24V", "EN_24V", 180.75, 69, 0, 0), ("K2", "K2_LOW", 149.75, 30, 151, 25.6), ("COIL", "COIL_SENSE", 93.75, 29.25, 0, 0), ("SINK", "HS_SENSE", 55.75, 56.25, 0, 0), ("RIM", "RIM_SENSE", 174.5, 24.25, 0, 0),
        ("COIL RMS", "CT_RMS_ADC", 58.25, 76.5, 0, 0), ("MCU EN", "MCU_EN", 196.5, 67.5, 196.45, 66.8), ("SOUND", "SOUNDER", 92, 77, 0, 0))):
    f = add(f"TP{k + 1}", "Temper_Controller:TestPad_1.5mm", what, x, y, 0, n, "test pad", bom=False)
    f.Reference().SetVisible(False); t = f.Value(); t.SetLayer(p.F_SilkS); t.SetVisible(True); t.SetTextSize(V(.8, .8)); t.SetTextThickness(MM(.12))
    if sx: go(n, f"F:.25 {sx},{sy} {x},{y}")
go("RIM_SENSE", "F TP24.1 174.5,22.9 R173.1".replace("174.5,22.9 ", ""))
