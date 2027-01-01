import json, traceback
from pathlib import Path

PLUGINS_DIR_NAME = "astral_plugins"
def plugins_dir(): return Path.home()/".minecraft"/PLUGINS_DIR_NAME

def scan_plugins():
    d = plugins_dir(); d.mkdir(parents=True, exist_ok=True); res = []
    for p in sorted(d.iterdir()):
        if p.suffix.lower() == ".py": res.append({"path":p,"kind":"python","name":p.stem,"enabled":True,"meta":{},"error":None})
        elif p.suffix.lower() == ".json": res.append({"path":p,"kind":"json","name":p.stem,"enabled":True,"meta":{},"error":None})
    return res

class PluginAPI:
    def __init__(self, app, name): self.app=app; self.plugin_name=name; self.mods=[]; self.jvm_args=[]; self.bg_color=None; self.log=[]
    def set_bg_color(self, c): self.bg_color=c
    def add_mod(self, s, v=None): self.mods.append((s,v))
    def add_jvm_arg(self, a): self.jvm_args.append(str(a))
    def print(self, *a): self.log.append(" ".join(str(x) for x in a))

def load_plugin(e, app):
    e["meta"]={}; e["enabled"]=True; e["error"]=None
    if e["kind"]=="json":
        try:
            d = json.loads(e["path"].read_text(encoding="utf-8")); e["meta"]=d; e["name"]=d.get("name",e["name"]); e["enabled"]=bool(d.get("enabled",True))
        except Exception as ex: e["error"]=f"JSON: {ex}"
        return e
    try:
        src = e["path"].read_text(encoding="utf-8"); ns = {"__name__":e["name"],"__file__":str(e["path"])}
        exec(compile(src,str(e["path"]),"exec"), ns); m = ns.get("PLUGIN",{}); e["meta"]=m; e["name"]=m.get("name",e["name"]); e["enabled"]=bool(m.get("enabled",True)); e["ns"]=ns
    except Exception as ex: e["error"]=f"PY: {ex}"; e["trace"]=traceback.format_exc()
    return e

def call_hooks(entries, hook, app, *args):
    out=[]
    for e in entries:
        if not e.get("enabled") or e.get("error"): continue
        fn = e.get("ns",{}).get(hook)
        if callable(fn):
            api = PluginAPI(app, e["name"])
            try: fn(api, *args); out.append((e["name"],api,None))
            except Exception as ex: out.append((e["name"],api,f"{ex}"))
    return out
