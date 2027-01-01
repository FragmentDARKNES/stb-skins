import os, shutil, subprocess, sys, textwrap, zipfile
from pathlib import Path
from PIL import Image

PARTS = ["part1.py","part2.py","part3.py","part4.py","part5.py","part6.py"]
src_text = ""
for f in PARTS:
    p = Path(f)
    if not p.exists(): raise SystemExit(f"Нет {f}")
    src_text += p.read_text(encoding="utf-8") + "\n"

if not Path("logo.png").exists() and Path("62376f0a1a5cd5be.png").exists():
    shutil.copy("62376f0a1a5cd5be.png", "logo.png")

Path("launcher.py").write_text(src_text + '\nif __name__ == "__main__":\n    App().mainloop()\n', encoding="utf-8")
chk = subprocess.run([sys.executable, "-m", "py_compile", "launcher.py"], capture_output=True, text=True)
if chk.returncode != 0:
    print(chk.stderr); raise SystemExit(1)

if Path("logo.png").exists():
    im = Image.open("logo.png").convert("RGBA")
    im.save("icon.ico", sizes=[(256,256),(128,128),(64,64),(48,48),(32,32),(16,16)])
else:
    Image.new("RGBA",(64,64),(179,136,255,255)).save("icon.ico", sizes=[(64,64),(32,32),(16,16)])

res = subprocess.run([
    sys.executable, "-m", "PyInstaller",
    "--noconfirm", "--clean", "--onedir", "--noconsole",
    "--icon=icon.ico", "--add-data", "logo.png;.", "--add-data", "icon.ico;.",
    "--collect-all", "customtkinter", "--collect-all", "minecraft_launcher_lib", "--collect-all", "PIL",
    "--hidden-import", "darkdetect", "--hidden-import", "packaging",
    "--name", "Astral-l", "launcher.py"
])
if res.returncode != 0: raise SystemExit("PyInstaller failed")

dist = Path("dist/Astral-l")
zip_path = Path("Astral-l.zip")
if zip_path.exists(): zip_path.unlink()
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    for root, dirs, files in os.walk(dist):
        for f in files:
            p = Path(root)/f; z.write(p, p.relative_to(dist))
print("[Astral] Packed Astral-l.zip")
