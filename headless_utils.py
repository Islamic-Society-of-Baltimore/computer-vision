"""
Headless mode utilities for Computer Vision V5
Handles GUI operations when running in headless mode (e.g., as a service)
"""

import cv2
import logging
import os
import numpy as np
from typing import Optional, Any

# Global headless mode flag - set from config
HEADLESS_MODE = False

def set_headless_mode(headless: bool):
    """Set the global headless mode flag"""
    global HEADLESS_MODE
    HEADLESS_MODE = headless
    if headless:
        logging.info("Running in HEADLESS mode - GUI operations disabled")
    else:
        logging.info("Running in INTERACTIVE mode - GUI operations enabled")

def is_headless():
    """Check if running in headless mode"""
    return HEADLESS_MODE

def imshow(window_name: str, image: np.ndarray) -> bool:
    """
    Safe wrapper for cv2.imshow that handles headless mode
    Returns: True if image was displayed, False if in headless mode
    """
    if not HEADLESS_MODE:
        cv2.imshow(window_name, image)
        return True
    else:
        logging.debug(f"Skipped imshow for window '{window_name}' (headless mode)")
        return False

def namedWindow(window_name: str, flags: int = cv2.WINDOW_AUTOSIZE) -> bool:
    """
    Safe wrapper for cv2.namedWindow that handles headless mode
    Returns: True if window was created, False if in headless mode
    """
    if not HEADLESS_MODE:
        cv2.namedWindow(window_name, flags)
        return True
    else:
        logging.debug(f"Skipped namedWindow '{window_name}' (headless mode)")
        return False

def resizeWindow(window_name: str, width: int, height: int) -> bool:
    """
    Safe wrapper for cv2.resizeWindow that handles headless mode
    Returns: True if window was resized, False if in headless mode
    """
    if not HEADLESS_MODE:
        cv2.resizeWindow(window_name, width, height)
        return True
    else:
        logging.debug(f"Skipped resizeWindow '{window_name}' (headless mode)")
        return False

def setMouseCallback(window_name: str, callback: Any) -> bool:
    """
    Safe wrapper for cv2.setMouseCallback that handles headless mode
    Returns: True if callback was set, False if in headless mode
    """
    if not HEADLESS_MODE:
        cv2.setMouseCallback(window_name, callback)
        return True
    else:
        logging.debug(f"Skipped setMouseCallback for '{window_name}' (headless mode)")
        return False

def waitKey(delay: int = 0) -> int:
    """
    Safe wrapper for cv2.waitKey that handles headless mode
    Returns: Key code if pressed, -1 if in headless mode
    """
    if not HEADLESS_MODE:
        return cv2.waitKey(delay)
    else:
        # In headless mode, simulate no key press
        return -1

def destroyWindow(window_name: str) -> bool:
    """
    Safe wrapper for cv2.destroyWindow that handles headless mode
    Returns: True if window was destroyed, False if in headless mode
    """
    if not HEADLESS_MODE:
        cv2.destroyWindow(window_name)
        return True
    else:
        logging.debug(f"Skipped destroyWindow '{window_name}' (headless mode)")
        return False

def destroyAllWindows() -> bool:
    """
    Safe wrapper for cv2.destroyAllWindows that handles headless mode
    Returns: True if windows were destroyed, False if in headless mode
    """
    if not HEADLESS_MODE:
        cv2.destroyAllWindows()
        return True
    else:
        logging.debug("Skipped destroyAllWindows (headless mode)")
        return False

# Utility function to save frames in headless mode for debugging
def save_debug_frame(frame: np.ndarray, filename: str, directory: str = "debug_frames"):
    """
    Save a frame to disk for debugging in headless mode
    """
    if HEADLESS_MODE:
        os.makedirs(directory, exist_ok=True)
        filepath = os.path.join(directory, filename)
        cv2.imwrite(filepath, frame)
        logging.debug(f"Saved debug frame to {filepath}")

# Check if we're running in a service context
def detect_service_context():
    """
    Try to detect if we're running as a Windows service
    """
    # Check for common service indicators
    if os.environ.get('SESSIONNAME') == '':
        return True
    if not os.environ.get('SESSIONNAME'):
        return True
    if os.environ.get('USERNAME') == 'SYSTEM':
        return True
    return False