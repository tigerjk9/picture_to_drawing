import os
import sys
from pathlib import Path

import numpy as np
import cv2

# 이 파일이 있는 폴더. 사진을 기본으로 여기서 찾으므로 어느 폴더에서 실행해도 됩니다.
SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_IMAGE = '여행사진.jpg'  # 다른 사진은 이렇게 실행합니다: python main24-2.py 가족사진.jpg
PREVIEW_MAX_W, PREVIEW_MAX_H = 1000, 520  # 노트북 화면에도 들어가도록 미리보기 창을 이 크기 안으로 줄입니다. 저장은 원래 크기로 합니다.
# 창 제목은 영어로 둡니다. 윈도우용 OpenCV 는 한글 창 제목이 깨져 보일 수 있습니다.
WIN = "Trackbar Windows (q: quit, s: save)"


def find_image_path():
    """명령줄 첫 번째 인자(없으면 여행사진.jpg)를 찾습니다. 상대 경로는 현재 폴더, 그다음 이 파일의 폴더 순서로 찾습니다."""
    name = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(DEFAULT_IMAGE)
    candidates = [name] if name.is_absolute() else [Path.cwd() / name, SCRIPT_DIR / name]
    for path in candidates:
        if path.is_file():
            return path
    if any(path.is_dir() for path in candidates):
        print(f'폴더가 아니라 사진 파일을 지정해 주세요: {name}')
    else:
        print(f'사진 파일을 찾을 수 없습니다: {name}')
    print('사용법: python main24-2.py [사진 파일]')
    sys.exit(1)


def save_full_size(sigma_s, sigma_r):
    """원래 크기 사진을 그 값으로 그림화해 '<사진 이름>_그림_트랙바.jpg' 로 사진 옆에 저장합니다(main24-1 결과와 겹치지 않게).
    한글 경로도 되도록 imencode + tofile 을 씁니다."""
    print('원래 크기로 그림을 만드는 중…')
    drawing = cv2.stylization(full_img, sigma_s=sigma_s, sigma_r=sigma_r)
    out_path = image_path.with_name(image_path.stem + '_그림_트랙바.jpg')
    try:
        cv2.imencode('.jpg', drawing)[1].tofile(str(out_path))
    except (OSError, cv2.error) as e:
        print(f'그림을 저장하지 못했습니다: {out_path} ({e})')
        return
    print(f'그림을 저장했습니다: {out_path}')


