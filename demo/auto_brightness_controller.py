import time
import json
import os
import numpy as np
import torch
import torch.nn as nn
import screen_brightness_control as sbc
from datetime import datetime
import csv

# Windows APIs
import win32api
import win32con
import win32gui
import pygetwindow as gw





print("RUNNING FILE:", __file__)



BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(BASE_DIR, "live_state.json")
MODEL_PATH = os.path.join(BASE_DIR, "../models/lstm_visual_comfort.pth")
LOG_FILE = os.path.join(BASE_DIR, "brightness_log.csv")
print("WRITING TO:", STATE_FILE)
UPDATE_INTERVAL = 10

DEFAULT_PREFS = {
    "min_change": 2,
    "increase_step": 4,
    "decrease_step": 4,
    "energy_weight": 0.1
}


overlay_hwnd = None
CURRENT_VISUAL_MODE = None


def start_overlay(color=(255, 235, 170), alpha=1):
    global overlay_hwnd

    if overlay_hwnd:
        return

    hInstance = win32api.GetModuleHandle()
    className = "NightOverlayClass"

    try:
        win32gui.UnregisterClass(className, hInstance)
    except:
        pass

    def wndProc(hwnd, msg, wParam, lParam):
        if msg == win32con.WM_PAINT:
            hdc, paintStruct = win32gui.BeginPaint(hwnd)
            brush = win32gui.CreateSolidBrush(win32api.RGB(*color))
            rect = win32gui.GetClientRect(hwnd)
            win32gui.FillRect(hdc, rect, brush)
            win32gui.EndPaint(hwnd, paintStruct)
            return 0
        return win32gui.DefWindowProc(hwnd, msg, wParam, lParam)

    wndClass = win32gui.WNDCLASS()
    wndClass.lpfnWndProc = wndProc
    wndClass.hInstance = hInstance
    wndClass.lpszClassName = className
    classAtom = win32gui.RegisterClass(wndClass)

    screen_width = win32api.GetSystemMetrics(win32con.SM_CXSCREEN)
    screen_height = win32api.GetSystemMetrics(win32con.SM_CYSCREEN)

    overlay_hwnd = win32gui.CreateWindowEx(
        win32con.WS_EX_LAYERED |
        win32con.WS_EX_TRANSPARENT |
        win32con.WS_EX_TOPMOST,
        classAtom,
        None,
        win32con.WS_POPUP,
        0,
        0,
        screen_width,
        screen_height,
        None,
        None,
        hInstance,
        None
    )

    win32gui.SetLayeredWindowAttributes(
        overlay_hwnd,
        0,
        alpha,
        win32con.LWA_ALPHA
    )

    win32gui.ShowWindow(overlay_hwnd, win32con.SW_SHOW)


def stop_overlay():
    global overlay_hwnd
    if overlay_hwnd:
        win32gui.DestroyWindow(overlay_hwnd)
        overlay_hwnd = None


def apply_visual_mode(temp_mode):
    global CURRENT_VISUAL_MODE

    if temp_mode == CURRENT_VISUAL_MODE:
        return

    CURRENT_VISUAL_MODE = temp_mode

    if temp_mode == "neutral":
        stop_overlay()

    elif temp_mode == "warm":
        start_overlay((255, 235, 170), 10)

    elif temp_mode == "cool":
        start_overlay((200, 220, 255), 35)

class LSTMModel(nn.Module):
    def __init__(self, input_size):
        super().__init__()
        self.lstm = nn.LSTM(input_size, 64, batch_first=True)
        self.fc = nn.Linear(64, 1)

    def forward(self, x):
        _, (h, _) = self.lstm(x)
        return self.fc(h[-1]).squeeze()


model = LSTMModel(16)
model.load_state_dict(torch.load(MODEL_PATH))
model.eval()

CONTEXTS = [
    "reading","video_streaming","browsing","gaming","coding",
    "online_meeting","night_mode","outdoor_use","travel",
    "study","social_media","design_work"
]


def encode_context(ctx):
    v = np.zeros(len(CONTEXTS))
    v[CONTEXTS.index(ctx)] = 1
    return v


