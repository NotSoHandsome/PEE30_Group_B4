# heart_rate.py
# MicroPython port of SparkFun / Maxim PBA Heart Rate algorithm

IR_AC_Max = 20
IR_AC_Min = -20
IR_AC_Signal_Current = 0
IR_AC_Signal_Previous = 0
IR_AC_Signal_min = 0
IR_AC_Signal_max = 0
IR_Average_Estimated = 0
positiveEdge = 0
negativeEdge = 0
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
    global positiveEdge, negativeEdge

    beatDetected = False
    IR_AC_Signal_Previous = IR_AC_Signal_Current

    avg = averageDCEstimator(sample)
    IR_AC_Signal_Current = lowPassFIRFilter(sample - avg)

    # Rising edge (zero crossing)
    if IR_AC_Signal_Previous < 0 and IR_AC_Signal_Current >= 0:
        IR_AC_Max = IR_AC_Signal_max
        IR_AC_Min = IR_AC_Signal_min
        positiveEdge = 1
        negativeEdge = 0
        IR_AC_Signal_max = 0
        if (IR_AC_Max - IR_AC_Min) > 20 and (IR_AC_Max - IR_AC_Min) < 1000:
            beatDetected = True

    # Falling edge
    if IR_AC_Signal_Previous > 0 and IR_AC_Signal_Current <= 0:
        positiveEdge = 0
        negativeEdge = 1
        IR_AC_Signal_min = 0

    if positiveEdge and IR_AC_Signal_Current > IR_AC_Signal_Previous:
        IR_AC_Signal_max = IR_AC_Signal_Current
    if negativeEdge and IR_AC_Signal_Current < IR_AC_Signal_Previous:
        IR_AC_Signal_min = IR_AC_Signal_Current

    return beatDetected