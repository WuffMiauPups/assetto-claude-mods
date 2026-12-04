"""Mess-App "Regenlog" nach apps/lua/regenlog kopieren.

  py -3.11 install_app.py --ac "E:/SteamLibrary/steamapps/common/assettocorsa"
  py -3.11 install_app.py --ac <AC> --entfernen

Die App liest nur und greift nicht in die Physik ein. Sie läuft im Hintergrund, sobald sie in Content Manager
unter Einstellungen > Custom Shaders Patch > Lua-Apps bzw. in der Apps-Leiste im Spiel aktiv ist.
"""
import argparse
import shutil
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "minimal-test" / "regenlog"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ac", required=True)
    ap.add_argument("--entfernen", action="store_true")
    a = ap.parse_args()
    dst = Path(a.ac) / "apps" / "lua" / "regenlog"
    if a.entfernen:
        if dst.is_dir():
            shutil.rmtree(dst)
            print(f"entfernt: {dst}")
        else:
            print(f"nicht vorhanden: {dst}")
        return
    if not (Path(a.ac) / "apps" / "lua").is_dir():
        raise SystemExit(f"{a.ac}: apps/lua nicht gefunden, ist das der Spielordner?")
    dst.mkdir(parents=True, exist_ok=True)
    for f in SRC.iterdir():
        if f.is_file():
            shutil.copy(f, dst / f.name)
    print(f"installiert nach {dst}")


if __name__ == "__main__":
    main()
