import os
import urllib.request
import zipfile
import subprocess
import shutil

FFMPEG_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
ZIP_PATH = "ffmpeg_temp.zip"
TARGET_DIR = os.path.join("data", "ffmpeg")
FFMPEG_BINARIES = ["ffmpeg", "ffplay", "ffprobe"]
REQUIREMENTS_PATH = "requirements.txt"

def ffmpeg_binaries_exist():
    exe_suffix = ".exe" if os.name == "nt" else ""
    return all(
        os.path.isfile(os.path.join(TARGET_DIR, binary + exe_suffix))
        for binary in FFMPEG_BINARIES
    )

def download_ffmpeg():
    if ffmpeg_binaries_exist():
        print("FFmpeg binaries already exist; skipping download.")
        return False

    print(f"Downloading FFmpeg from {FFMPEG_URL}...")
    req = urllib.request.Request(FFMPEG_URL, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as response, open(ZIP_PATH, 'wb') as out_file:
        shutil.copyfileobj(response, out_file)
    return True

def extract_ffmpeg():
    if ffmpeg_binaries_exist():
        print("FFmpeg binaries already exist; skipping extraction.")
        return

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

def copy_system_ffmpeg_binaries():
    if ffmpeg_binaries_exist():
        print("Native FFmpeg binaries already exist; skipping copy.")
        return

    os.makedirs(TARGET_DIR, exist_ok=True)
    for binary in FFMPEG_BINARIES:
        source_path = shutil.which(binary)
        if not source_path:
            raise RuntimeError(f"'{binary}' was not found on PATH. Install FFmpeg before building on this platform.")

        target_path = os.path.join(TARGET_DIR, binary)
        print(f"Copying {binary} from {source_path}...")
        shutil.copy2(source_path, target_path)
        os.chmod(target_path, os.stat(target_path).st_mode | 0o755)

def prepare_ffmpeg_binaries():
    if os.name == "nt":
        downloaded_ffmpeg = download_ffmpeg()
        if downloaded_ffmpeg:
            extract_ffmpeg()
        return

    copy_system_ffmpeg_binaries()

def get_pyinstaller_command():
    if shutil.which("uvx"):
        cmd = ["uvx"]
        if os.path.exists(REQUIREMENTS_PATH):
            cmd.extend(["--with-requirements", REQUIREMENTS_PATH])
        cmd.append("pyinstaller")
        return cmd
    return ["pyinstaller"]

def build_executable():
    pyinstaller_cmd = get_pyinstaller_command()
    print(f"Building executable with {' '.join(pyinstaller_cmd)}...")
    subprocess.run(pyinstaller_cmd + [
        "--noconsole", 
        "--onefile", 
        "--name", "8mber", 
        "--add-data=data:data",
        "main.py"
    ], check=True)

def cleanup_build_files():
    print("Moving executable to root...")
    executable_name = "8mber.exe" if os.name == "nt" else "8mber"
    dist_executable = os.path.join("dist", executable_name)
    if os.path.exists(dist_executable):
        # If the file already exists in root, replace it
        if os.path.exists(executable_name):
            os.remove(executable_name)
        shutil.move(dist_executable, executable_name)
    
    print("Cleaning up build files...")
    if os.path.exists("build"):
        shutil.rmtree("build")
    if os.path.exists("dist"):
        shutil.rmtree("dist")
    if os.path.exists("8mber.spec"):
        os.remove("8mber.spec")

if __name__ == "__main__":
    try:
        prepare_ffmpeg_binaries()
        build_executable()
        cleanup_build_files()
        executable_name = "8mber.exe" if os.name == "nt" else "8mber"
        print(f"\nBuild complete! The executable '{executable_name}' is located in the root folder.")
    except Exception as e:
        print(f"An error occurred during the build process: {e}")
    finally:
        if os.path.exists(ZIP_PATH):
            os.remove(ZIP_PATH)
            print("Cleaned up temporary zip file.")
