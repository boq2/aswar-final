import cv2
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image
import os
import glob

def robust_fingerprint_enhancement(image):
    """Robust fingerprint enhancement that preserves ridge information"""
    
    # Ensure grayscale
    if len(image.shape) == 3:
        image = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    
    original = image.copy()
    
    # Step 1: Gentle normalization
    normalized = cv2.normalize(image, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    
    # Step 2: Moderate CLAHE (less aggressive)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
    clahe_enhanced = clahe.apply(normalized)
    
    # Step 3: Gaussian blur for noise reduction
    blurred = cv2.GaussianBlur(clahe_enhanced, (3, 3), 0)
    
    # Step 4: Selective Gabor filtering (fewer orientations, more conservative)
    gabor_results = []
    
    # Use fewer orientations and more conservative parameters
    orientations = [0, 45, 90, 135]  # Only 4 orientations
    
    for theta_deg in orientations:
        theta = np.deg2rad(theta_deg)
        # More conservative Gabor parameters
        kernel = cv2.getGaborKernel((11, 11), 3, theta, 2*np.pi/6, 0.5, 0, ktype=cv2.CV_32F)
        filtered = cv2.filter2D(blurred, cv2.CV_32F, kernel)
        gabor_results.append(np.abs(filtered))
    
    # Combine Gabor responses more conservatively
    gabor_combined = np.mean(gabor_results, axis=0)  # Use mean instead of max
    gabor_combined = np.clip(gabor_combined, 0, 255).astype(np.uint8)
    
    # Step 5: Conservative enhancement
    # Blend with original to preserve information
    alpha = 0.7  # Weight for enhanced image
    beta = 0.3   # Weight for original image
    conservative_enhanced = cv2.addWeighted(gabor_combined, alpha, clahe_enhanced, beta, 0)
    
    # Step 6: Gentle sharpening
    kernel_sharpen = np.array([[-1,-1,-1],
                              [-1, 9,-1],
                              [-1,-1,-1]]) * 0.1  # Gentle sharpening
    sharpened = cv2.filter2D(conservative_enhanced, -1, kernel_sharpen)
    sharpened = np.clip(sharpened, 0, 255).astype(np.uint8)
    
    # Step 7: Histogram equalization (final touch)
    final_enhanced = cv2.equalizeHist(sharpened)
    
    return final_enhanced

def simple_enhancement(image):
    """Very simple but effective enhancement"""
    
    if len(image.shape) == 3:
        image = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    
    # Just CLAHE + histogram equalization
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
    clahe_result = clahe.apply(image)
    
    # Histogram equalization
    hist_eq = cv2.equalizeHist(clahe_result)
    
    return hist_eq

def unsharp_mask_enhancement(image):
    """Unsharp masking for ridge enhancement"""
    
    if len(image.shape) == 3:
        image = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    
    # Apply Gaussian blur
    blurred = cv2.GaussianBlur(image, (9, 9), 2.0)
    
    # Create unsharp mask
    unsharp_mask = cv2.addWeighted(image, 2.0, blurred, -1.0, 0)
    unsharp_mask = np.clip(unsharp_mask, 0, 255).astype(np.uint8)
    
    return unsharp_mask

def morphological_enhancement(image):
    """Morphological operations for ridge enhancement"""
    
    if len(image.shape) == 3:
        image = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    
    # Apply CLAHE first
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
    enhanced = clahe.apply(image)
    
    # Morphological operations
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    
    # Opening to remove noise
    opening = cv2.morphologyEx(enhanced, cv2.MORPH_OPEN, kernel)
    
    # Closing to fill gaps
    closing = cv2.morphologyEx(opening, cv2.MORPH_CLOSE, kernel)
    
    return closing

def enhance_fingerprint_image(image_path, output_dir="enhanced_images"):
    """Enhance a single fingerprint image and save results"""
    
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)
    
    # Load image
    image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if image is None:
        image = np.array(Image.open(image_path).convert('L'))
    
    original = image.copy()
    filename = os.path.basename(image_path)
    name, ext = os.path.splitext(filename)
    
    # Apply different enhancement methods
    robust_result = robust_fingerprint_enhancement(image)
    simple_result = simple_enhancement(image)
    unsharp_result = unsharp_mask_enhancement(image)
    morpho_result = morphological_enhancement(image)
    
    # Save enhanced images
    cv2.imwrite(os.path.join(output_dir, f"{name}_robust_enhanced{ext}"), robust_result)
    cv2.imwrite(os.path.join(output_dir, f"{name}_simple_enhanced{ext}"), simple_result)
    cv2.imwrite(os.path.join(output_dir, f"{name}_unsharp_enhanced{ext}"), unsharp_result)
    cv2.imwrite(os.path.join(output_dir, f"{name}_morpho_enhanced{ext}"), morpho_result)
    
    print(f"✅ Enhanced {filename} and saved to {output_dir}/")
    
    return {
        'original': original,
        'robust': robust_result,
        'simple': simple_result,
        'unsharp': unsharp_result,
        'morphological': morpho_result
    }

