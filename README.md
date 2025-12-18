# 머신러닝 기반 스마트 분리수거 쓰레기통

**AI-Powered Smart Waste Sorting Bin**

> Arduino · OpenCR · PyTorch · Computer Vision 기반 자동 분리수거 시스템

---

## 프로젝트 개요

본 프로젝트는 **AI 이미지 분류**와 **센서 기반 제어**를 결합한
**스마트 분리수거 쓰레기통 시스템**이다.

사용자는 쓰레기를 단순히 투입하기만 하면,
시스템이 자동으로 쓰레기 종류를 인식하고
적절한 분류 칸으로 배출하며,
각 분류 칸의 **가득 참(FULL) 상태를 실시간으로 감지**한다.

---

## 주요 기능

* **AI 쓰레기 분류**

  * EfficientNet-B3 기반 이미지 분류
  * 분류 클래스: `GLASS / METAL / PLASTIC / TRASH / BACKGROUND`

* **초음파 센서 기반 공간 감지**

  * 쓰레기통 내부 거리 측정
  * 기준 거리 이하 시 `FULL` 상태 판단

* **자동 분류 기구 제어**

  * 회전 분류판(OpenCR)
  * 입구 개폐 모터(OpenCR)

* **상태 알림**

  * LCD(I2C) 상태 표시
  * 부저 멜로디 알림

* **PC–Arduino–OpenCR 통신**

  * Python ↔ Arduino ↔ OpenCR 시리얼 통신

---

## 시스템 구조

```
[웹캠]
   ↓
[AI 이미지 분류 (Python / PyTorch)]
   ↓
[OpenCR 모터 제어]
   ↓
[쓰레기 분류판 회전]

[IR 센서] → 쓰레기 투입 감지
[초음파 센서] → 가득 참 여부 판단
[LCD + Buzzer] → 상태 출력
```

---

## 하드웨어 구성

| 부품          | 역할               |
| ----------- | ---------------- |
| Arduino Uno | 센서 처리, LCD/부저 제어 |
| OpenCR      | 분류판/입구 모터 제어     |
| 초음파 센서      | 쓰레기통 내부 거리 측정    |
| IR 센서       | 쓰레기 투입 감지        |
| I2C LCD     | 시스템 상태 표시        |
| Buzzer      | FULL 상태 알림       |
| Webcam      | AI 분류용 이미지 입력    |

---

## 기구학적 구조 (Kinematics)

본 시스템은 **2자유도 회전형 기구(RR Mechanism)** 이다.

| 링크                    | 설명      | 회전축    |
| --------------------- | ------- | ------ |
| Base Link             | 쓰레기통 본체 | 고정     |
| Rotating Gate Link    | 입구 개폐   | Z-axis |
| Rotating Divider Link | 분류판 회전  | Y-axis |

* 총 자유도(DoF): **2**
* 관절 타입: **Revolute – Revolute**

---

## AI 모델 정보

* 모델: **EfficientNet-B3**
* Framework: **PyTorch**
* 입력 크기: `224 × 224`
* 출력 클래스:

  ```
  ['background', 'glass', 'metal', 'plastic', 'trash']
  ```

### 데이터셋 분할

```
Train : 90%
Val   : 5%
Test  : 5%
```

---

## 프로젝트 구조

```
Smart-Waste-Bin
├── data
│   ├── train/
│   ├── val/
│   └── test/
├── model
│   └── efficientnet_b3_waste_classifier.pth
├── arduino
│   └── smart_bin.ino
├── python
│   └── trash_bin_project_arduino.py
├── README.md
```

---

## 실행 방법

### OpenCR 업로드

### Arduino 업로드

```bash
arduino/smart_bin.ino
```

### 2️Python 실행

```bash
python3 trash_bin_project_arduino.py
```

> Arduino IDE의 Serial Monitor는 반드시 닫고 실행

---

## 데모 (Demo)

* 쓰레기 투입 → AI 분류 → 자동 배출
* FULL 상태 시 LCD + 부저 알림
* 분류판 자동 복귀


---

## 개선 및 확장 아이디어

* 웹 대시보드로 상태 모니터링
* 모바일 앱 연동
* 분류 클래스 추가 (종이, 음식물 등)
* FULL 감지 안정화(거리 필터링)

---

## 역할 구성

| 역할                 | 담당            |
| ------------------ | ------------- |
| AI & Vision        | 모델 학습 및 추론    |
| Embedded           | Arduino 센서 제어 |
| Motion Control     | OpenCR 모터 제어  |
| System Integration | 통신 및 전체 로직    |

---
