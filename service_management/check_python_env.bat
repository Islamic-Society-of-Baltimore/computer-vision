@echo off
echo ===== Python Environment Check =====
echo.

cd /d "C:\Users\samad\OneDrive\Documents\Computer Vision V5\computer-vision"

echo 1. Python version:
python --version
echo.

echo 2. Python location:
where python
echo.

echo 3. Checking critical modules:
python -c "import sys; print('Python path:', sys.executable)"
python -c "import psutil; print('psutil:', psutil.__version__)"
python -c "import yaml; print('yaml: OK')"
python -c "from google.cloud import bigquery; print('bigquery: OK')"
python -c "import cv2; print('opencv:', cv2.__version__)"
echo.

echo 4. Testing watchdog imports:
python -c "from watchdog import *; print('All watchdog imports successful')"
echo.

echo 5. Testing main.py imports (first 50 lines):
python -c "exec(open('main.py').read().split('if __name__')[0]); print('Main.py imports successful')"

pause