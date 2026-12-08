import cv2

for i in range(5):

    kamera = cv2.VideoCapture(i, cv2.CAP_DSHOW)

    if kamera.isOpened():
        ret, attels = kamera.read()

        if ret:
            print(f"Kamera {i}: DARBOJAS")
        else:
            print(f"Kamera {i}: Nav attela")
    else:
        print(f"Kamera {i}: Nav pieejama")

    kamera.release()