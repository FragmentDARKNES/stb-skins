import pathlib, subprocess, shutil

build_ver = "1.19.4"
yarn_ver = "1.19.4+build.2"
loader_ver = "0.14.24"
api_ver = "0.87.2+1.19.4"
loom_ver = "1.2-SNAPSHOT"

root = pathlib.Path("mod_1.19.4")
src = root / "src/main/java/ru/stb/client"
mix = src / "mixin"
res = root / "src/main/resources"
for d in (src, mix, res):
    d.mkdir(parents=True, exist_ok=True)

base = pathlib.Path("mod_src")
files = [
    "StbClientMod.java", "StbConfig.java", "CombatManager.java",
    "MovementManager.java", "VisualManager.java", "StbMenuScreen.java",
    "mixin/BlockRenderManagerMixin.java", "mixin/HeldItemRendererMixin.java",
    "fabric.mod.json", "stbclient.mixins.json"
]
for rel in files:
    p = base / rel
    if not p.exists():
        raise SystemExit(f"Нет файла {p}")
    text = p.read_text(encoding="utf-8")
    if rel.endswith(".java") and not text.strip().endswith("}"):
        raise SystemExit(f"Файл {p} обрезан (нет }} в конце)")
    dest = (src / rel) if rel.endswith(".java") else (res / pathlib.Path(rel).name)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8")

(root / "settings.gradle").write_text("""pluginManagement {
    repositories {
        maven { url = 'https://maven.fabricmc.net/' }
        gradlePluginPortal()
    }
}
rootProject.name = 'stb-client-1.19.4'
""", encoding="utf-8")

(root / "gradle.properties").write_text("org.gradle.jvmargs=-Xmx2G\norg.gradle.daemon=false\n", encoding="utf-8")

(root / "build.gradle").write_text(f"""plugins {{
    id 'fabric-loom' version '{loom_ver}'
    id 'maven-publish'
}}
version = '1.0.0'
group = 'ru.stb'
repositories {{
    mavenCentral()
    maven {{ url = 'https://maven.fabricmc.net/' }}
}}
dependencies {{
    minecraft "com.mojang:minecraft:{build_ver}"
    mappings "net.fabricmc:yarn:{yarn_ver}:v2"
    modImplementation "net.fabricmc:fabric-loader:{loader_ver}"
    modImplementation "net.fabricmc.fabric-api:fabric-api:{api_ver}"
}}
java {{
    sourceCompatibility = JavaVersion.VERSION_17
    targetCompatibility = JavaVersion.VERSION_17
}}
""", encoding="utf-8")

gradle_cmd = shutil.which("gradle") or "gradle"
print(f"[STB] Using gradle: {gradle_cmd}")
res_run = subprocess.run(f'"{gradle_cmd}" build --no-daemon', shell=True, cwd=root, capture_output=True, text=True)
out = (res_run.stdout or "") + "\n" + (res_run.stderr or "")
lines = out.splitlines()

errs = []
for i, l in enumerate(lines):
    if "error:" in l.lower() or "Compilation failed" in l:
        errs.append("\n".join(lines[max(0, i - 2):i + 6]))

if res_run.returncode != 0:
    print("\n".join(lines[:80]))
    print("=== ERRORS ===")
    print("\n---\n".join(errs) if errs else "\n".join(lines[-80:]))
    raise SystemExit(f"[STB] Gradle failed: {res_run.returncode}")

for jar in (root / "build/libs").glob("*.jar"):
    if "sources" not in jar.name:
        pathlib.Path("stb-client-1.19.4.jar").write_bytes(jar.read_bytes())
        print("[STB] Saved stb-client-1.19.4.jar")
        break
