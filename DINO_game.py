import pygame
import os
import random
import sys
import threading
import time

import cv2
import mediapipe as mp
import math

mp_hands = mp.solutions.hands

pygame.init()

screen_height = 600
screen_width = 1100
screen = pygame.display.set_mode((screen_width, screen_height))
pygame.display.set_caption("Hand Dinosaur")

# 用絕對路徑組出 assets 位置，不管從哪個工作目錄執行都找得到檔案
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def asset_path(*parts):
    return os.path.join(BASE_DIR, *parts)


RUNNING = [
    pygame.image.load(asset_path("assets/Dino", "Chrome Dino Run.png")),
    pygame.image.load(asset_path("assets/Dino", "Chrome Dino Run 2.png"))
]
JUMPING = pygame.image.load(asset_path("assets/Dino", "Dino Jump.png"))
DUCKING = [
    pygame.image.load(asset_path("assets/Dino", "Dino Duck.png")),
    pygame.image.load(asset_path("assets/Dino", "Dino Duck 2.png"))
]
CLOUD = pygame.image.load(asset_path("assets/Other", "Chrome Dinosaur Cloud.png"))
BG = pygame.image.load(asset_path("assets/Other", "Chrome Dinosaur Track.png"))
SMALL_CACTUS = [
    pygame.image.load(asset_path("assets/Cactus", "Chrome Dinosaur Small Cactus.png")),
    pygame.image.load(asset_path("assets/Cactus", "Chrome Dinosaur Small Cactus (1).png")),
    pygame.image.load(asset_path("assets/Cactus", "Chrome Dinosaur Small Cactus (2).png"))
]
LARGE_CACTUS = [
    pygame.image.load(asset_path("assets/Cactus", "Chrome Dinosaur Large Cactus.png")),
    pygame.image.load(asset_path("assets/Cactus", "Chrome Dinosaur Large Cactus (1).png")),
    pygame.image.load(asset_path("assets/Cactus", "Chrome Dinosaur Large Cactus (2).png")),
]
BIRD = [
    pygame.image.load(asset_path("assets/Bird", "Chrome Dinosaur Bird1.png")),
    pygame.image.load(asset_path("assets/Bird", "Chrome Dinosaur Bird2.png")),
]

# 字型只載入一次並重複使用（原本每一幀都重新從磁碟讀取，非常浪費）
GAME_FONT = pygame.font.Font(asset_path("assets/font", "ARCADECLASSIC.TTF"), 30)

CURL_THRESHOLD = 50  # 手指角度 >= 此值視為捲縮，< 此值視為伸直


# ------------------------------------------------------------------
# 手勢辨識相關函式
# ------------------------------------------------------------------
def vector_2d_angle(v1, v2):
    v1_x, v1_y = v1
    v2_x, v2_y = v2
    try:
        angle_ = math.degrees(math.acos(
            (v1_x * v2_x + v1_y * v2_y) /
            (((v1_x ** 2 + v1_y ** 2) ** 0.5) * ((v2_x ** 2 + v2_y ** 2) ** 0.5))
        ))
    except Exception:
        angle_ = 180
    return angle_


def hand_angle(hand_):
    angle_list = []
    # thumb 大拇指角度
    angle_list.append(vector_2d_angle(
        (int(hand_[0][0]) - int(hand_[2][0]), int(hand_[0][1]) - int(hand_[2][1])),
        (int(hand_[3][0]) - int(hand_[4][0]), int(hand_[3][1]) - int(hand_[4][1]))
    ))
    # index 食指角度
    angle_list.append(vector_2d_angle(
        (int(hand_[0][0]) - int(hand_[6][0]), int(hand_[0][1]) - int(hand_[6][1])),
        (int(hand_[7][0]) - int(hand_[8][0]), int(hand_[7][1]) - int(hand_[8][1]))
    ))
    # middle 中指角度
    angle_list.append(vector_2d_angle(
        (int(hand_[0][0]) - int(hand_[10][0]), int(hand_[0][1]) - int(hand_[10][1])),
        (int(hand_[11][0]) - int(hand_[12][0]), int(hand_[11][1]) - int(hand_[12][1]))
    ))
    # ring 無名指角度
    angle_list.append(vector_2d_angle(
        (int(hand_[0][0]) - int(hand_[14][0]), int(hand_[0][1]) - int(hand_[14][1])),
        (int(hand_[15][0]) - int(hand_[16][0]), int(hand_[15][1]) - int(hand_[16][1]))
    ))
    # pink 小拇指角度
    angle_list.append(vector_2d_angle(
        (int(hand_[0][0]) - int(hand_[18][0]), int(hand_[0][1]) - int(hand_[18][1])),
        (int(hand_[19][0]) - int(hand_[20][0]), int(hand_[19][1]) - int(hand_[20][1]))
    ))
    return angle_list


