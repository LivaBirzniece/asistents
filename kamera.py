import cv2
import platform
from PIL import Image, ImageTk
from config import *

kamera = None
net = None


def inicializetKameru():
    global kamera, net

    net = cv2.dnn.readNetFromCaffe(   #ir OpenCV funkcija, kas ielādē iepriekš apmācītu neironu tīkla modeli Caffe formātā.
        str(BASE_DIR / "deploy.prototxt"),
        str(BASE_DIR / "mobilenet_iter_73000.caffemodel")
    )

    if platform.system() == "Windows":
        kamera = cv2.VideoCapture(
            CAMERA_INDEX, cv2.CAP_DSHOW
        )
    else:
        kamera = cv2.VideoCapture(CAMERA_INDEX)

    kamera.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
    kamera.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)

    if kamera.isOpened():
        print("Kamera veiksmigi atverta")
    else:
        print("Neizdevas atvert kameru")
# Kamera - cilvēka klātbūtnes noteikšana
def noteiktKlatbutni(kamerasAttels, kamerasStatuss):

    if kamera is None or not kamera.isOpened():
        print("Kamera nav atverta")
        return None

    ret, attels = kamera.read()

    if not ret:
        print("Neizdevas nolasit attelu")
        return None

    augstums, platums = attels.shape[:2]

    blob = cv2.dnn.blobFromImage(   #blob ir neironu tiklam sagatvots attels daudzdimensiju skaitlu masiva forma
        attels,
        0.007843,
        (300, 300),
        (127.5, 127.5, 127.5)
    )

    net.setInput(blob)
    detections = net.forward()

    cilveks = False

    for i in range(detections.shape[2]):

        confidence = detections[0, 0, i, 2]
        klase = int(detections[0, 0, i, 1])

        if klase == 15 and confidence >= CONFIDENCE:

            cilveks = True

            x1 = int(detections[0, 0, i, 3] * platums)
            y1 = int(detections[0, 0, i, 4] * augstums)
            x2 = int(detections[0, 0, i, 5] * platums)
            y2 = int(detections[0, 0, i, 6] * augstums)

            cv2.rectangle(
                attels,
                (x1, y1),
                (x2, y2),
                (0, 255, 0),
                2
            )

            cv2.putText(
                attels,
                f"Person: {confidence * 100:.1f}%",
                (x1, max(y1 - 10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

    # Kameras attēla attēlošana GUI
    rgbAttels = cv2.cvtColor(
        attels, cv2.COLOR_BGR2RGB
    )

    bilde = Image.fromarray(rgbAttels)
    bilde = bilde.resize((640, 480))

    foto = ImageTk.PhotoImage(bilde)

    kamerasAttels.config(image=foto, text="")
    kamerasAttels.image = foto

    # Kameras statuss
    if cilveks:
        kamerasStatuss.config(
            text="Cilvēks konstatēts",
            fg="#4ade80"
        )
    else:
        kamerasStatuss.config(
            text="Cilvēks nav konstatēts",
            fg="#f87171"
        )

    print("Kameras rezultats:", cilveks)

    return cilveks
def aizvertKameru():
    global kamera

    if kamera is not None:
        kamera.release()
        kamera = None

    cv2.destroyAllWindows()