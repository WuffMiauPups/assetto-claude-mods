"""App "Flugschreiber" nach apps/lua/flugschreiber kopieren.

  py -3.11 install_app.py [--ac "E:/SteamLibrary/steamapps/common/assettocorsa"]
  py -3.11 install_app.py --entfernen

Die App liest nur. Sie läuft im Hintergrund mit, sobald sie einmal in der Apps-Leiste im Spiel geöffnet wurde.
"""
import argparse
import shutil
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "app" / "flugschreiber"
AC_STANDARD = r"E:\SteamLibrary\steamapps\common\assettocorsa"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ac", default=AC_STANDARD)
    ap.add_argument("--entfernen", action="store_true")
    a = ap.parse_args()
    lua = Path(a.ac) / "apps" / "lua"
    if not lua.is_dir():
        raise SystemExit(f"{a.ac}: apps/lua nicht gefunden, ist das der Spielordner? (--ac angeben)")
    dst = lua / "flugschreiber"
    alt = lua / "regenlog"          # Vorgänger, vom Flugschreiber ersetzt
    if alt.is_dir():
        shutil.rmtree(alt)
        print(f"Vorgänger entfernt: {alt}")
    if a.entfernen:
        if dst.is_dir():
            shutil.rmtree(dst)
        print(f"entfernt: {dst}")
        return
    dst.mkdir(parents=True, exist_ok=True)
    for f in SRC.iterdir():
        if f.is_file():
            shutil.copy(f, dst / f.name)
    print(f"installiert nach {dst}")


if __name__ == "__main__":
    main()
