import subprocess, sys
from pathlib import Path
from PIL import Image

if Path("logo.png").exists():
    Image.open("logo.png").convert("RGBA").save("icon.ico", sizes=[(256,256),(128,128),(64,64),(48,48),(32,32),(16,16)])

subprocess.run([
    sys.executable, "-m", "PyInstaller",
    "--noconfirm", "--clean", "--onefile", "--windowed",
    "--icon=icon.ico", "--add-data", "logo.png;.",
    "--hidden-import", "PIL", "--hidden-import", "PIL.ImageTk",
    "--name", "Astral-l-Setup", "installer.py"
], check=True)
print("[Astral] Built Astral-l-Setup.exe")