def get_active_application():
    try:
        win = gw.getActiveWindow()
        if not win or not win.title:
            return None

        title = win.title.lower()

        if "code" in title:
            return "coding"

        if "youtube" in title or "netflix" in title:
            return "video_streaming"

        if "chrome" in title or "edge" in title:
            return "browsing"

        if "zoom" in title or "meet" in title:
            return "online_meeting"

    except:
        return None

    return None



def infer_context(now):
    hour = now.hour
    minute = now.minute
    current_minutes = hour * 60 + minute

    #night time start ---> change accrdingly 
    start_minutes = 18 * 60 + 0
    end_minutes = 6 * 60

    if current_minutes >= start_minutes or current_minutes < end_minutes:
        return "night_mode"

    # Active app detection
    app_context = get_active_application()
    if app_context:
        return app_context

    # Fallback
    if 9 <= hour <= 17:
        return "coding"

    return "reading"


def context_profile(ctx):

    # Night Mode → warm + dim but not too dim
    if ctx == "night_mode":
        return {"brightness": (45, 65), "temp": "warm"}

    # Video Streaming → slightly brighter, high clarity
    if ctx == "video_streaming":
        return {"brightness": (60, 85), "temp": "neutral"}

    # Browsing → moderate brightness
    if ctx == "browsing":
        return {"brightness": (58, 70), "temp": "neutral"}

    # Coding → stable mid-high brightness
    if ctx == "coding":
        return {"brightness": (55, 70), "temp": "neutral"}

    # Reading / default
    return {"brightness": (50, 60), "temp": "neutral"}


with open(STATE_FILE, "w") as f: 
    json.dump({"status": "controller_started"}, f)

print("Adaptive Visual Comfort Controller running")

while True:
    now = datetime.now()
    context = infer_context(now)
    profile = context_profile(context)

    apply_visual_mode(profile["temp"])

    current_brightness = sbc.get_brightness()[0]
    hour_norm = now.hour / 23.0

    ctx_vec = encode_context(context)

    history_np = np.array([
        np.concatenate([[hour_norm, current_brightness/100, 0.5, 0.5], ctx_vec])
        for _ in range(5)
    ])

    history = torch.from_numpy(history_np).float().unsqueeze(0)

    low, high = profile["brightness"]

    best_score = -1
    best_target = current_brightness

    for b in range(low, high + 1, 5):
        test = history.clone()
        test[0, -1, 1] = b / 100

        with torch.no_grad():
            comfort = model(test).item()

        score = comfort - DEFAULT_PREFS["energy_weight"] * (b / 100)

        if score > best_score:
            best_score = score
            best_target = b


    best_target = max(low, min(high, best_target))

    
    if best_target > current_brightness:
        new_brightness = current_brightness + DEFAULT_PREFS["increase_step"]
    elif best_target < current_brightness:
        new_brightness = current_brightness - DEFAULT_PREFS["decrease_step"]
    else:
        new_brightness = current_brightness

    new_brightness = max(low, min(high, new_brightness))

    if abs(new_brightness - current_brightness) >= DEFAULT_PREFS["min_change"]:
        sbc.set_brightness(int(new_brightness))
        current_brightness = new_brightness

    state = {
    "time": now.strftime("%H:%M:%S"),
    "context": context,
    "brightness": int(current_brightness),
    "predicted_comfort": round(best_score * 100, 1),
    "color_temperature_mode": profile["temp"],
    "contrast_mode": "adaptive",
    "explanation": "Brightness optimized using LSTM prediction and energy-comfort balancing"
}

# =========================
# SAVE STATE
# =========================
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=4)

# =========================
# SAVE CSV (FOR GRAPHS)
# =========================
    file_exists = os.path.isfile(LOG_FILE)

    with open(LOG_FILE, "a", newline="") as csvfile:
        writer = csv.writer(csvfile)

        if not file_exists:
         writer.writerow(["time", "context", "brightness", "comfort"])

        writer.writerow([
            now.strftime("%H:%M:%S"),
            context,
            int(current_brightness),
            round(best_score * 100, 2)
    ])

    print("Updated:", state)

    time.sleep(UPDATE_INTERVAL)
