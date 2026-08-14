import sys
from pathlib import Path

import qrcode


def main():
    default_url = "http://127.0.0.1:8010/z2.html"
    url = sys.argv[1] if len(sys.argv) > 1 else default_url
    qr = qrcode.QRCode(box_size=12, border=4)
    qr.add_data(url)
    qr.make(fit=True)
    image = qr.make_image(fill_color="#140b2d", back_color="#ffffff")
    output = Path(__file__).resolve().parent / "z-app-qr.png"
    image.save(output)
    print(f"QR saved: {output}")
    print(f"URL: {url}")


if __name__ == "__main__":
    main()
