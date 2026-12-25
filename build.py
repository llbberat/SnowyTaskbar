"""Tek komut: python build.py  ->  Output/KardanAdam_Kurulum.exe"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAME = "KardanAdam"
VERSION = "1.0.0"

ISS = r'''
[Setup]
AppName=Kardan Adam
AppVersion=__VERSION__
AppPublisher=Berat
DefaultDirName={localappdata}\Programs\KardanAdam
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
AppMutex=TaskbarSnowman
SetupIconFile=logo.ico
UninstallDisplayIcon={app}\KardanAdam.exe
OutputDir=Output
OutputBaseFilename=KardanAdam_Kurulum
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "Masaüstüne kısayol oluştur"
Name: "startup"; Description: "Windows açılışında otomatik başlat"

[Files]
Source: "dist\KardanAdam\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Kardan Adam"; Filename: "{app}\KardanAdam.exe"
Name: "{autodesktop}\Kardan Adam"; Filename: "{app}\KardanAdam.exe"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "TaskbarSnowman"; ValueType: none; Flags: dontcreatekey uninsdeletevalue

Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "TaskbarSnowman"; ValueType: string; ValueData: """{app}\KardanAdam.exe"""; Flags: uninsdeletevalue; Tasks: startup

[Run]
Filename: "{app}\KardanAdam.exe"; Description: "Kardan Adam'ı başlat"; Flags: nowait postinstall skipifsilent
'''


def find_inno():
    bases = [os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"),
             os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs")]
    for base in filter(None, bases):
        for version in ("Inno Setup 6", "Inno Setup 7"):
            path = Path(base) / version / "ISCC.exe"
            if path.exists():
                return str(path)
    return shutil.which("ISCC")


def run(*args):
    subprocess.run([str(a) for a in args], cwd=ROOT, check=True)


def main():
    missing = [f for f in ("kardan.py", "tema.py", "noel.py", "logo.png")
               if not (ROOT / f).exists()]
    if missing:
        sys.exit("Bu klasörde eksik dosya var: " + ", ".join(missing))

    run(sys.executable, "-m", "pip", "install", "PySide6", "pyinstaller", "pillow")
    from PIL import Image  # logo.png'den Windows simgesi üretilir
    Image.open(ROOT / "logo.png").save(
        ROOT / "logo.ico", sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
    run(sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
        "--onedir", "--noconsole", "--name", NAME, "--icon", "logo.ico", "tema.py")

    iscc = find_inno()
    if not iscc:
        sys.exit("\nExe hazır: dist\\KardanAdam\\KardanAdam.exe\n"
                 "Kurulum dosyası için Inno Setup gerekli:\n"
                 "  winget install JRSoftware.InnoSetup\n"
                 "Kurduktan sonra bu betiği tekrar çalıştırın.")

    (ROOT / "kurulum.iss").write_text(
        ISS.replace("__VERSION__", VERSION), encoding="utf-8-sig")
    run(iscc, "kurulum.iss")
    print("\nHazır:", ROOT / "Output" / "KardanAdam_Kurulum.exe")


if __name__ == "__main__":
    main()
