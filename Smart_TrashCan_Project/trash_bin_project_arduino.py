# -*- coding: utf-8 -*-
# -----------------------------------------------------------------
# 1. 라이브러리 임포트
# -----------------------------------------------------------------
import sys
import time
import serial
import cv2
import torch
import torch.nn as nn
from torchvision import models, transforms
from PIL import Image
# -----------------------------------------------------------------
# 2. 시스템 설정
# -----------------------------------------------------------------
# 포트 이름 및 통신 속도
ARDUINO_PORT = '/dev/ttyACM1'
OPENCR_PORT = '/dev/ttyACM0'
ARDUINO_BAUDRATE = 115200
OPENCR_BAUDRATE = 115200
# 하드웨어 설정
WEBCAM_INDEX = 0
BIN_FULL_THRESHOLD_CM = 20

MODEL_PATH = 'efficientnet_b3_waste_classifier.pth'

CLASS_NAMES = ['background', 'glass', 'metal', 'plastic', 'trash']
NUM_CLASSES = len(CLASS_NAMES)
# 모터 위치 값 정의
SORTER_GLASS_POS = 1
SORTER_METAL_POS = 1500
SORTER_PLASTIC_POS = 2900
ENTRANCE_HOME_POS = 250
ENTRANCE_OPEN_POS = -100

# 머신러닝 모델 로딩
print("AI 모델 로딩")
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

model = models.efficientnet_b3(weights=None)
num_ftrs = model.classifier[1].in_features
model.classifier[1] = nn.Linear(num_ftrs, NUM_CLASSES)
try:
    print(f" > 모델 파일 로딩 시도: {MODEL_PATH}")
    model.load_state_dict(torch.load(MODEL_PATH, map_location=device))
    model = model.to(device)
    model.eval()
    print(" > 모델 로딩 완료.")
except (FileNotFoundError, RuntimeError) as e:
    print(f"모델 파일 로딩 불가: {e}")
    sys.exit()
preprocess = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
])

# 보조 함수
def send_arduino_command(ser, command_str):
    try:
        full_command = f"{command_str}\n"
        ser.write(full_command.encode('utf-8'))
        print(f" -> [Arduino] {command_str}")
        time.sleep(0.05)
    except Exception as e:
        print(f" -> [Arduino 전송 실패] {e}")

def send_opcr_command(ser, command_str):
    try:
        full_command = f"{command_str}\n"
        ser.write(full_command.encode('utf-8'))
        print(f" -> [OpenCR] {command_str}")
        time.sleep(0.05)
    except serial.SerialException as e:
        print(f" -> [전송 실패] {e}")

def show_video_and_capture():
    print(" -> 웹캠 활성화 및 실시간 영상 표시...")
    cap = cv2.VideoCapture(WEBCAM_INDEX)
    if not cap.isOpened(): print(" 웹캠을 열 수 없습니다."); return None
    start_time = time.time()
    captured_frame = None
    while True:
        ret, frame = cap.read()
        if not ret: break
        cv2.imshow("Live Camera", frame)
        captured_frame = frame
        if time.time() - start_time > 2: break
        if cv2.waitKey(1) & 0xFF == ord('q'): break
    cap.release()
    cv2.destroyAllWindows()
    return captured_frame

def classify_trash_ai(frame):
    if frame is None: return "UNKNOWN"
    print(" -> AI 분석 시작...")
    image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    image_tensor = preprocess(image).unsqueeze(0).to(device)
    with torch.no_grad():
        outputs = model(image_tensor)
        _, preds = torch.max(outputs, 1)
        predicted_class = CLASS_NAMES[preds[0]]
    print(f" > AI 분석 결과: {predicted_class.upper()}")
    return predicted_class.upper()

def get_latest_distance(ser, timeout=5):
    print(" -> 최신 거리 정보 확인 중...")
    start_time = time.time()
    ser.reset_input_buffer()
    while time.time() - start_time < timeout:
        if ser.in_waiting > 0:
            line = ser.readline().decode('utf-8', 'ignore').strip()
            parts = line.split(',')
            if len(parts) == 2 and parts[1].startswith("DIST:"):
                try:
                    distance = int(parts[1].split(':')[1])
                    print(f" > 최신 거리 수신: {distance} cm")
                    return distance
                except (ValueError, IndexError): continue
    print(" > [경고] 시간 내에 거리 정보를 받지 못했습니다.")
    return 0

def handle_full_bin(full_bin_type, current_pos, ser_ocr, ser_arduino):
    print(f" [알림] '{full_bin_type}' 칸이 가득 찼습니다! 배출 위치로 회전합니다.")
    if full_bin_type == "GLASS": send_opcr_command(ser_ocr, f"M,1,{SORTER_PLASTIC_POS}")
    elif full_bin_type == "METAL": send_opcr_command(ser_ocr, f"M,1,{SORTER_GLASS_POS}")
    elif full_bin_type == "PLASTIC": send_opcr_command(ser_ocr, f"M,1,{SORTER_METAL_POS}")
    print(" > 7초간 대기. 쓰레기통을 비워주세요...")
    for i in range(7, 0, -1):
        send_arduino_command(ser_arduino, f"DISPLAY:{full_bin_type} {i}s")
        time.sleep(1)
    print(" > 분류판을 원래 위치로 복귀")
    send_opcr_command(ser_ocr, f"M,1,{current_pos}")
    time.sleep(2)

