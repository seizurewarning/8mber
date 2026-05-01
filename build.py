import os
import urllib.request
import zipfile
import subprocess
import shutil

FFMPEG_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
ZIP_PATH = "ffmpeg_temp.zip"
TARGET_DIR = os.path.join("data", "ffmpeg")

def download_ffmpeg():
    print(f"Downloading FFmpeg from {FFMPEG_URL}...")
    req = urllib.request.Request(FFMPEG_URL, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as response, open(ZIP_PATH, 'wb') as out_file:
        shutil.copyfileobj(response, out_file)

def extract_ffmpeg():
    print("Extracting FFmpeg binaries...")
    if not os.path.exists(TARGET_DIR):
        os.makedirs(TARGET_DIR)
        
    with zipfile.ZipFile(ZIP_PATH, 'r') as zip_ref:
        for file_info in zip_ref.infolist():
            # Look for the .exe files in the bin directory
            if "/bin/" in file_info.filename and file_info.filename.endswith(".exe"):
                filename = os.path.basename(file_info.filename)
                target_path = os.path.join(TARGET_DIR, filename)
                print(f"Extracting {filename}...")
                with zip_ref.open(file_info.filename) as source, open(target_path, 'wb') as target:
                    shutil.copyfileobj(source, target)

def build_executable():
    print("Building executable with PyInstaller...")
    subprocess.run([
        "pyinstaller", 
        "--noconsole", 
        "--onefile", 
        "--name", "8mber", 
        "--add-data", "data;data", 
        "main.py"
    ], check=True)

def cleanup_build_files():
    print("Moving executable to root...")
    if os.path.exists(os.path.join("dist", "8mber.exe")):
        # If the file already exists in root, replace it
        if os.path.exists("8mber.exe"):
            os.remove("8mber.exe")
        shutil.move(os.path.join("dist", "8mber.exe"), "8mber.exe")
    
    print("Cleaning up build files...")
    if os.path.exists("build"):
        shutil.rmtree("build")
    if os.path.exists("dist"):
        shutil.rmtree("dist")
    if os.path.exists("8mber.spec"):
        os.remove("8mber.spec")

if __name__ == "__main__":
    try:
        download_ffmpeg()
        extract_ffmpeg()
        build_executable()
        cleanup_build_files()
        print("\nBuild complete! The executable '8mber.exe' is located in the root folder.")
    except Exception as e:
        print(f"An error occurred during the build process: {e}")
    finally:
        if os.path.exists(ZIP_PATH):
            os.remove(ZIP_PATH)
            print("Cleaned up temporary zip file.")
