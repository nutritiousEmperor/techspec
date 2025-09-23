import serial
import time

PORT = "/dev/rfcomm0"
BAUDRATE = 9600

# wiki: https://en.wikipedia.org/wiki/OBD-II_PIDs

def read_response(ser):
    """Read from ELM327 until '>' prompt"""
    response = b""
    start_time = time.time()
    while True:
        if time.time() - start_time > 2:  # 2s timeout
            break
        n = ser.in_waiting
        if n:
            response += ser.read(n)
            if b'>' in response:
                break
    return response


# My code:
def convertHexToDecimal(response):
    response = response.decode(errors='ignore')
    response = response.replace("\r", "").replace("\n", "").replace(" ", "").replace(">", "").upper()

    # Correct response header:
    # For current data use 01 as request code
    # As reply expect 41 from ecu.
    # (0x40 + 0x01 = 0x41) = 41
    correctResponseHeader = "41"

    # Define Pid codes:
    rpmPid = "0C"
    vehicleSpeedPid = "0D"

    responsePairArray = [response[i:i+2] for i in range(0, len(response), 2)]
    print(responsePairArray) # debug

    if(responsePairArray[0] != correctResponseHeader): # Check if response header is actually 41 otherwise don't go further and just return
        return

    # Define A & B:
    A = int(responsePairArray[2], 16) # This converts it from a hexadecimal value to a decimal.
    B = int(responsePairArray[3], 16)

    if(responsePairArray[0] == correctResponseHeader):
        if(responsePairArray[1] == rpmPid):
            currentRpm = (((256 * A) + B) // 4) # This is the formula for converting A & B to RPM. Check wikipedia.
            print(currentRpm)
        elif(responsePairArray[1] == vehicleSpeedPid):
            currentVehicleSpeed = A
            print(currentVehicleSpeed)

def requestDescriptionByPid(description):
    if(description == "Engine speed"): # Rpm : 0C (hex Pid)
        ser.write(b'010C\r')
    elif(description == "Vehicle speed"): # Speed : 0D (hex Pid)
        ser.write(b'010D\r')

with serial.Serial(PORT, BAUDRATE, timeout=1) as ser:
    # Initialize ELM327
    ser.write(b'AT Z\r')      # Reset
    time.sleep(2)
    ser.write(b'AT E0\r')     # Echo off
    time.sleep(0.1)
    ser.write(b'AT L0\r')     # Linefeed off
    time.sleep(0.1)
    ser.write(b'AT SP 3\r')   # Force ISO 9141-2
    time.sleep(0.1)

    try:
        while True:
            requestDescriptionByPid("Engine speed")        # Request RPM
            time.sleep(0.1)
            response = read_response(ser) # Read response
            if response is not None:
                convertHexToDecimal(response)
            ser.reset_input_buffer()  # Clear the response
            time.sleep(0.5)
    except serial.SerialException as e:
        print("Serial error:", e)
        ser.close()
