# Hand Dinosaur

用手勢操控的 Chrome 小恐龍遊戲。透過攝影機即時偵測手部關鍵點，辨識手勢後轉換成鍵盤操作，讓恐龍跳躍或蹲下閃避障礙物。

![Hand Dinosaur demo](docs/demo.gif)

## 專案特色

- 使用 [MediaPipe Hands](https://google.github.io/mediapipe/solutions/hands) 偵測 21 個手部關鍵點
- 依手指彎曲角度判斷手勢（張開手掌 / 握拳 / 特定手指組合）
- 使用 [Pygame](https://www.pygame.org/) 重製 Chrome 離線小恐龍遊戲（奔跑、跳躍、蹲下、仙人掌與飛鳥障礙物、計分系統）
- 手勢辨識結果透過 `keyboard` 套件模擬鍵盤事件，驅動遊戲角色

## 專案結構

```
hand_dinorsour/
├── HAND_pos.py          # 獨立的手勢辨識展示程式（只開攝影機視窗，印出辨識到的手勢）
├── DINO_game.py          # 主程式：手勢辨識 + 小恐龍遊戲（用 keyboard 模擬按鍵）
├── DINO_game_direct.py   # 替代版本：手勢結果直接傳入 Dinosaur.update()，不經由模擬按鍵
├── run_game.bat         # Windows 啟動腳本（使用純英文路徑的虛擬環境）
├── requirements.txt
└── assets/
    ├── Dino/             # 恐龍角色圖片（奔跑/跳躍/蹲下/死亡）
    ├── Cactus/            # 仙人掌障礙物圖片
    ├── Bird/              # 飛鳥障礙物圖片
    ├── Other/             # 背景與雲朵圖片
    └── font/              # 遊戲字型（ARCADECLASSIC.TTF）
```

## 安裝需求

- Python 3.8–3.11（`mediapipe` 對過新版本 Python 的支援可能有限，建議使用此區間版本）
- 一台可用的攝影機

安裝套件：

```bash
pip install -r requirements.txt
```

> **注意：** MediaPipe 無法讀取含有中文等非 ASCII 字元的路徑。如果專案放在中文路徑底下，請把虛擬環境建立在純英文路徑（例如 `C:\dev_envs\hand_dino_venv`），再用 `run_game.bat` 啟動，或修改其中的 Python 路徑。

> `keyboard` 套件在 Windows 上模擬全域按鍵事件，某些情況下需要以「系統管理員」身分執行終端機，否則按鍵事件可能無法送出。

## 使用方法

### 執行完整遊戲

```bash
python DINO_game.py
```

啟動後會同時開啟：

1. Pygame 遊戲視窗（顯示小恐龍與障礙物）
2. 攝影機串流（用於偵測手勢，可視需求自行加上/移除顯示視窗）

遊戲開始畫面按任意鍵開始，之後即可用手勢操控恐龍。

### 只測試手勢辨識

若只想確認手勢辨識與角度計算是否正常，可單獨執行：

```bash
python HAND_pos.py
```

會開啟一個攝影機視窗，並在畫面上印出目前辨識到的手勢代碼；按下 `q` 結束程式。

## 手勢對應

程式透過計算五指的彎曲角度（角度 < 50 視為伸直，>= 50 視為捲縮）來判斷手勢：

| 手勢 | 判斷條件 | 對應動作 |
| --- | --- | --- |
| 張開手掌（五指全伸直） | 全部手指角度 < 50 | 模擬按下 `↑`，恐龍跳躍 |
| 拇指與小指捲縮、其餘三指伸直 | f1≥50, f2<50, f3<50, f4<50, f5≥50 | 模擬按下 `↓`，恐龍蹲下 |
| 握拳（五指全捲縮） | 全部手指角度 ≥ 50 | 顯示 `0`，不觸發動作 |
| 其他 | — | 不觸發任何動作 |

`HAND_pos.py` 中另外保留了一些未啟用的手勢判斷（`good`、`ROCK!`、數字 1–9 等，以註解方式存在），可依需求自行擴充。

## 已知限制 / 注意事項

- 需要攝影機權限，且環境光線會影響手部偵測準確度。
- `DINO_game.py` 使用 `keyboard.press_and_release()` 模擬鍵盤事件驅動遊戲，跟 `DINO_game_direct.py` 直接把手勢結果傳給角色更新邏輯的作法不同，兩者可依偏好擇一使用。
- 目前僅辨識「跳躍」與「蹲下」兩種手勢動作，尚未支援其他操作（如重新開始遊戲、暫停等）。

## License

程式碼以 [MIT](LICENSE) 授權釋出。遊戲圖片素材取自 Chrome 離線小恐龍遊戲，版權屬原作者；字型 ARCADECLASSIC 依其原始授權（見 `assets/font/pizzadudedotdk.txt`）。
