import cv2
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image
from google.colab import files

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

def fixed_enhancement_comparison():
    """Compare multiple fixed enhancement methods"""
    
    print("FIXED ENHANCEMENT METHODS COMPARISON")
    print("="*40)
    
    uploaded = files.upload()
    
    for filename in uploaded.keys():
        print(f"Processing: {filename}")
        
        # Load image
        image = cv2.imread(filename, cv2.IMREAD_GRAYSCALE)
        if image is None:
            image = np.array(Image.open(filename).convert('L'))
        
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
        
        plt.suptitle(f'Fixed Enhancement Comparison: {filename}', fontsize=16)
        plt.tight_layout()
        plt.show()
        
        print("✅ Enhancement completed!")
        print("Try the 'Simple Enhancement' - it often works best for distorted images.")

def quick_fix_enhancement():
    """Quick and reliable enhancement method"""
    
    print("QUICK FIX ENHANCEMENT")
    print("="*25)
    
    uploaded = files.upload()
    
    for filename in uploaded.keys():
        image = cv2.imread(filename, cv2.IMREAD_GRAYSCALE)
        if image is None:
            image = np.array(Image.open(filename).convert('L'))
        
        # Simple but effective approach
        enhanced = simple_enhancement(image)
        
        plt.figure(figsize=(15, 7))
        
        plt.subplot(1, 2, 1)
        plt.imshow(image, cmap='gray')
        plt.title('Original')
        plt.axis('off')
        
        plt.subplot(1, 2, 2)
        plt.imshow(enhanced, cmap='gray')
        plt.title('Enhanced (Fixed)')
        plt.axis('off')
        
        plt.suptitle(f'Quick Fix Result: {filename}')
        plt.tight_layout()
        plt.show()
        
        print(f"✅ Successfully enhanced {filename}")

if __name__ == "__main__":
    print("FIXED ENHANCEMENT METHODS")
    print("="*30)
    print("The previous method was too aggressive and lost information.")
    print("These fixed methods are more conservative and preserve ridge details:")
    print()
    print("1. quick_fix_enhancement() - Simple CLAHE + histogram equalization")
    print("2. fixed_enhancement_comparison() - Compare 4 different methods")
    print()
    print("Start with quick_fix_enhancement() - it's usually most reliable!")