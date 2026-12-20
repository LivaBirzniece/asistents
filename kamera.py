import cv2
import platform
from PIL import Image, ImageTk
from config import *

kamera = None
net = None


def inicializetKameru():
    global kamera, net
    # Ielādē iepriekš apmācītu MobileNet-SSD modeli.
    # Failā .prototxt glabājas tīkla struktūra, bet failā .caffemodel – apmācībā iegūtie svari.
    try:
        net = cv2.dnn.readNetFromCaffe(
            str(BASE_DIR / "deploy.prototxt"),
            str(BASE_DIR / "mobilenet_iter_73000.caffemodel")
        )
    except (cv2.error, OSError) as kluda:
        net = None
        print("Neizdevās ielādēt kameras modeli:", kluda)
        return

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
# Cilvēka klātbūtnes noteikšana kameras attēlā
def noteiktKlatbutni(kamerasAttels, kamerasStatuss):

    if net is None or kamera is None or not kamera.isOpened():
        kamerasAttels.config(image="", text="Modelis nav pieejams" if net is None else "Kamera nav pieejama")
        kamerasStatuss.config(text="Nav datu")
        return None

    ret, attels = kamera.read()

    if not ret:
        print("Neizdevas nolasit attelu")
        return None

    # Iegūst attēla augstumu un platumu pikseļos.
    augstums, platums = attels.shape[:2]


    # Sagatavo attēlu neironu tīklam kā daudzdimensiju skaitļu masīvu.
    # Maina attēla izmēru uz 300 × 300 pikseļiem un normalizē pikseļu vērtības.
    blob = cv2.dnn.blobFromImage(
        attels,
        0.007843,
        (300, 300),
        (127.5, 127.5, 127.5)
    )

    # Apstrādāto attēlu nodod neironu tīklam.
    net.setInput(blob)
    # Veic objektu atpazīšanu un iegūst rezultātus.
    detections = net.forward()


    # Sākotnēji pieņem, ka cilvēks nav konstatēts.
    cilveks = False

    # Pārbauda katru modeļa atrasto objektu.
    for i in range(detections.shape[2]):

        # Objekta atpazīšanas ticamība
        confidence = detections[0, 0, i, 2]
        # Atpazītā objekta klases numurs
        klase = int(detections[0, 0, i, 1])


        # Šajā MobileNet-SSD modelī klasei “cilvēks” atbilst numurs 15.
        # Pārbauda, vai atpazīšanas ticamība sasniedz noteikto slieksni.
        if klase == 15 and confidence >= CONFIDENCE:

            cilveks = True

            # Relatīvās koordinātas pārrēķina attēla pikseļos.
            x1 = int(detections[0, 0, i, 3] * platums)
            y1 = int(detections[0, 0, i, 4] * augstums)
            x2 = int(detections[0, 0, i, 5] * platums)
            y2 = int(detections[0, 0, i, 6] * augstums)

            # Ap atpazīto cilvēku uzzīmē zaļu taisnstūri.
            cv2.rectangle(
                attels,
                (x1, y1),
                (x2, y2),
                (0, 255, 0),
                2
            )
            # Cilvēka atpazīšanas ticamību parāda procentos.
            cv2.putText(
                attels,
                f"Person: {confidence * 100:.1f}%",
                (x1, max(y1 - 10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

    if SHOW_CAMERA:
        # Kameras attēls grafiskajā saskarnē
        # OpenCV izmantoto BGR krāsu secību maina uz RGB.
        rgbAttels = cv2.cvtColor(
            attels, cv2.COLOR_BGR2RGB
        )

        bilde = Image.fromarray(rgbAttels)
        bilde = bilde.resize((640, 480))

        foto = ImageTk.PhotoImage(bilde)

        kamerasAttels.config(image=foto, text="")
        # Saglabā atsauci, lai pēc funkcijas beigām attēls nepazustu no loga.
        kamerasAttels.image = foto
    else:
        kamerasAttels.config(image="", text="Kameras attēls paslēpts")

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