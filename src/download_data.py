import os
import sys
import requests
from pathlib import Path

# Add src to python path if run directly
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.config import RAW_EXCEL_PATH, RAW_CSV_PATH, DATA_URL

# Direct raw CSV download URL mirror (reliable, fast)
CSV_MIRROR_URL = "https://raw.githubusercontent.com/MathieuLoutre/online-retail-dataset/master/online-retail-dataset.csv"

def download_file(url: str, dest_path: Path):
    """Downloads a file from a URL to the destination path with progress reporting."""
    print(f"Starting download from: {url}")
    print(f"Saving to: {dest_path}")
    
    # Create parent directories
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    
    headers = {'User-Agent': 'Mozilla/5.0'}
    response = requests.get(url, stream=True, headers=headers, timeout=60)
    response.raise_for_status()
    
    total_size = int(response.headers.get('content-length', 0))
    block_size = 1024 * 1024  # 1MB
    downloaded = 0
    
    with open(dest_path, 'wb') as f:
        for chunk in response.iter_content(chunk_size=block_size):
            if chunk:
                f.write(chunk)
                downloaded += len(chunk)
                if total_size > 0:
                    percent = (downloaded / total_size) * 100
                    print(f"Downloaded {downloaded / (1024*1024):.2f}MB / {total_size / (1024*1024):.2f}MB ({percent:.1f}%)")
                else:
                    print(f"Downloaded {downloaded / (1024*1024):.2f}MB")
                    
    print("Download completed successfully!")

def main():
    """Main execution block to check cache and download the dataset."""
    # Check if raw files already exist
    if RAW_EXCEL_PATH.exists():
        print(f"Raw Excel dataset already exists at {RAW_EXCEL_PATH}. Skipping download.")
        return
    if RAW_CSV_PATH.exists():
        print(f"Raw CSV dataset already exists at {RAW_CSV_PATH}. Skipping download.")
        return
        
    # Attempt Excel download from UCI
    try:
        print("Attempting to download Excel dataset from UCI repository...")
        download_file(DATA_URL, RAW_EXCEL_PATH)
        return
    except Exception as e:
        print(f"Excel download failed or timed out: {e}")
        print("Falling back to downloading CSV version from Github mirror...")
        
    # Attempt CSV download from mirror
    try:
        download_file(CSV_MIRROR_URL, RAW_CSV_PATH)
    except Exception as e:
        print(f"CSV download failed: {e}")
        print("CRITICAL: Failed to download dataset. Please verify network settings.")
        sys.exit(1)

if __name__ == "__main__":
    main()
