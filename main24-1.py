import os
import sys
from pathlib import Path

import numpy as np
import cv2

# 이 파일이 있는 폴더. 사진을 기본으로 여기서 찾으므로 어느 폴더에서 실행해도 됩니다.
SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_IMAGE = '여행사진.jpg'  # 다른 사진은 이렇게 실행합니다: python main24-1.py 가족사진.jpg
PREVIEW_MAX_W, PREVIEW_MAX_H = 1000, 520  # 노트북 화면에도 들어가도록 미리보기 창을 이 크기 안으로 줄입니다. 저장은 원래 크기로 합니다.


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
    print('사용법: python main24-1.py [사진 파일]')
    sys.exit(1)


def save_drawing(image_path, drawing):
    """그림을 '<사진 이름>_그림.jpg' 로 사진 옆에 저장합니다. 한글 경로도 되도록 imencode + tofile 을 씁니다."""
    out_path = image_path.with_name(image_path.stem + '_그림.jpg')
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
img = cv2.resize(img, dsize=(0, 0), fx=1.0, fy=1.0, interpolation=cv2.INTER_LINEAR)

cartoon_img = cv2.stylization(img, sigma_s=100, sigma_r=0.1)  #sigma_s 값과 sigma_r 값을 조절하여 이미지를 그림화합니다.
save_drawing(image_path, cartoon_img)  # 원래 크기 그대로 저장합니다.

if not has_display():
    print('화면이 없는 환경이라 창은 띄우지 않고 그림 파일만 저장했습니다.')
    sys.exit(0)

# 창에는 화면에 맞게 줄인 그림을 보여 줍니다.
scale = min(1.0, PREVIEW_MAX_W / cartoon_img.shape[1], PREVIEW_MAX_H / cartoon_img.shape[0])
preview = cv2.resize(cartoon_img, dsize=(0, 0), fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

# 창 제목은 영어로 둡니다. 윈도우용 OpenCV 는 한글 창 제목이 깨져 보일 수 있습니다.
win = 'cartoon view (press any key)'
try:
    cv2.imshow(win, preview)
except cv2.error:  # 창 기능이 빠진 OpenCV(opencv-python-headless)
    print('이 OpenCV 에는 창 기능이 없어 그림 파일만 저장했습니다.')
    sys.exit(0)
seen_visible = False  # 창이 보인다는 값(1)을 한 번이라도 읽었는지
while cv2.waitKey(100) == -1:  # 아무 키나 누르거나 창의 X 버튼을 누르면 끝납니다.
    # 일부 OpenCV(GTK 등)는 이 값을 늘 -1(모름)로 돌려주므로, 1 을 본 뒤에 1 아래로 떨어질 때만 '닫힘'으로 봅니다.
    try:
        visible = cv2.getWindowProperty(win, cv2.WND_PROP_VISIBLE)
    except cv2.error:
        break
    if visible >= 1:
        seen_visible = True
    elif seen_visible:
        break
cv2.destroyAllWindows()