def hand_pos(finger_angle):
    """回傳手勢代碼：'jump'（五指伸直）/ 'duck'（三指伸直）/ '' （其他）"""
    curled = [f >= CURL_THRESHOLD for f in finger_angle]

    if all(curled):
        return '0'
    if not any(curled):
        return 'jump'
    if curled[0] and not curled[1] and not curled[2] and not curled[3] and curled[4]:
        return 'duck'
    return ''


class HandGestureTracker:
    """在背景執行緒持續讀取攝影機並做手勢辨識，避免每幀阻塞遊戲主迴圈。"""

    def __init__(self, cam_index=0, width=540, height=310):
        self.cam_index = cam_index
        self.width = width
        self.height = height
        self._gesture = ''
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._ready_event = threading.Event()  # 攝影機是否成功開啟
        self._available = False
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        # 只負責啟動背景執行緒，不在主執行緒等待攝影機開啟，
        # 避免 cv2.VideoCapture(...) 在 Windows 上耗時數秒導致遊戲畫面卡住。
        self._thread.start()

    def is_available(self):
        """回傳攝影機是否已就緒可用（尚未開好會回傳 False，之後才會變 True）。"""
        return self._available

    def _run(self):
        backend = cv2.CAP_DSHOW if sys.platform == "win32" else 0
        cap = cv2.VideoCapture(self.cam_index, backend)
        if not cap.isOpened():
            print("無法開啟攝影機，手勢操作停用，仍可用方向鍵遊玩")
            cap.release()
            return

        hands = mp_hands.Hands(
            model_complexity=0,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self._available = True
        try:
            while not self._stop_event.is_set():
                ret, img = cap.read()
                if not ret:
                    continue
                img = cv2.resize(img, (self.width, self.height))
                img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                results = hands.process(img_rgb)

                gesture = ''
                if results.multi_hand_landmarks:
                    landmarks = results.multi_hand_landmarks[0]
                    points = [(lm.x * self.width, lm.y * self.height) for lm in landmarks.landmark]
                    gesture = hand_pos(hand_angle(points))

                with self._lock:
                    self._gesture = gesture
        finally:
            cap.release()
            hands.close()

    def get_gesture(self):
        with self._lock:
            return self._gesture

    def stop(self):
        self._stop_event.set()
        self._thread.join(timeout=2)


RECORDINGS_DIR = os.path.join(BASE_DIR, "recordings")


class ScreenRecorder:
    """把遊戲畫面即時錄成 mp4。按 F9 開始/停止錄影。"""

    def __init__(self, output_dir, width, height, fps=30):
        self.output_dir = output_dir
        self.width = width
        self.height = height
        self.fps = fps
        self.writer = None
        self.recording = False
        self.path = None

    def toggle(self):
        if self.recording:
            self.stop()
        else:
            self.start()

    def start(self):
        os.makedirs(self.output_dir, exist_ok=True)
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        self.path = os.path.join(self.output_dir, f"gameplay_{timestamp}.mp4")
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        self.writer = cv2.VideoWriter(self.path, fourcc, self.fps, (self.width, self.height))
        self.recording = True
        print(f"[錄影開始] {self.path}")

    def stop(self):
        if self.writer is not None:
            self.writer.release()
            self.writer = None
        if self.recording:
            print(f"[錄影結束] {self.path}")
        self.recording = False

    def capture(self, surface):
        if not self.recording or self.writer is None:
            return
        frame = pygame.surfarray.array3d(surface)   # (width, height, 3) RGB
        frame = frame.transpose(1, 0, 2)             # -> (height, width, 3)
        frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        self.writer.write(frame_bgr)

    def draw_indicator(self, surface):
        if not self.recording:
            return
        pygame.draw.circle(surface, (220, 30, 30), (30, 30), 10)
        text = GAME_FONT.render("REC", True, (220, 30, 30))
        surface.blit(text, (48, 15))


# ------------------------------------------------------------------
# 遊戲物件
# ------------------------------------------------------------------
class Dinosaur:
    X_pos = 80
    Y_pos = 310
    Y_pos_duck = 340
    set_jump_vel = 8.5

    def __init__(self):
        self.duck_img = DUCKING
        self.run_img = RUNNING
        self.jump_img = JUMPING

        self.dino_duck = False
        self.dino_run = True
        self.dino_jump = False

        self.step_index = 0
        self.jump_vel = self.set_jump_vel
        self.image = self.run_img[0]
        self.dino_rect = self.image.get_rect()
        self.dino_rect.x = self.X_pos
        self.dino_rect.y = self.Y_pos

    def update(self, want_jump, want_duck):
        if self.dino_duck:
            self.duck()
        if self.dino_run:
            self.run()
        if self.dino_jump:
            self.jump()

        if self.step_index >= 20:
            self.step_index = 0

        if want_jump and not self.dino_jump:
            self.dino_duck = False
            self.dino_run = False
            self.dino_jump = True
        elif want_duck and not self.dino_jump:
            self.dino_duck = True
            self.dino_run = False
            self.dino_jump = False
        elif not (self.dino_jump or want_duck):
            self.dino_duck = False
            self.dino_run = True
            self.dino_jump = False

    def duck(self):
        self.image = self.duck_img[self.step_index // 10]
        self.dino_rect = self.image.get_rect()
        self.dino_rect.inflate_ip(-30, -30)
        self.dino_rect.x = self.X_pos
        self.dino_rect.y = self.Y_pos_duck
        self.step_index += 1

    def run(self):
        self.image = self.run_img[self.step_index // 10]
        self.dino_rect = self.image.get_rect()
        self.dino_rect.inflate_ip(-30, -30)
        self.dino_rect.x = self.X_pos
        self.dino_rect.y = self.Y_pos
        self.step_index += 1

    def jump(self):
        self.image = self.jump_img
        if self.dino_jump:
            self.dino_rect.y -= self.jump_vel * 5
            self.jump_vel -= 0.85
        if self.jump_vel < -self.set_jump_vel:
            self.dino_jump = False
            self.jump_vel = self.set_jump_vel

    def draw(self, SCREEN):
        SCREEN.blit(self.image, (self.dino_rect.x, self.dino_rect.y))


class Cloud:
    def __init__(self):
        self.x = screen_width + random.randint(500, 2000)
        self.y = random.randint(50, 200)
        self.image = CLOUD
        self.width = self.image.get_width()

    def update(self, game_speed):
        self.x -= game_speed
        if self.x < -self.width:
            self.x = screen_width + random.randint(500, 1500)
            self.y = random.randint(50, 200)

    def draw(self, SCREEN):
        SCREEN.blit(self.image, (self.x, self.y))


class Obstacle:
    def __init__(self, image, type_, obstacles):
        self.image = image
        self.type = type_
        self.obstacles = obstacles
        self.rect = self.image[self.type].get_rect()
        self.rect.x = screen_width

    def update(self, game_speed):
        self.rect.x -= game_speed
        if self.rect.x < -self.rect.width and self in self.obstacles:
            self.obstacles.remove(self)

    def draw(self, SCREEN):
        SCREEN.blit(self.image[self.type], self.rect)


class SmallCactus(Obstacle):
    def __init__(self, image, obstacles):
        type_ = random.randint(0, 2)
        super().__init__(image, type_, obstacles)
        self.rect.y = 325


class LargeCactus(Obstacle):
    def __init__(self, image, obstacles):
        type_ = random.randint(0, 2)
        super().__init__(image, type_, obstacles)
        self.rect.y = 300


class Bird(Obstacle):
    def __init__(self, image, obstacles):
        super().__init__(image, 0, obstacles)
        self.rect.inflate_ip(-10, -10)
        self.rect.y = 260
        self.index = 0

    def draw(self, SCREEN):
        if self.index >= 10:
            self.index = 0
        SCREEN.blit(self.image[self.index // 5], self.rect)
        self.index += 1


# ------------------------------------------------------------------
# 主流程（改成迭代式，不再用遞迴呼叫 menu()/main()，
# 避免攝影機、mediapipe 資源永遠不釋放，也避免呼叫堆疊無限增長）
# ------------------------------------------------------------------
def show_menu(clock, death_count, points, recorder):
    """顯示選單畫面直到玩家按鍵或關閉視窗。回傳 True 表示要開始遊戲，False 表示要離開。"""
    while True:
        screen.fill((255, 255, 255))

        if death_count == 0:
            text = GAME_FONT.render("Press any key to start", True, (94, 94, 94))
        else:
            text = GAME_FONT.render("Press any key to restart", True, (94, 94, 94))
            score_text = GAME_FONT.render("Your Score  " + str(points), True, (94, 94, 94))
            score_rect = score_text.get_rect()
            score_rect.center = (screen_width // 2, screen_height // 2 + 50)
            screen.blit(score_text, score_rect)

        text_rect = text.get_rect()
        text_rect.center = (screen_width // 2, screen_height // 2)
        screen.blit(text, text_rect)
        screen.blit(RUNNING[0], (screen_width // 2 - 20, screen_height // 2 - 140))
        recorder.draw_indicator(screen)
        recorder.capture(screen)
        pygame.display.update()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F9:
                    recorder.toggle()
                else:
                    return True

        clock.tick(30)


def play_round(tracker, clock, recorder):
    """跑一局遊戲，回傳 ('quit' | 'dead', points)"""
    game_speed = 14
    x_pos_bg = 0
    y_pos_bg = 380
    obstacles = []
    points = 0

    cloud = Cloud()
    player = Dinosaur()

    def draw_background():
        nonlocal x_pos_bg
        image_width = BG.get_width()
        screen.blit(BG, (x_pos_bg, y_pos_bg))
        screen.blit(BG, (image_width + x_pos_bg, y_pos_bg))
        if x_pos_bg <= -image_width:
            x_pos_bg = 0
        else:
            x_pos_bg -= game_speed

    def draw_score():
        text = GAME_FONT.render(str(points), True, (94, 94, 94))
        text_rect = text.get_rect()
        text_rect.center = (1000, 60)
        screen.blit(text, text_rect)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return 'quit', points
            if event.type == pygame.KEYDOWN and event.key == pygame.K_F9:
                recorder.toggle()

        screen.fill((255, 255, 255))

        gesture = tracker.get_gesture()
        keys = pygame.key.get_pressed()
        want_jump = keys[pygame.K_UP] or gesture == 'jump'
        want_duck = keys[pygame.K_DOWN] or gesture == 'duck'

        cloud.draw(screen)
        cloud.update(game_speed)

        draw_background()

        points += 1
        if points % 100 == 0:
            game_speed += 1
        draw_score()

        if len(obstacles) == 0:
            choice = random.randint(0, 2)
            if choice == 0:
                obstacles.append(SmallCactus(SMALL_CACTUS, obstacles))
            elif choice == 1:
                obstacles.append(LargeCactus(LARGE_CACTUS, obstacles))
            else:
                obstacles.append(Bird(BIRD, obstacles))

        died = False
        for obstacle in list(obstacles):
            obstacle.draw(screen)
            obstacle.update(game_speed)
            if player.dino_rect.colliderect(obstacle.rect):
                died = True

        player.update(want_jump, want_duck)
        player.draw(screen)

        recorder.draw_indicator(screen)
        recorder.capture(screen)

        clock.tick(30)
        pygame.display.update()

        if died:
            pygame.time.delay(2000)
            return 'dead', points


def main():
    tracker = HandGestureTracker()
    tracker.start()  # 立即返回，攝影機在背景執行緒裡開啟，不會卡住畫面

    recorder = ScreenRecorder(RECORDINGS_DIR, screen_width, screen_height, fps=30)

    clock = pygame.time.Clock()
    death_count = 0
    points = 0

    try:
        while show_menu(clock, death_count, points, recorder):
            outcome, points = play_round(tracker, clock, recorder)
            if outcome == 'quit':
                break
            death_count += 1
    finally:
        recorder.stop()
        tracker.stop()
        pygame.quit()


if __name__ == "__main__":
    main()
