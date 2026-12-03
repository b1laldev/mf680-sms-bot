"""python-libusb1 (``usb1``) ba'zan tizimdagi libusb-1.0 kutubxonasini o'zi
topa olmaydi (Homebrew/MacPorts o'rnatilmagan bo'lsa). ``libusb`` pip paketi
(binary bundle) orqali kelgan dylib'ni ``usb1`` qidiradigan joyga nusxalaymiz
— sudo yoki tizim package manager shart emas.
"""
import platform
import shutil
from pathlib import Path


def ensure_libusb_available() -> None:
    if platform.system() != "Darwin":
        # Linux: odatda `apt install libusb-1.0-0` bilan tizimda bor bo'ladi.
        # Windows: `pip install libusb` + usb1 o'zi topadi (boshqa yo'l).
        return

    import usb1
    from libusb._platform import DLL_PATH

    target = Path(usb1.__file__).parent / "libusb-1.0.dylib"
    if not target.exists():
        shutil.copy(DLL_PATH, target)
