import cv2
from pyzbar import pyzbar
from pyzbar.pyzbar import ZBarSymbol

# Only look for the barcode types used on store products (no QR codes)
PRODUCT_TYPES = [ZBarSymbol.EAN13, ZBarSymbol.EAN8, ZBarSymbol.UPCA, ZBarSymbol.UPCE]


def find_barcodes(frame):
    """Return a list of (code, (x, y, w, h)) for every barcode in a frame."""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)   # decoding works better in grayscale
    results = []
    for barcode in pyzbar.decode(gray, symbols=PRODUCT_TYPES):
        code = barcode.data.decode("ascii")          # bytes -> string, e.g. "012000161155"
        r = barcode.rect
        results.append((code, (r.left, r.top, r.width, r.height)))
    return results


# This part only runs with "python scanner.py", not when another file imports it
if __name__ == "__main__":
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)    # higher resolution helps with small barcodes
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    last_code = None

    while True:
        ok, frame = cap.read()
        if not ok:
            break

        for code, (x, y, w, h) in find_barcodes(frame):
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 200, 0), 3)
            cv2.putText(frame, code, (x, max(25, y - 10)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 200, 0), 2)
            if code != last_code:            # print each new barcode only once
                print("Scanned:", code)
                last_code = code

        cv2.imshow("Scanner test - press q to quit", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()