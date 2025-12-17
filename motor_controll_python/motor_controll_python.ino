#include <DynamixelSDK.h>

// --- 제어 설정 ---
#define PROTOCOL_VERSION                2.0
#define BAUDRATE                        1000000
#define DEVICENAME                      "/dev/OpenCR"

// 다이나믹셀 제어 주소 (XL-430 모델 기준)
#define ADDR_DRIVE_MODE                 10
#define ADDR_OPERATING_MODE             11 // ★★ 운영 모드 설정 주소
#define ADDR_TORQUE_ENABLE              64
#define ADDR_PROFILE_VELOCITY           112
#define ADDR_GOAL_POSITION              116

// --- 모드 값 ---
#define EXT_POSITION_CONTROL_MODE       4  // ★★ 확장 위치 제어 모드(Multi-turn) 값
#define DEFAULT_VELOCITY                50

dynamixel::PortHandler *portHandler;
dynamixel::PacketHandler *packetHandler;

String receivedCommand = "";
bool commandReady = false;

// --- 함수 구현부 ---

void setDriveMode(uint8_t id, uint8_t mode) {
  packetHandler->write1ByteTxRx(portHandler, id, ADDR_TORQUE_ENABLE, 0);
  packetHandler->write1ByteTxRx(portHandler, id, ADDR_DRIVE_MODE, mode);
  packetHandler->write1ByteTxRx(portHandler, id, ADDR_TORQUE_ENABLE, 1);
  Serial.print("  -> 방향 설정: ID "); Serial.print(id);
  Serial.print(", 모드 "); Serial.println(mode == 0 ? "정방향" : "역방향");
}

void setMotorSpeed(uint8_t id, uint32_t velocity) {
  packetHandler->write4ByteTxRx(portHandler, id, ADDR_PROFILE_VELOCITY, velocity);
  Serial.print("  -> 속도 설정: ID "); Serial.print(id);
  Serial.print(", 속도 "); Serial.println(velocity);
}

void moveMotorTo(uint8_t id, int32_t position) { // int32_t로 변경하여 음수 값 지원
  packetHandler->write4ByteTxRx(portHandler, id, ADDR_GOAL_POSITION, position);
  Serial.print("  -> 위치 이동: ID "); Serial.print(id);
  Serial.print(", 위치 "); Serial.println(position);
}

void initMotor(uint8_t id) {
  packetHandler->write1ByteTxRx(portHandler, id, ADDR_TORQUE_ENABLE, 0);
  // ★★ 운영 모드를 '확장 위치 제어 모드'로 설정 ★★
  packetHandler->write1ByteTxRx(portHandler, id, ADDR_OPERATING_MODE, EXT_POSITION_CONTROL_MODE);
  setDriveMode(id, 0); // 기본은 정방향
  setMotorSpeed(id, DEFAULT_VELOCITY);
  packetHandler->write1ByteTxRx(portHandler, id, ADDR_TORQUE_ENABLE, 1);
  Serial.print("[OpenCR] 모터 ID "); Serial.print(id);
  Serial.println(" (확장 위치 제어 모드) 초기화 완료.");
}

void setup() {
  Serial.begin(115200);
  while(!Serial);
  portHandler = dynamixel::PortHandler::getPortHandler(DEVICENAME);
  packetHandler = dynamixel::PacketHandler::getPacketHandler(PROTOCOL_VERSION);
  portHandler->openPort();
  portHandler->setBaudRate(BAUDRATE);
  initMotor(1);
  initMotor(2);
  Serial.println("✅ [OpenCR] 준비 완료. 파이썬 명령을 기다립니다.");
}

void loop() {
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\n') commandReady = true; else receivedCommand += c;
  }
  if (commandReady) {
    receivedCommand.trim();
    char type = receivedCommand.charAt(0);
    String params = receivedCommand.substring(receivedCommand.indexOf(',') + 1);
    int idx = params.indexOf(',');
    if (idx > 0) {
      uint8_t id = params.substring(0, idx).toInt();
      int32_t val = params.substring(idx + 1).toInt(); // int32_t로 변경
      if (type == 'M') moveMotorTo(id, val);
      else if (type == 'S') setMotorSpeed(id, val);
      else if (type == 'D') setDriveMode(id, val);
    }
    receivedCommand = "";
    commandReady = false;
  }
}