def enhance_all_fingerprints(input_dir=".", output_dir="enhanced_images"):
    """Enhance all fingerprint images in the current directory"""
    
    # Find all image files
    image_extensions = ['*.bmp', '*.jpg', '*.jpeg', '*.png', '*.tiff']
    image_files = []
    
    for ext in image_extensions:
        image_files.extend(glob.glob(os.path.join(input_dir, ext)))
    
    if not image_files:
        print("No image files found in the current directory.")
        return
    
    print(f"Found {len(image_files)} image files to enhance...")
    
    for image_path in image_files:
        try:
            enhance_fingerprint_image(image_path, output_dir)
        except Exception as e:
            print(f"Error processing {image_path}: {e}")
    
    print(f"✅ All images enhanced and saved to {output_dir}/")

def compare_enhancement_methods(image_path):
    """Compare all enhancement methods for a single image"""
    
    # Load image
    image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if image is None:
        image = np.array(Image.open(image_path).convert('L'))
    
    original = image.copy()
    
    # Apply different enhancement methods
    robust_result = robust_fingerprint_enhancement(image)
    simple_result = simple_enhancement(image)
    unsharp_result = unsharp_mask_enhancement(image)
    morpho_result = morphological_enhancement(image)
    
    # Display results
    plt.figure(figsize=(20, 12))
    
    # Original
    plt.subplot(2, 3, 1)
    plt.imshow(original, cmap='gray')
    plt.title('Original')
    plt.axis('off')
    
    # Robust enhancement
    plt.subplot(2, 3, 2)
    plt.imshow(robust_result, cmap='gray')
    plt.title('Robust Enhancement')
    plt.axis('off')
    
    # Simple enhancement
    plt.subplot(2, 3, 3)
    plt.imshow(simple_result, cmap='gray')
    plt.title('Simple Enhancement (CLAHE + Hist Eq)')
    plt.axis('off')
    
    # Unsharp masking
    plt.subplot(2, 3, 4)
    plt.imshow(unsharp_result, cmap='gray')
    plt.title('Unsharp Mask Enhancement')
    plt.axis('off')
    
    # Morphological
    plt.subplot(2, 3, 5)
    plt.imshow(morpho_result, cmap='gray')
    plt.title('Morphological Enhancement')
    plt.axis('off')
    
    # Show histogram of original vs best result
    plt.subplot(2, 3, 6)
    plt.hist(original.ravel(), bins=50, alpha=0.7, label='Original', color='blue')
    plt.hist(simple_result.ravel(), bins=50, alpha=0.7, label='Enhanced', color='red')
    plt.title('Histogram Comparison')
    plt.legend()
    
    plt.suptitle(f'Enhancement Comparison: {os.path.basename(image_path)}', fontsize=16)
    plt.tight_layout()
    plt.show()
    
    print("✅ Enhancement comparison completed!")
    print("Try the 'Simple Enhancement' - it often works best for distorted images.")

if __name__ == "__main__":
    print("FINGERPRINT ENHANCEMENT TOOL")
    print("="*35)
    print("Available functions:")
    print("1. enhance_fingerprint_image('path/to/image.bmp') - Enhance single image")
    print("2. enhance_all_fingerprints() - Enhance all images in current directory")
    print("3. compare_enhancement_methods('path/to/image.bmp') - Compare all methods")
    print()
    print("Example usage:")
    print("enhance_all_fingerprints()  # Enhance all BMP files in current directory")
    print("compare_enhancement_methods('finger_original.bmp')  # Compare methods")
    print()
    print("The enhancement methods are conservative and preserve ridge details.")