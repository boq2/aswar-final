import serial
import struct
import time

# Check available ports and use the first USB serial port found
import serial.tools.list_ports
available_ports = [port.device for port in serial.tools.list_ports.comports()]
usb_ports = [p for p in available_ports if 'usbserial' in p or 'ttyUSB' in p or 'ttyACM' in p]

if usb_ports:
    PORT = usb_ports[0]
    print(f"Using USB serial port: {PORT}")
else:
    PORT = "/dev/cu.usbserial-0001"  # Fallback
    print(f"No USB serial ports found. Available ports: {available_ports}")
    print(f"Using fallback port: {PORT} (may not work)")

BAUD = 19200

# ---- Tuning knobs ----
SERIAL_TIMEOUT_S   = 5          # Per-read serial timeout
POLL_INTERVAL_S    = 0.2        # How often to poll for a finger
MAX_WAIT_FOR_FINGER_S = 60      # Overall time to wait before giving up
# ----------------------

def frame(cmd, p1=0, p2=0, p3=0):
    chk = cmd ^ p1 ^ p2 ^ p3 ^ 0x00
    return bytes([0xF5, cmd, p1, p2, p3, 0x00, chk, 0xF5])

def read_exact(ser, n):
    buf = bytearray()
    while len(buf) < n:
        chunk = ser.read(n - len(buf))
        if not chunk:
            raise RuntimeError("Timeout reading serial")
        buf += chunk
    return bytes(buf)

def read_ack_header(ser, expect_cmd):
    hdr = read_exact(ser, 8)
    if hdr[0] != 0xF5 or hdr[1] != expect_cmd or hdr[-1] != 0xF5:
        raise RuntimeError(f"Bad ACK header: {hdr.hex()}")
    hi, lo, q3 = hdr[2], hdr[3], hdr[4]
    # many modules set a nonzero Q3 when no finger is detected or on busy/error
    if q3 != 0x00:
        raise RuntimeError(f"Sensor returned error Q3=0x{q3:02X}")
    length = (hi << 8) | lo
    return length

def read_data_packet(ser, expect_len):
    start = read_exact(ser, 1)
    if start[0] != 0xF5:
        raise RuntimeError("Bad data packet start")
    data = read_exact(ser, expect_len)
    chk = read_exact(ser, 1)[0]
    end = read_exact(ser, 1)[0]
    if end != 0xF5:
        raise RuntimeError("Bad data packet end")
    # (optional) verify checksum here if your module specifies it
    return data

def nibble_to_8bit(v4):
    return v4 * 17

def unpack_4bpp_to_8bpp(buf_4b, width, height):
    pixels = bytearray(width*height)
    i = 0
    for b in buf_4b:
        hi = (b >> 4) & 0x0F
        lo = b & 0x0F
        if i < width*height:
            pixels[i] = nibble_to_8bit(hi); i += 1
        if i < width*height:
            pixels[i] = nibble_to_8bit(lo); i += 1
    return bytes(pixels)

def scale_image(gray8, width, height, scale_factor):
    """Scale up the image by repeating each pixel scale_factor times in both directions"""
    new_width = width * scale_factor
    new_height = height * scale_factor
    scaled = bytearray(new_width * new_height)
    
    for y in range(height):
        for x in range(width):
            pixel_value = gray8[y * width + x]
            # Repeat the pixel scale_factor times in both x and y
            for dy in range(scale_factor):
                for dx in range(scale_factor):
                    new_y = y * scale_factor + dy
                    new_x = x * scale_factor + dx
                    scaled[new_y * new_width + new_x] = pixel_value
    
    return bytes(scaled), new_width, new_height

def write_bmp_8bpp(path, gray8, width, height):
    row_size = width
    assert len(gray8) == width*height
    bfType = b'BM'
    palette_size = 256 * 4
    offset = 14 + 40 + palette_size
    file_size = offset + row_size * height
    bf = struct.pack('<2sIHHI', bfType, file_size, 0, 0, offset)
    bi = struct.pack('<IIIHHIIIIII',
        40,
        width,
        height,
        1,
        8,
        0,
        row_size*height,
        2835, 2835,
        256,
        0
    )
    palette = bytearray()
    for i in range(256):
        palette += bytes([i, i, i, 0])
    with open(path, 'wb') as f:
        f.write(bf); f.write(bi); f.write(palette)
        for row in range(height-1, -1, -1):
            start = row*width
            f.write(gray8[start:start+width])

