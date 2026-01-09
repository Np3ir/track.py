import time
import sys
import os

# Add the site-packages directory to path
sys.path.append(r"c:\Users\DJELVIGILANTE\AppData\Local\Programs\Python\Python313\Lib\site-packages")

from progress import get_progress_callback, clear_progress, add_title, remove_title

def simulate_download(filename, size, speed_delay):
    print(f"Starting download: {filename}")
    handle = get_progress_callback(True, size, filename)
    
    downloaded = 0
    chunk_size = 1024 * 1024  # 1MB chunks
    
    with handle as update:
        while downloaded < size:
            time.sleep(speed_delay)
            downloaded += chunk_size
            if downloaded > size:
                downloaded = size
            update(chunk_size)
    
    print(f"Finished download: {filename}")
    time.sleep(0.5) 

def main():
    print("Starting live progress demonstration...")
    add_title("Test Album")
    
    files = [
        ("01. Demo Song.flac", 15 * 1024 * 1024, 0.05),
        ("02. Junie Improvements.flac", 10 * 1024 * 1024, 0.08),
    ]
    
    for name, size, delay in files:
        simulate_download(name, size, delay)
        
    remove_title("Test Album")
    clear_progress()
    print("Demonstration completed.")

if __name__ == "__main__":
    main()
