from pymodbus.client import ModbusSerialClient
import time
import numpy as np

# ===== Initialize Modbus RTU client =====
client = ModbusSerialClient(
    port='COM4',      # Change to your COM port
    baudrate=115200,
    parity='N',
    stopbits=1,
    bytesize=8,
    timeout=1
)

if not client.connect():
    print("Unable to connect")
    exit()

device_id = 1  # Modbus slave ID

# ===== Curve display parameters =====
SP_BASES = [0x8000,0x9000,0x9100,0x9200,0x9300,0x9400,0x9500,0x9600]  # SP_BASE for channels 0–7
CHANNELS = list(range(8))
HEIGHT = 400
DATA_MIN = 0
DATA_MAX = 1000
COLORS = [0xF800, 0x07E0, 0x001F, 0xFFE0, 0xF81F, 0x07FF, 0xFFFF, 0xFD20]
INTERVAL = 7
CURVE_WIDTH = 2
TOTAL_TIME = 110
SEND_INTERVAL = 1;

Y_CENTRAL = 272
VD_CENTRAL = (DATA_MAX + DATA_MIN) // 2
MAGNIFICATION = int((HEIGHT / (DATA_MAX - DATA_MIN)) * 256)

# ===== Initialize curve displays for all channels =====
for idx, ch in enumerate(CHANNELS):
    base = SP_BASES[idx]
    client.write_register(base + 0x05, Y_CENTRAL, device_id=device_id)
    time.sleep(0.01)
    client.write_register(base + 0x06, VD_CENTRAL, device_id=device_id)
    time.sleep(0.01)
    client.write_register(base + 0x07, COLORS[idx], device_id=device_id)
    time.sleep(0.01)
    client.write_register(base + 0x08, MAGNIFICATION, device_id=device_id)
    time.sleep(0.01)
    client.write_register(base + 0x09, (ch << 8) | (INTERVAL & 0xFF), device_id=device_id)
    time.sleep(0.01)
    client.write_register(base + 0x00, 0x0000, device_id=device_id)  # clear curve
    time.sleep(0.01)
    client.write_register(base + 0x0A, (CURVE_WIDTH << 8), device_id=device_id)
    time.sleep(0.01)
    client.write_register(address=0x0301 + (ch * 2), value=0x0000, device_id=device_id)
    time.sleep(0.01)

# Clear global curve buffer
client.write_register(0x0300, 0x0000, device_id=device_id)
time.sleep(0.05)

print("✓ Curve displays initialized successfully for 8 channels!")

# ===== Generate waveforms =====
num_points = int(TOTAL_TIME /SEND_INTERVAL)
t = np.linspace(0, 2*np.pi, num_points)

# Example: 8 different waveforms (phase-shifted sine waves)
waveforms = [((np.sin(t + ch*np.pi/8) + 1)/2*1000).astype(int) for ch in CHANNELS]

# ===== Stream points using proper DGUS frame =====
for i in range(num_points):
    frame = [0x5AA5, 0x0800]  # Start + 8 blocks

    # Add channel data (high byte = channel, low byte = 0x01)
    for ch in CHANNELS:
        frame.append((ch << 8) | 0x01)  # Channel ID + 1 data point
        frame.append(waveforms[ch][i])  # Data value

    # Write frame to 0x0310
    client.write_registers(0x0310, frame, device_id=device_id)
    #time.sleep(0.05)

    # Debug print
    vals = [waveforms[ch][i] for ch in CHANNELS]
    print(f"Point {i}: {vals}")
    time.sleep(SEND_INTERVAL)

print("✓ Real-time waveforms sent successfully for all 8 channels.")
client.close()
print("Modbus connection closed")
