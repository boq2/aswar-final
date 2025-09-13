# Fingerprint Scanner Application

A comprehensive Python application that captures fingerprint images from a serial fingerprint scanner device, generates multiple scaled versions, and provides advanced image enhancement capabilities.

## Features

- **Serial Communication**: Automatically detects and connects to USB serial fingerprint scanners
- **Real-time Fingerprint Capture**: Waits for finger placement and captures the image when ready
- **Multiple Image Formats**: Generates various scaled versions of the captured fingerprint
- **Advanced Image Enhancement**: Multiple enhancement algorithms to improve fingerprint quality
- **BMP Output**: Saves images in BMP format with grayscale palette
- **Configurable Settings**: Adjustable timeouts, polling intervals, and scaling factors

## Generated Image Sizes

The application creates multiple versions of each captured fingerprint:

| File Name | Scale Factor | Dimensions | Description |
|-----------|--------------|------------|-------------|
| `finger_original.bmp` | 1x | 80x80 | Original captured size |
| `finger_large.bmp` | 4x | 320x320 | 4x larger |
| `finger_xl.bmp` | 8x | 640x640 | 8x larger |
| `finger_super_large.bmp` | 16x | 1280x1280 | 16x larger |
| `finger_ultra_large.bmp` | 24x | 1920x1920 | 24x larger |
| `finger_massive.bmp` | 50x | 4000x4000 | 50x larger |
| `finger_extreme.bmp` | 80x | 6400x6400 | 80x larger (full screen) |

## Requirements

- Python 3.6+
- pyserial library
- opencv-python (cv2)
- numpy
- matplotlib
- Pillow (PIL)
- Compatible fingerprint scanner with serial communication

## Installation

1. Clone this repository:
```bash
git clone https://github.com/boq2/aswar-final.git
cd aswar-final
```

2. Install required dependencies:
```bash
pip install pyserial opencv-python numpy matplotlib Pillow
```

3. Connect your fingerprint scanner via USB

## Usage

1. Run the application:
```bash
python py.py
```

2. Place your finger on the scanner when prompted
3. Wait for the image capture and processing to complete
4. Check the generated BMP files in the same directory

## Image Enhancement

The project includes advanced fingerprint enhancement capabilities:

### Enhancement Methods

1. **Robust Enhancement**: Multi-step process with Gabor filtering, CLAHE, and conservative blending
2. **Simple Enhancement**: CLAHE + histogram equalization (recommended for most cases)
3. **Unsharp Mask Enhancement**: Sharpening technique for ridge enhancement
4. **Morphological Enhancement**: Noise reduction and gap filling

### Usage

```python
# Enhance a single image
from fingerprint_enhancement_standalone import enhance_fingerprint_image
enhance_fingerprint_image('finger_original.bmp')

# Enhance all images in current directory
from fingerprint_enhancement_standalone import enhance_all_fingerprints
enhance_all_fingerprints()

# Compare all enhancement methods
from fingerprint_enhancement_standalone import compare_enhancement_methods
compare_enhancement_methods('finger_original.bmp')
```

### Enhancement Features

- **Conservative Processing**: Preserves ridge information while improving quality
- **Multiple Algorithms**: Choose the best enhancement method for your specific needs
- **Batch Processing**: Enhance multiple images at once
- **Visual Comparison**: Side-by-side comparison of different enhancement methods
- **Automatic Saving**: Enhanced images are automatically saved with descriptive names

## Configuration

You can modify the following parameters in the script:

```python
SERIAL_TIMEOUT_S   = 5          # Per-read serial timeout
POLL_INTERVAL_S    = 0.2        # How often to poll for a finger
MAX_WAIT_FOR_FINGER_S = 60      # Overall time to wait before giving up
```

## Hardware Compatibility

The application automatically detects USB serial ports with the following patterns:
- `usbserial` (macOS)
- `ttyUSB` (Linux)
- `ttyACM` (Linux)

If no USB serial ports are found, it falls back to `/dev/cu.usbserial-0001`.

## Project Structure

```
aswar-final/
├── py.py                                    # Main fingerprint scanner application
├── fingerprint_enhancement.py               # Google Colab enhancement version
├── fingerprint_enhancement_standalone.py    # Standalone enhancement tool
├── README.md                                # Project documentation
├── .gitignore                               # Git ignore configuration
└── finger_*.bmp                            # Generated fingerprint images
```

## Technical Details

- **Image Format**: 4-bit per pixel (4bpp) captured from scanner, converted to 8-bit per pixel (8bpp) for output
- **Serial Protocol**: Uses custom frame format with checksums
- **Scaling Algorithm**: Pixel replication for upscaling
- **Output Format**: BMP with grayscale palette
- **Enhancement**: Multiple algorithms including CLAHE, Gabor filtering, and morphological operations

## Troubleshooting

### No USB Serial Ports Found
- Ensure your fingerprint scanner is properly connected
- Check device drivers are installed
- Try running with administrator/sudo privileges

### Timeout Errors
- Increase `MAX_WAIT_FOR_FINGER_S` if you need more time to place your finger
- Check serial connection and baud rate compatibility

### Image Quality Issues
- Ensure finger is placed firmly on the scanner
- Clean the scanner surface
- Try different scaling factors for better visibility

## License

This project is open source. Feel free to modify and distribute according to your needs.

## Contributing

Contributions are welcome! Please feel free to submit issues and pull requests.

## Author

Created by [Your Name] - A fingerprint scanning solution for various applications.