def run_sorting_cycle(ser_arduino, ser_ocr):
    print("\n[사이클 시작] --------------------------------")
   
    captured_frame = show_video_and_capture()
    trash_type = classify_trash_ai(captured_frame)
    
    if trash_type == "UNKNOWN":
        send_arduino_command(ser_arduino, "DISPLAY:No Trash")
    elif trash_type == "TRASH":
        send_arduino_command(ser_arduino, "DISPLAY:General")
    elif trash_type == "BACKGROUND":
        send_arduino_command(ser_arduino, "DISPLAY:Empty")
    else:
        send_arduino_command(ser_arduino, f"DISPLAY:{trash_type}")
    
    if trash_type not in ["GLASS", "METAL", "PLASTIC"]:
        print(f" -> [동작 중단] '{trash_type}'은(는) 분류 대상이 아니므로 사이클을 종료합니다.")
        time.sleep(2)
        send_arduino_command(ser_arduino, "DISPLAY:READY")
        print("-------------------------------- [사이클 종료]\n")
        return
    
    # 분류판(모터 1) 이동
    print(f" -> '{trash_type}' 위치로 분류판 이동...")
    current_sorter_pos = None
    if trash_type == "PLASTIC": current_sorter_pos = SORTER_PLASTIC_POS
    elif trash_type == "METAL": current_sorter_pos = SORTER_METAL_POS
    elif trash_type == "GLASS": current_sorter_pos = SORTER_GLASS_POS
    send_opcr_command(ser_ocr, f"M,1,{current_sorter_pos}")
    time.sleep(2)
   
    latest_distance = get_latest_distance(ser_arduino)
    print(f" -> 쓰레기통 공간 확인 (최신 측정값: {latest_distance} cm)")
    if latest_distance <= BIN_FULL_THRESHOLD_CM:
        send_arduino_command(ser_arduino, f"FULL:{trash_type}")
        send_arduino_command(ser_arduino, "BUZZER:ON")
        handle_full_bin(trash_type, current_sorter_pos, ser_ocr, ser_arduino)
        send_arduino_command(ser_arduino, "BUZZER:OFF")
    else:
        print(" 입구 개방")
        send_opcr_command(ser_ocr, f"M,2,{ENTRANCE_OPEN_POS}")
        time.sleep(2)
        print(" 입구 폐쇄")
        send_opcr_command(ser_ocr, f"M,2,{ENTRANCE_HOME_POS}")
        time.sleep(2)
        send_arduino_command(ser_arduino, "DISPLAY:Dropped")
    send_arduino_command(ser_arduino, "DISPLAY:READY")
    print("-------------------------------- [사이클 종료]\n")

# 메인
def main():
    ser_arduino, ser_ocr = None, None
    try:
        print("\n2. 통신 장치에 연결합니다...")
        ser_arduino = serial.Serial(ARDUINO_PORT, ARDUINO_BAUDRATE, timeout=0.1)
        ser_ocr = serial.Serial(OPENCR_PORT, OPENCR_BAUDRATE, timeout=1)
        time.sleep(2)
        ser_arduino.reset_input_buffer()
        ser_ocr.reset_input_buffer()
        print("모든 장치 연결 성공")
       
        print("\n3. 모터 속도 설정")
        send_opcr_command(ser_ocr, "S,1,150")
        send_opcr_command(ser_ocr, "S,2,200")
        send_arduino_command(ser_arduino, "DISPLAY:READY")
       
        last_ir_state = 0
        print("\n[대기 모드] 쓰레기 투입 대기...")
       
        while True:
            if ser_arduino.in_waiting > 0:
                line = ser_arduino.readline().decode('utf-8', 'ignore').strip()
                if not line: continue
               
                if line.startswith("IR:"):
                    try:
                        ir_part = line.split(',')[0]
                        ir_val = int(ir_part.split(':')[1])
                        if ir_val == 1 and last_ir_state == 0:
                            print("\n[이벤트] 쓰레기 투입 감지")
                            run_sorting_cycle(ser_arduino, ser_ocr)
                            print("\n[대기 모드] 처리 완료 신호 대기")
                        last_ir_state = ir_val
                    except (ValueError, IndexError):
                        pass
           
            time.sleep(0.1)
    except serial.SerialException as e:
        print(f"\n[치명적 오류] {e}")
    except KeyboardInterrupt:
        print("\n\n사용자 요청 프로그램을 종료")
    finally:
        if ser_ocr and ser_ocr.is_open:
            print("안전 종료 - 입구 모터(모터 2)를 홈 위치로 이동")
            send_opcr_command(ser_ocr, f"M,2,{ENTRANCE_HOME_POS}")
        if ser_arduino:
            send_arduino_command(ser_arduino, "BUZZER:OFF")
            send_arduino_command(ser_arduino, "DISPLAY:READY")
        if ser_arduino and ser_arduino.is_open: ser_arduino.close()
        if ser_ocr and ser_ocr.is_open: ser_ocr.close()
        print("모든 포트 연결 해제 완료")
        sys.exit(0)

if __name__ == '__main__':
    main()