def has_display():
    """리눅스에서 화면(DISPLAY/WAYLAND_DISPLAY)이 없으면 창을 띄우지 않습니다. 이때 창을 열면 프로그램이 강제 종료됩니다."""
    if sys.platform.startswith('linux'):
        return bool(os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY'))
    return True


def save_without_window(note):
    """창을 띄울 수 없을 때: 트랙바 기본값(100, 0.10)으로 원래 크기 그림을 한 번 만들어 저장하고 끝냅니다."""
    save_full_size(100, 0.10)
    print(note)
    sys.exit(0)


image_path = find_image_path()
ff = np.fromfile(str(image_path), np.uint8)
if ff.size == 0:
    print(f'사진 파일이 비어 있습니다: {image_path}')
    sys.exit(1)
# IMREAD_COLOR: 투명 PNG(4채널)·흑백·16비트 사진도 항상 3채널 8비트 컬러로 읽습니다.
# stylization 은 이 형식만 제대로 처리합니다(4채널을 그대로 넣으면 프로그램이 죽습니다). 휴대폰 사진의 회전 정보도 반영됩니다.
try:
    img = cv2.imdecode(ff, cv2.IMREAD_COLOR)
except cv2.error:
    img = None
if img is None:
    print(f'사진으로 읽을 수 없는 파일입니다: {image_path}')
    sys.exit(1)
full_img = img  # 저장할 때 쓰는 원래 크기 사진
scale = min(1.0, PREVIEW_MAX_W / img.shape[1], PREVIEW_MAX_H / img.shape[0])
# 줄인 사진은 윤곽선이 상대적으로 굵게 나와 저장본과 느낌이 다릅니다. sigma_s 를 같은 비율로 줄여 봐도 차이가 줄지 않아 값은 그대로 씁니다.
img = cv2.resize(img, dsize=(0, 0), fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)  # 미리보기는 줄인 사진으로 빠르게 계산합니다.

def onChange(pos):
    pass

if not has_display():
    save_without_window('화면이 없는 환경이라 창은 띄우지 않고 기본값(sigma_s=100, sigma_r=0.10)으로 그림 파일만 저장했습니다.')
try:
    cv2.namedWindow(WIN)  # 트랙 윈도우를 생성합니다.
except cv2.error:  # 창 기능이 빠진 OpenCV(opencv-python-headless)
    save_without_window('이 OpenCV 에는 창 기능이 없어 기본값(sigma_s=100, sigma_r=0.10)으로 그림 파일만 저장했습니다.')

cv2.createTrackbar("sigma_s", WIN, 1, 200, onChange) # 트랙의 최소 최대 값을 지정합니다. 트랙이 움직일때마다 동작하는 함수를 지정합니다.
cv2.createTrackbar("sigma_r", WIN, 1, 100, onChange)  # 트랙의 최소 최대 값을 지정합니다. 트랙이 움직일때마다 동작하는 함수를 지정합니다.
# 0 이면 그림이 한 가지 색으로 뭉개지고(sigma_r=0 은 한 장에 18초쯤 걸려 멈춘 것처럼 보입니다) 최솟값을 1로 둡니다.
if hasattr(cv2, 'setTrackbarMin'):
    cv2.setTrackbarMin("sigma_s", WIN, 1)
    cv2.setTrackbarMin("sigma_r", WIN, 1)

cv2.setTrackbarPos("sigma_s", WIN, 100)  # 트랙의 기본 위치 지정
cv2.setTrackbarPos("sigma_r", WIN, 10)   # 트랙의 기본 위치 지정

last_values = None   # 마지막으로 그림화한 값. 값이 바뀔 때만 다시 계산합니다.
saved_values = None  # 마지막으로 저장한 값
seen_visible = False  # 창이 보인다는 값(1)을 한 번이라도 읽었는지
while True:

    key = cv2.waitKey(100) & 0xFF  # opencv에서 킷값을 입력받습니다. 100ms동안 킷값을 기다리다가 값이 없으면 이 줄의 코드 종료 후, 다음 코드 실행. q 값이 입력되면 반복문 종료
    if key == ord('q'):
        break
    if last_values is not None:  # 창의 X 버튼으로 닫았으면 반복문 종료
        # 일부 OpenCV(GTK 등)는 이 값을 늘 -1(모름)로 돌려주므로, 1 을 본 뒤에 1 아래로 떨어질 때만 '닫힘'으로 봅니다.
        try:
            visible = cv2.getWindowProperty(WIN, cv2.WND_PROP_VISIBLE)
        except cv2.error:
            break
        if visible >= 1:
            seen_visible = True
        elif seen_visible:
            break

    try:
        sigma_s_value = max(1, cv2.getTrackbarPos("sigma_s", WIN))  # 트랙의 포지션으로 값을 받습니다.
        sigma_r_value = max(1, cv2.getTrackbarPos("sigma_r", WIN)) / 100.0  # 트랙의 포지션으로 값을 받습니다. 100을 나눠줍니다.
    except cv2.error:  # 창이 이미 닫혀 트랙을 읽을 수 없으면 반복문 종료
        break

    if (sigma_s_value, sigma_r_value) != last_values:
        last_values = (sigma_s_value, sigma_r_value)
        print("sigma_s_value:",sigma_s_value)
        print("sigma_r_value:",sigma_r_value)

        cartoon_img = cv2.stylization(img, sigma_s=sigma_s_value, sigma_r=sigma_r_value)  # 트랙의 포지션에 따라서 이미지를 그림화합니다.

        cv2.imshow(WIN, cartoon_img)

    if key == ord('s'):  # s 를 누르면 지금 값으로 원래 크기 그림을 저장합니다.
        save_full_size(sigma_s_value, sigma_r_value)
        saved_values = last_values

cv2.destroyAllWindows() # 모든 창이 닫히고 종료됩니다.
if last_values is not None and last_values != saved_values:  # 끝낼 때 마지막 값으로 한 번 더 저장합니다.
    save_full_size(last_values[0], last_values[1])
