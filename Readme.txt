#  Dino Run with Hand Gesture Control

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?style=for-the-badge&logo=python)
![Pygame](https://img.shields.io/badge/Game_Engine-Pygame-red?style=for-the-badge&logo=pygame)
![MediaPipe](https://img.shields.io/badge/Computer_Vision-MediaPipe-green?style=for-the-badge&logo=google)

A Python-based clone of the famous **Chrome Dino Run** game, integrated with **Computer Vision** technology. Players can control the dinosaur's actions (Jump, Duck) using hand gestures captured by a webcam, offering a touchless gaming experience.

這是一個結合**電腦視覺 (Computer Vision)** 的 Chrome 恐龍遊戲復刻版。透過 Webcam 偵測手勢，玩家無需觸碰鍵盤即可控制恐龍跳躍與蹲下。

---

##  Features (特色)

* **Touchless Control**: Play using hand gestures via webcam.
* **Real-time Tracking**: Utilizes Google **MediaPipe** for efficient hand landmark detection.
* **Vector Geometry Logic**: Recognizes gestures by calculating the vector angles of finger joints, ensuring high performance without heavy ML models.
* **Complete Gameplay**: Includes score tracking, accelerating difficulty, and various obstacles (Cactus, Birds).

## 🛠️ Technology Stack (技術堆疊)

* **Language**: Python 3.x
* **Game Engine**: Pygame
* **Vision Library**: OpenCV, MediaPipe
* **Input Handling**: Keyboard library (simulating key presses)

##  Installation (安裝教學)

1.  **Clone the repository**
    ```bash
    git clone [https://github.com/YOUR_USERNAME/Dino-Gesture-Control.git](https://github.com/YOUR_USERNAME/Dino-Gesture-Control.git)
    cd Dino-Gesture-Control
    ```

2.  **Install dependencies**
    ```bash
    pip install -r requirements.txt
    ```

3.  **Run the game**
    ```bash
    python DINO_game.py
    ```

##  Controls

The game uses **geometric algorithms** to detect finger states (straight or bent).

| Action | Gesture | Description |
| :--- | :--- | :--- |
| **JUMP (跳躍)** |  **Open Hand** | Extend all 5 fingers (Angle < 50°). |
| **DUCK (蹲下)** |  **Specific Sign** | Curl Thumb & Pinky, keep middle 3 fingers extended. |
| **RUN (跑步)** |  **Fist / Natural** | Default state when no command is detected. |

> **Note**: Ensure your hand is clearly visible to the camera and within the detection frame.

##  Algorithm Principle

Instead of training a deep learning classification model, this project uses **Vector Geometry** for faster response:

1.  Extract 21 hand landmarks $(x, y)$ using MediaPipe.
2.  Calculate the angle $\theta$ between finger joints using the Dot Product formula:
    $$ \theta = \arccos \left( \frac{\vec{v1} \cdot \vec{v2}}{|\vec{v1}| |\vec{v2}|} \right) $$
3.  Determine if a finger is straight or curled based on a threshold (50 degrees).

##  Project Structure

```text
.
├── assets/            # Game sprites and images
├── DINO_game.py       # Main game loop & Gesture integration
├── HAND_pos.py        # Independent gesture detection module (for testing)
├── requirements.txt   # Python dependencies
└── README.md          # Project documentation