def wait_for_finger_and_get_length(ser):
    """
    Poll the sensor with the 'get image' command (0x24) until it ACKs with Q3==0x00,
    meaning the image is ready (finger placed), or until MAX_WAIT_FOR_FINGER_S elapses.
    """
    deadline = time.time() + MAX_WAIT_FOR_FINGER_S
    last_err = None

    print(f"Place finger on sensor (waiting up to {MAX_WAIT_FOR_FINGER_S}s)...")
    while True:
        try:
            ser.reset_input_buffer()
            ser.write(frame(0x24, 0, 0, 0))
            length = read_ack_header(ser, 0x24)
            return length
        except RuntimeError as e:
            last_err = e
            # Typical cases:
            # - "Sensor returned error Q3=0x??" (no finger / busy)
            # - "Timeout reading serial" (no response yet)
            if time.time() > deadline:
                raise TimeoutError(f"Timed out waiting for finger: {last_err}") from last_err
            time.sleep(POLL_INTERVAL_S)

def main():
    try:
        with serial.Serial(PORT, BAUD, timeout=SERIAL_TIMEOUT_S) as ser:
            length = wait_for_finger_and_get_length(ser)
            print(f"Sensor reported image length: {length}")
            img4 = read_data_packet(ser, length)

            # Most modules are square. If the module is 4bpp, width*height == length*2
            # Compute square dimensions from that.
            wh = int((length * 2) ** 0.5)
            width = height = wh
            if width * height != length * 2:
                # Fallback if it isn't a perfect square; adjust as needed for your model.
                raise RuntimeError(f"Cannot infer square size from length={length}")

            print(f"Original image dimensions: {width}x{height}")
            img8 = unpack_4bpp_to_8bpp(img4, width, height)
            
            # Save original size
            write_bmp_8bpp("finger_original.bmp", img8, width, height)
            print("Saved finger_original.bmp")
            
            # Scale up the image (make it 4x larger = 320x320 pixels)
            scale_factor = 4
            scaled_img8, scaled_width, scaled_height = scale_image(img8, width, height, scale_factor)
            write_bmp_8bpp("finger_large.bmp", scaled_img8, scaled_width, scaled_height)
            print(f"Saved finger_large.bmp ({scaled_width}x{scaled_height} pixels - {scale_factor}x larger)")
            
            # Also create an even larger version (8x = 640x640 pixels)
            scale_factor_xl = 8
            xl_img8, xl_width, xl_height = scale_image(img8, width, height, scale_factor_xl)
            write_bmp_8bpp("finger_xl.bmp", xl_img8, xl_width, xl_height)
            print(f"Saved finger_xl.bmp ({xl_width}x{xl_height} pixels - {scale_factor_xl}x larger)")
            
            # Create a super large version (16x = 1280x1280 pixels)
            scale_factor_xxl = 16
            xxl_img8, xxl_width, xxl_height = scale_image(img8, width, height, scale_factor_xxl)
            write_bmp_8bpp("finger_super_large.bmp", xxl_img8, xxl_width, xxl_height)
            print(f"Saved finger_super_large.bmp ({xxl_width}x{xxl_height} pixels - {scale_factor_xxl}x larger)")
            
            # Create an ultra large version (24x = 1920x1920 pixels)
            scale_factor_ultra = 24
            ultra_img8, ultra_width, ultra_height = scale_image(img8, width, height, scale_factor_ultra)
            write_bmp_8bpp("finger_ultra_large.bmp", ultra_img8, ultra_width, ultra_height)
            print(f"Saved finger_ultra_large.bmp ({ultra_width}x{ultra_height} pixels - {scale_factor_ultra}x larger)")
            
            # Create a massive full-screen version (50x = 4000x4000 pixels)
            scale_factor_massive = 50
            massive_img8, massive_width, massive_height = scale_image(img8, width, height, scale_factor_massive)
            write_bmp_8bpp("finger_massive.bmp", massive_img8, massive_width, massive_height)
            print(f"Saved finger_massive.bmp ({massive_width}x{massive_height} pixels - {scale_factor_massive}x larger)")
            
            # Create an extreme full-screen version (80x = 6400x6400 pixels)
            scale_factor_extreme = 80
            extreme_img8, extreme_width, extreme_height = scale_image(img8, width, height, scale_factor_extreme)
            write_bmp_8bpp("finger_extreme.bmp", extreme_img8, extreme_width, extreme_height)
            print(f"Saved finger_extreme.bmp ({extreme_width}x{extreme_height} pixels - {scale_factor_extreme}x larger)")
            print("The extreme version should fill your entire screen!")
            
    except KeyboardInterrupt:
        print("\nCancelled by user.")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
