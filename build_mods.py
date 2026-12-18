import os
import pathlib
import subprocess

TARGETS = [
    {
        "target": "1.19.4",
        "mc": "1.19.4",
        "yarn": "1.19.4+build.2",
        "loader": "0.14.24",
        "api": "0.87.2+1.19.4",
        "java": "17",
        "loom": "1.7.4",
        "mc_dep": "~1.19.4",
        "java_home_env": "JAVA_HOME_17_X64",
    },
    {
        "target": "1.21.11",
        "mc": "1.21.4",
        "yarn": "1.21.4+build.8",
        "loader": "0.16.10",
        "api": "0.119.2+1.21.4",
        "java": "21",
        "loom": "1.9.2",
        "mc_dep": ">=1.21 <1.22",
        "java_home_env": "JAVA_HOME_21_X64",
    },
]

for cfg in TARGETS:
    target = cfg["target"]
    print(f"\n[STB] ===== Building {target} (MC {cfg['mc']}, Loom {cfg['loom']}) =====")

    env = os.environ.copy()
    java_home = os.environ.get(cfg["java_home_env"])
    if java_home:
        env["JAVA_HOME"] = java_home
        env["PATH"] = os.path.join(java_home, "bin") + os.pathsep + env.get("PATH", "")
        print(f"[STB] Using JAVA_HOME={java_home}")
    else:
        print(f"[STB] WARNING: {cfg['java_home_env']} not set, using default Java")

    root = pathlib.Path(f"mod_{target}")
    src = root / "src/main/java/ru/stb/client"
    res = root / "src/main/resources"
    src.mkdir(parents=True, exist_ok=True)
    res.mkdir(parents=True, exist_ok=True)

    (root / "settings.gradle").write_text(f"""pluginManagement {{
    repositories {{
        maven {{ url = 'https://maven.fabricmc.net/' }}
        gradlePluginPortal()
    }}
}}
rootProject.name = 'stb-client-{target}'
""", encoding="utf-8")

    (root / "gradle.properties").write_text(
        "org.gradle.jvmargs=-Xmx2G\norg.gradle.daemon=false\n", encoding="utf-8"
    )

    (root / "build.gradle").write_text(f"""plugins {{
    id 'fabric-loom' version '{cfg["loom"]}'
    id 'maven-publish'
}}
version = '1.0.0'
group = 'ru.stb'
base {{ archivesName = 'stb-client-{target}' }}
repositories {{
    mavenCentral()
    maven {{ url = 'https://maven.fabricmc.net/' }}
}}
dependencies {{
    minecraft "com.mojang:minecraft:{cfg["mc"]}"
    mappings "net.fabricmc:yarn:{cfg["yarn"]}:v2"
    modImplementation "net.fabricmc:fabric-loader:{cfg["loader"]}"
    modImplementation "net.fabricmc.fabric-api:fabric-api:{cfg["api"]}"
}}
java {{
    sourceCompatibility = JavaVersion.VERSION_{cfg["java"]}
    targetCompatibility = JavaVersion.VERSION_{cfg["java"]}
}}
""", encoding="utf-8")

    (res / "fabric.mod.json").write_text(f"""{{
  "schemaVersion": 1,
  "id": "stbclient",
  "version": "1.0.0",
  "name": "STB Client",
  "environment": "client",
  "entrypoints": {{ "client": ["ru.stb.client.StbClientMod"] }},
  "depends": {{
    "fabricloader": ">={cfg["loader"]}",
    "minecraft": "{cfg["mc_dep"]}",
    "fabric-api": "*"
  }}
}}""", encoding="utf-8")

    # ... (Java-исходники StbClientMod.java, StbConfig.java, CombatManager.java, StbMenuScreen.java — без изменений)
print(f"[STB] Running gradle build for {target}...")
res = subprocess.run(
    "gradle build --stacktrace --no-daemon",
    shell=True,
    cwd=root,
    env=env,
    capture_output=True,
    text=True,
)
if res.stdout:
    print(res.stdout[-6000:])
if res.stderr:
    print(res.stderr[-3000:])

if res.returncode != 0:
    raise SystemExit(f"[STB] Gradle failed for {target} with code {res.returncode}")

copied = False
libs_dir = root / "build/libs"
if libs_dir.exists():
    for jar in libs_dir.glob("*.jar"):
        if "sources" not in jar.name:
            pathlib.Path(f"stb-client-{target}.jar").write_bytes(jar.read_bytes())
            print(f"[STB] Saved stb-client-{target}.jar ({jar.stat().st_size} bytes)")
            copied = True
            break
if not copied:
    raise SystemExit(f"[STB] No jar produced for {target}")
