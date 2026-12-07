# heart_rate.py
# Hartslag + eenvoudige SpO2 voor MAX30102 (MicroPython)

IR_AC_Max = 20
IR_AC_Min = -20
IR_AC_Signal_Current = 0
IR_AC_Signal_Previous = 0
IR_AC_Signal_min = 0
IR_AC_Signal_max = 0
ir_avg_reg = 0

cbuf = [0] * 32
offset = 0
FIRCoeffs = [172, 321, 579, 927, 1360, 1858, 2390, 2916, 3391, 3768, 4012, 4096]

def averageDCEstimator(x):
    global ir_avg_reg
    ir_avg_reg += (((x << 15) - ir_avg_reg) >> 4)
    return ir_avg_reg >> 15

def mul16(x, y):
    return x * y

def lowPassFIRFilter(din):
    global offset, cbuf
    cbuf[offset] = din
    z = mul16(FIRCoeffs[11], cbuf[(offset - 11) & 0x1F])
    for i in range(11):
        z += mul16(FIRCoeffs[i], cbuf[(offset - i) & 0x1F] + cbuf[(offset - 22 + i) & 0x1F])
    offset = (offset + 1) % 32
    return z >> 15

def checkForBeat(sample):
    global IR_AC_Signal_Current, IR_AC_Signal_Previous
    global IR_AC_Max, IR_AC_Min, IR_AC_Signal_min, IR_AC_Signal_max

    beatDetected = False
    IR_AC_Signal_Previous = IR_AC_Signal_Current

    avg = averageDCEstimator(sample)
    IR_AC_Signal_Current = lowPassFIRFilter(sample - avg)

    if IR_AC_Signal_Previous < 0 and IR_AC_Signal_Current >= 0:
        IR_AC_Max = IR_AC_Signal_max
        IR_AC_Min = IR_AC_Signal_min
        IR_AC_Signal_max = 0
        if (IR_AC_Max - IR_AC_Min) > 25 and (IR_AC_Max - IR_AC_Min) < 1000:
            beatDetected = True

    if IR_AC_Signal_Previous > 0 and IR_AC_Signal_Current <= 0:
        IR_AC_Signal_min = 0

    if IR_AC_Signal_Current > IR_AC_Signal_Previous:
        IR_AC_Signal_max = max(IR_AC_Signal_max, IR_AC_Signal_Current)
    if IR_AC_Signal_Current < IR_AC_Signal_Previous:
        IR_AC_Signal_min = min(IR_AC_Signal_min, IR_AC_Signal_Current)

    return beatDetected

# ---------- Eenvoudige SpO2 berekening ----------
def bereken_spo2(red_ac, ir_ac, red_dc, ir_dc):
    """
    Eenvoudige ratio-of-ratios SpO2 berekening.
    Geeft een redelijke schatting (niet medisch nauwkeurig).
    """
    if ir_dc == 0 or red_dc == 0:
        return 0

    # R-waarde
    r = (red_ac / red_dc) / (ir_ac / ir_dc)

    # Empirische formule (veel gebruikt bij MAX30102)
    spo2 = 110.0 - 25.0 * r

    # Begrenzen
    if spo2 > 100:
        spo2 = 100
    if spo2 < 80:
        spo2 = 80

    return spo2