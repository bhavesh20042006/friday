"""
FRIDAY Local Vision Module -- Native Computer Vision processing.

Uses OpenCV to perform edge detection, contour analysis, and
face detection without needing to send images to an external API.
"""

from __future__ import annotations
import os
from pathlib import Path
from smolagents import tool

@tool
def analyze_image_edges(image_path: str) -> str:
    """
    Perform Canny Edge Detection on a local image using OpenCV.
    This creates a new image showing only the structural edges and outlines.

    Args:
        image_path: Absolute path to the source image.

    Returns:
        Path to the generated edge-detected image.
    """
    try:
        import cv2
        
        if not os.path.exists(image_path):
            return f"Error: Image not found at {image_path}"
            
        # Read image
        img = cv2.imread(image_path)
        if img is None:
            return "Error: Could not decode image."
            
        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Apply Gaussian Blur
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # Perform Canny Edge Detection
        edges = cv2.Canny(blurred, 50, 150)
        
        # Save result
        path = Path(image_path)
        out_path = path.parent / f"{path.stem}_edges{path.suffix}"
        
        cv2.imwrite(str(out_path), edges)
        
        return f"Edge detection successful. Structure map saved to: {out_path}"
    except ImportError:
        return "Error: opencv-python (cv2) not installed."
    except Exception as e:
        return f"Vision processing error: {e}"


@tool
def detect_faces(image_path: str) -> str:
    """
    Detect human faces in an image using OpenCV's Haar Cascades.
    Draws bounding boxes around detected faces and saves a new image.

    Args:
        image_path: Absolute path to the source image.

    Returns:
        Number of faces detected and path to the annotated image.
    """
    try:
        import cv2
        
        if not os.path.exists(image_path):
            return f"Error: Image not found at {image_path}"
            
        # Load the pre-trained Haar Cascade face detector
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        
        img = cv2.imread(image_path)
        if img is None:
            return "Error: Could not decode image."
            
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Detect faces
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
        
        if len(faces) == 0:
            return "No faces detected in the image."
            
        # Draw rectangles around faces
        # FRIDAY Blue/Cyan box: BGR format (255, 240, 0)
        for (x, y, w, h) in faces:
            cv2.rectangle(img, (x, y), (x+w, y+h), (255, 240, 0), 2)
            cv2.putText(img, 'Target', (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 240, 0), 2)
            
        path = Path(image_path)
        out_path = path.parent / f"{path.stem}_faces{path.suffix}"
        
        cv2.imwrite(str(out_path), img)
        
        return f"Detected {len(faces)} face(s). Annotated image saved to: {out_path}"
    except ImportError:
        return "Error: opencv-python (cv2) not installed."
    except Exception as e:
        return f"Face detection error: {e}"
