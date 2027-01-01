OPT_MODS = ["sodium","lithium","entityculling","immediatelyfast","ferrite-core","modernfix","fabric-api"]
def install_optimizations(real_ver, mdir, dl_mod, cb=None):
    installed = []
    for slug in OPT_MODS:
        try:
            if cb: cb(f"Качаю {slug}...")
            dl_mod(slug, real_ver, mdir); installed.append(slug)
        except Exception: pass
    return installed
