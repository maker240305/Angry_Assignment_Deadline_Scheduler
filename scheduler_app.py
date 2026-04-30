"""
스마트 과제 마감 스케줄러 (Smart Assignment Deadline Scheduler)
- 과제명, 마감일 입력
- 남은 일수 계산
- 마감 임박 시 색상 변경 (빨간색 강조)
- 귀여운 도트 캐릭터가 마감일에 따라 점점 화남
"""

import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

try:
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass
from datetime import datetime, timedelta
import json
import os
import sys
import math
import winreg
import threading
import ctypes
from winotify import Notification, audio
import pystray
from PIL import Image, ImageDraw, ImageSequence, ImageTk

# ============================================================
# 데이터 저장/로드
# ============================================================
# Windows 표준 방식: AppData 폴더에 데이터 저장
# → exe를 어디서 실행하든 항상 같은 위치에 저장됨
# → 저장 위치: C:\Users\유저이름\AppData\Roaming\SmartScheduler\assignments.json
_APP_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "SmartScheduler")
os.makedirs(_APP_DIR, exist_ok=True)

DATA_FILE = os.path.join(_APP_DIR, "assignments.json")

def load_assignments():
    """저장된 과제 데이터를 불러옵니다."""
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    return []

def save_assignments(assignments):
    """과제 데이터를 저장합니다."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(assignments, f, ensure_ascii=False, indent=2)

# ============================================================
# 도트 캐릭터 그리기 (캔버스에 픽셀아트)
# ============================================================
class DotCharacter:
    """마감일에 따라 감정이 변하는 귀여운 도트 캐릭터"""
    
    PIXEL_SIZE = 4
    
    # 감정 단계: 0=행복, 1=보통, 2=걱정, 3=초조, 4=화남, 5=폭발
    EMOTIONS = {
        0: {"name": "😊 행복", "desc": "여유로워요~", "bg": "#E8F5E9"},
        1: {"name": "🙂 보통", "desc": "아직 괜찮아요", "bg": "#FFF8E1"},
        2: {"name": "😟 걱정", "desc": "슬슬 시작해야...", "bg": "#FFF3E0"},
        3: {"name": "😰 초조", "desc": "빨리 해!!", "bg": "#FFE0B2"},
        4: {"name": "😡 화남", "desc": "지금 당장!!!", "bg": "#FFCDD2"},
        5: {"name": "🤬 폭발", "desc": "마감 지남!!!", "bg": "#F44336"},
    }

    @staticmethod
    def get_emotion_level(days_left):
        """남은 일수에 따라 감정 레벨 반환"""
        if days_left < 0:
            return 5  # 마감 지남 - 폭발
        elif days_left == 0:
            return 4  # 오늘 마감 - 화남
        elif days_left <= 1:
            return 3  # 1일 이하 - 초조
        elif days_left <= 3:
            return 2  # 3일 이하 - 걱정
        elif days_left <= 7:
            return 1  # 7일 이하 - 보통
        else:
            return 0  # 여유 - 행복

    @staticmethod
    def draw_character(canvas, emotion_level, cx, cy, scale=1.0):
        """캔버스에 도트 캐릭터를 그립니다."""
        canvas.delete("character")
        ps = int(DotCharacter.PIXEL_SIZE * scale)
        
        # 색상 정의
        body_color = "#FFD93D"       # 몸통 (노랑)
        outline_color = "#2D2D2D"    # 외곽선
        cheek_color = "#FF9999"      # 볼터치
        
        # 감정에 따른 색상 변화
        if emotion_level >= 4:
            body_color = "#FF6B6B"   # 화나면 빨갛게
            cheek_color = "#FF0000"
        elif emotion_level == 3:
            body_color = "#FFA94D"   # 초조하면 주황
            cheek_color = "#FF6666"
        elif emotion_level == 2:
            body_color = "#FFE066"   # 걱정이면 연한 노랑
            
        # 몸통 (둥근 사각형 형태, 16x16 픽셀 기준)
        body_pixels = [
            # 머리 윗부분
            (5,0),(6,0),(7,0),(8,0),(9,0),(10,0),
            (4,1),(5,1),(6,1),(7,1),(8,1),(9,1),(10,1),(11,1),
            (3,2),(4,2),(5,2),(6,2),(7,2),(8,2),(9,2),(10,2),(11,2),(12,2),
            # 얼굴
            (2,3),(3,3),(4,3),(5,3),(6,3),(7,3),(8,3),(9,3),(10,3),(11,3),(12,3),(13,3),
            (2,4),(3,4),(4,4),(5,4),(6,4),(7,4),(8,4),(9,4),(10,4),(11,4),(12,4),(13,4),
            (2,5),(3,5),(4,5),(5,5),(6,5),(7,5),(8,5),(9,5),(10,5),(11,5),(12,5),(13,5),
            (2,6),(3,6),(4,6),(5,6),(6,6),(7,6),(8,6),(9,6),(10,6),(11,6),(12,6),(13,6),
            (2,7),(3,7),(4,7),(5,7),(6,7),(7,7),(8,7),(9,7),(10,7),(11,7),(12,7),(13,7),
            (2,8),(3,8),(4,8),(5,8),(6,8),(7,8),(8,8),(9,8),(10,8),(11,8),(12,8),(13,8),
            (2,9),(3,9),(4,9),(5,9),(6,9),(7,9),(8,9),(9,9),(10,9),(11,9),(12,9),(13,9),
            # 몸통 아래
            (3,10),(4,10),(5,10),(6,10),(7,10),(8,10),(9,10),(10,10),(11,10),(12,10),
            (4,11),(5,11),(6,11),(7,11),(8,11),(9,11),(10,11),(11,11),
            (5,12),(6,12),(7,12),(8,12),(9,12),(10,12),
        ]
        
        for (px, py) in body_pixels:
            x = cx + (px - 8) * ps
            y = cy + (py - 6) * ps
            canvas.create_rectangle(x, y, x+ps, y+ps, fill=body_color, outline="", tags="character")
        
        # 눈 그리기 (감정에 따라 다름)
        eye_color = "#2D2D2D"
        
        if emotion_level == 0:  # 행복 - 웃는 눈 (^ ^)
            for (px, py) in [(5,5),(6,4),(7,5)]:  # 왼쪽 ^
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
            for (px, py) in [(9,5),(10,4),(11,5)]:  # 오른쪽 ^
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
        elif emotion_level == 1:  # 보통 - 동그란 눈
            for (px, py) in [(5,4),(5,5),(6,4),(6,5)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
            for (px, py) in [(10,4),(10,5),(11,4),(11,5)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
        elif emotion_level == 2:  # 걱정 - 동그란 눈 + 걱정 눈썹
            for (px, py) in [(5,4),(5,5),(6,4),(6,5)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
            for (px, py) in [(10,4),(10,5),(11,4),(11,5)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
            # 걱정 눈썹 /  \
            for (px, py) in [(4,3),(5,2),(6,3)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
            for (px, py) in [(10,3),(11,2),(12,3)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
        elif emotion_level == 3:  # 초조 - 큰 눈 + 땀
            for (px, py) in [(4,4),(4,5),(5,4),(5,5),(6,4),(6,5)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
            for (px, py) in [(10,4),(10,5),(11,4),(11,5),(12,4),(12,5)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
            # 하이라이트
            for (px, py) in [(5,4),(11,4)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill="white", outline="", tags="character")
            # 땀방울
            for (px, py) in [(14,3),(14,4),(13,5)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill="#64B5F6", outline="", tags="character")
            # 화난 눈썹
            for (px, py) in [(4,2),(5,3)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
            for (px, py) in [(12,2),(11,3)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
        elif emotion_level == 4:  # 화남 - X 눈 + 화난 눈썹
            for (px, py) in [(4,4),(6,4),(5,5),(4,6),(6,6)]:  # X 왼쪽
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
            for (px, py) in [(10,4),(12,4),(11,5),(10,6),(12,6)]:  # X 오른쪽
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
            # 화난 눈썹 \  /
            for (px, py) in [(3,2),(4,3),(5,3)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
            for (px, py) in [(13,2),(12,3),(11,3)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
            # 화난 입 символ
            # 불꽃 이펙트
            fire_pixels = [(1,1),(2,0),(14,1),(13,0),(0,3),(15,3)]
            for (px, py) in fire_pixels:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill="#FF4444", outline="", tags="character")
        else:  # 폭발 (5) - 극도로 화남
            for (px, py) in [(4,4),(6,4),(5,5),(4,6),(6,6)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill="white", outline="", tags="character")
            for (px, py) in [(10,4),(12,4),(11,5),(10,6),(12,6)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill="white", outline="", tags="character")
            # 극한 화난 눈썹
            for (px, py) in [(3,1),(4,2),(5,3),(6,3)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill="white", outline="", tags="character")
            for (px, py) in [(13,1),(12,2),(11,3),(10,3)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill="white", outline="", tags="character")
            # 큰 불꽃
            fire_pixels = [
                (0,0),(1,1),(15,0),(14,1),(-1,2),(16,2),
                (0,5),(15,5),(-1,4),(16,4),
                (1,11),(14,11),(0,10),(15,10),
            ]
            for (px, py) in fire_pixels:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill="#FF0000", outline="", tags="character")
            # 연기
            smoke_pixels = [(3,-1),(5,-2),(8,-1),(11,-2),(13,-1)]
            for (px, py) in smoke_pixels:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill="#666666", outline="", tags="character")
        
        # 입 그리기 (감정에 따라 다름)
        if emotion_level == 0:  # 행복 - 활짝 웃는 입
            mouth_pixels = [(6,8),(7,9),(8,9),(9,9),(10,8)]
            for (px, py) in mouth_pixels:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
        elif emotion_level == 1:  # 보통 - 일자 입
            mouth_pixels = [(7,8),(8,8),(9,8)]
            for (px, py) in mouth_pixels:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
        elif emotion_level == 2:  # 걱정 - 삐죽 입
            mouth_pixels = [(6,9),(7,8),(8,8),(9,8),(10,9)]
            for (px, py) in mouth_pixels:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
        elif emotion_level == 3:  # 초조 - 동그란 입 (놀람)
            mouth_pixels = [(7,8),(8,8),(9,8),(7,9),(9,9),(7,10),(8,10),(9,10)]
            for (px, py) in mouth_pixels:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=eye_color, outline="", tags="character")
        elif emotion_level >= 4:  # 화남/폭발 - 톱니 입
            mouth_pixels = [(5,8),(6,9),(7,8),(8,9),(9,8),(10,9),(11,8)]
            mouth_color = "white" if emotion_level == 5 else eye_color
            for (px, py) in mouth_pixels:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=mouth_color, outline="", tags="character")
        
        # 볼터치 (행복~걱정일 때)
        if emotion_level <= 2:
            for (px, py) in [(3,7),(4,7)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=cheek_color, outline="", tags="character")
            for (px, py) in [(12,7),(13,7)]:
                x = cx + (px - 8) * ps
                y = cy + (py - 6) * ps
                canvas.create_rectangle(x, y, x+ps, y+ps, fill=cheek_color, outline="", tags="character")


# ============================================================
# 커스텀 위젯 (Spinbox)
# ============================================================
class CTkSpinbox(ctk.CTkFrame):
    def __init__(self, *args, min_val=0, max_val=100, width=80, height=32, step_size=1, command=None, colors=None, **kwargs):
        super().__init__(*args, width=width, height=height, corner_radius=8, fg_color="#1b2027", **kwargs)
        self.min_val = min_val
        self.max_val = max_val
        self.step_size = step_size
        self.command = command
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        self.entry = ctk.CTkEntry(self, width=width-24, height=height, border_width=0, corner_radius=0,
                                  justify="center", fg_color="transparent", text_color="#e0e6f1")
        self.entry.grid(row=0, column=0, rowspan=2, sticky="nsew", pady=0, padx=0)
        
        self.btn_up = ctk.CTkButton(self, text="▲", width=24, height=height//2, 
                                    command=self.up, font=ctk.CTkFont(size=9), corner_radius=0,
                                    fg_color="transparent", hover_color="#252d36", text_color="#a5abb6")
        self.btn_up.grid(row=0, column=1, sticky="nsew", pady=0, padx=0)
        
        self.btn_down = ctk.CTkButton(self, text="▼", width=24, height=height//2, 
                                      command=self.down, font=ctk.CTkFont(size=9), corner_radius=0,
                                      fg_color="transparent", hover_color="#252d36", text_color="#a5abb6")
        self.btn_down.grid(row=1, column=1, sticky="nsew", pady=0, padx=0)
        
        self.entry.insert(0, str(min_val))

    def up(self):
        try:
            val = int(self.entry.get())
            if val + self.step_size <= self.max_val:
                self.set(val + self.step_size)
        except ValueError:
            pass

    def down(self):
        try:
            val = int(self.entry.get())
            if val - self.step_size >= self.min_val:
                self.set(val - self.step_size)
        except ValueError:
            pass

    def get(self):
        try:
            return self.entry.get()
        except Exception:
            return str(self.min_val)

    def set(self, val):
        self.entry.delete(0, "end")
        self.entry.insert(0, str(val))
        if self.command:
            self.command()

# ============================================================
# 메인 앱 클래스
# ============================================================
class SchedulerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("📚 스마트 과제 마감 스케줄러")
        self.root.geometry("900x720")
        self.root.minsize(800, 650)
        
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.root.configure(bg="#1a1a2e")
        
        self.assignments = load_assignments()
        self._cleanup_expired()  # 시작 시 만료된 과제 자동 정리
        self.animation_frame = 0
        # 애니메이션용: 각 캐릭터 캔버스와 그 감정/기본좌표를 저장
        self.char_canvases = []  # [{"canvas": ..., "emotion": int, "cx": int, "cy": int}]
        
        # 쵸파 이미지 로드 (행복 상태용)
        self._chopper_images = []  # PhotoImage 참조 유지
        try:
            _base_dir = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
            _img_path = os.path.join(_base_dir, "chopper_happy.png")
            _pil_img = Image.open(_img_path).convert("RGBA")
            _pil_img = _pil_img.resize((160, 160), Image.LANCZOS)
            _pil_flipped = _pil_img.transpose(Image.FLIP_LEFT_RIGHT)
            self._chopper_normal = tk.PhotoImage(master=root)
            self._chopper_flipped = tk.PhotoImage(master=root)
            # PIL → PhotoImage 변환
            from PIL import ImageTk
            self._chopper_normal = ImageTk.PhotoImage(_pil_img)
            self._chopper_flipped = ImageTk.PhotoImage(_pil_flipped)
            self._chopper_loaded = True
        except Exception as e:
            print(f"쵸파 이미지 로드 실패: {e}")
            self._chopper_loaded = False
            
        # 보통 상태용 움직이는 GIF (fine chopper.gif) 로드
        self._chopper_fine_gif = []
        try:
            _base_dir = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
            _gif_path = os.path.join(_base_dir, "fine chopper.gif")
            from PIL import ImageSequence, ImageTk
            _gif_img = Image.open(_gif_path)
            for frame in ImageSequence.Iterator(_gif_img):
                frame_resized = frame.convert("RGBA").resize((160, 160), Image.LANCZOS)
                self._chopper_fine_gif.append(ImageTk.PhotoImage(frame_resized))
            self._chopper_fine_loaded = len(self._chopper_fine_gif) > 0
        except Exception as e:
            print(f"쵸파 보통 상태(GIF) 로드 실패: {e}")
            self._chopper_fine_loaded = False

        # 3일 이내 걱정 상태용 우는 쵸파(chopper_crying 폴더) 로드
        self._chopper_crying_frames = []
        try:
            import glob
            import re
            _base_dir = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
            _crying_dir = os.path.join(_base_dir, "chopper_crying")
            if os.path.exists(_crying_dir):
                png_files = glob.glob(os.path.join(_crying_dir, "*.png"))
                
                # 파일명에서 숫자 추출하여 정렬 (예: cc (1).png -> 1)
                def extract_num(f):
                    m = re.search(r'\((0*\d+)\)', os.path.basename(f))
                    return int(m.group(1)) if m else 0
                
                png_files.sort(key=extract_num)
                
                from PIL import ImageTk
                for path in png_files:
                    pil_img = Image.open(path).convert("RGBA")
                    w, h = pil_img.size
                    ratio = min(130/w, 130/h)
                    new_w, new_h = max(1, int(w * ratio)), max(1, int(h * ratio))
                    pil_img = pil_img.resize((new_w, new_h), Image.LANCZOS)
                    self._chopper_crying_frames.append(ImageTk.PhotoImage(pil_img))
                    
            self._chopper_crying_loaded = len(self._chopper_crying_frames) > 0
        except Exception as e:
            print(f"쵸파 우는 상태(PNG) 로드 실패: {e}")
            self._chopper_crying_loaded = False

        # 초조 상태용 (chopper flag transparent.gif) 로드
        self._chopper_flag_gif = []
        try:
            _base_dir = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
            _gif_path = os.path.join(_base_dir, "chopper flag transparent.gif")
            from PIL import ImageSequence, ImageTk
            if os.path.exists(_gif_path):
                _gif_img = Image.open(_gif_path)
                for frame in ImageSequence.Iterator(_gif_img):
                    frame_resized = frame.convert("RGBA").resize((160, 160), Image.LANCZOS)
                    self._chopper_flag_gif.append(ImageTk.PhotoImage(frame_resized))
            self._chopper_flag_loaded = len(self._chopper_flag_gif) > 0
        except Exception as e:
            print(f"초조 상태(GIF) 로드 실패: {e}")
            self._chopper_flag_loaded = False

        # 오늘 마감 상태용 (bomb_explosion.gif) 로드
        self._bomb_gif = []
        try:
            _base_dir = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
            _gif_path = os.path.join(_base_dir, "bomb_explosion.gif")
            from PIL import ImageSequence, ImageTk
            if os.path.exists(_gif_path):
                _gif_img = Image.open(_gif_path)
                for frame in ImageSequence.Iterator(_gif_img):
                    frame_resized = frame.convert("RGBA").resize((160, 160), Image.LANCZOS)
                    self._bomb_gif.append(ImageTk.PhotoImage(frame_resized))
            self._bomb_loaded = len(self._bomb_gif) > 0
        except Exception as e:
            print(f"폭탄 상태(GIF) 로드 실패: {e}")
            self._bomb_loaded = False

        # 마감 지남 상태용 (ace death.gif) 로드
        self._ace_death_gif = []
        try:
            _base_dir = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
            _gif_path = os.path.join(_base_dir, "ace death.gif")
            from PIL import ImageSequence, ImageTk
            if os.path.exists(_gif_path):
                _gif_img = Image.open(_gif_path)
                for frame in ImageSequence.Iterator(_gif_img):
                    frame_resized = frame.convert("RGBA").resize((160, 160), Image.LANCZOS)
                    self._ace_death_gif.append(ImageTk.PhotoImage(frame_resized))
            self._ace_death_loaded = len(self._ace_death_gif) > 0
        except Exception as e:
            print(f"마감지남 상태(GIF) 로드 실패: {e}")
            self._ace_death_loaded = False

        self._notified_keys = set()  # 이미 알림을 보낸 과제 (중복 방지)
        
        # 시작 프로그램 상태 로드 (UI 구성 전 필요)
        self.startup_var = ctk.BooleanVar(value=self._check_autostart())
        
        self._setup_styles()
        self._create_ui()
        self._refresh_list()
        self._animate()
        self._check_notifications()  # 시작 시 알림 체크
        self._schedule_notification_check()  # 30분마다 알림 체크
        
        # 시스템 트레이 아이콘
        self.tray_icon = None
        self.root.protocol('WM_DELETE_WINDOW', self.hide_window)
    
    def _setup_styles(self):
        """UI 스타일 설정"""
        self.colors = {
            "bg_dark": "#0c0e11",
            "bg_card": "#161a1f",
            "bg_input": "#1b2027",
            "accent": "#b5cad4",
            "accent2": "#374952",
            "text": "#e0e6f1",
            "text_dim": "#a5abb6",
            "success": "#00b894",
            "warning": "#fdcb6e",
            "danger": "#ee7d77",
            "critical": "#d63031",
        }
        self.root.configure(bg=self.colors["bg_dark"])
        


    def _create_ui(self):
        """UI 구성"""
        # ---- 타이틀 영역 ----
        title_frame = ctk.CTkFrame(self.root, fg_color="transparent")
        title_frame.pack(fill="x", padx=20, pady=(15, 5))
        
        title_inner = ctk.CTkFrame(title_frame, fg_color="transparent")
        title_inner.pack(side="left", fill="x", expand=True)
        
        ctk.CTkLabel(title_inner, text="📚 스마트 과제 마감 스케줄러",
                     text_color=self.colors["text"],
                     font=ctk.CTkFont(family="Segoe UI", size=26, weight="bold")).pack(side="left")
        
        ctk.CTkLabel(title_inner, text="마감일이 다가오면 캐릭터가 화나요!",
                     text_color=self.colors["text_dim"],
                     font=ctk.CTkFont(family="Segoe UI", size=13)).pack(side="left", padx=(15, 0), pady=(8, 0))
                 
        # 시작프로그램 등록 체크박스
        self.startup_cb = ctk.CTkCheckBox(title_frame, text="💻 시작 프로그램 등록",
                                          variable=self.startup_var,
                                          command=self._toggle_autostart,
                                          text_color=self.colors["text"],
                                          font=ctk.CTkFont(family="Segoe UI", size=13))
        self.startup_cb.pack(side="right", pady=(8, 0))
        
        # ---- 입력 패널 ----
        input_panel = ctk.CTkFrame(self.root, fg_color=self.colors["bg_card"],
                                   border_color=self.colors["accent2"],
                                   border_width=2, corner_radius=10)
        input_panel.pack(fill="x", padx=20, pady=10)
        
        inner = ctk.CTkFrame(input_panel, fg_color="transparent")
        inner.pack(fill="x", padx=15, pady=12)
        
        # 과제명
        ctk.CTkLabel(inner, text="📝 과제명",
                     text_color=self.colors["text"], font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=(0, 10))
        
        self.entry_name = ctk.CTkEntry(inner, font=ctk.CTkFont(family="Segoe UI", size=14),
                                    fg_color=self.colors["bg_input"], text_color=self.colors["text"],
                                    border_width=0, corner_radius=8)
        self.entry_name.grid(row=0, column=1, sticky="ew", padx=5)
        
        # 마감일
        import datetime
        now = datetime.datetime.now()
        cur_year = now.year
        
        ctk.CTkLabel(inner, text="📅 마감일",
                     text_color=self.colors["text"], font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold")).grid(
            row=0, column=2, sticky="w", padx=(20, 10))
        
        date_frame = ctk.CTkFrame(inner, fg_color="transparent")
        date_frame.grid(row=0, column=3, sticky="ew", padx=5)
        
        # 년도
        self.spinbox_year = CTkSpinbox(date_frame, min_val=2024, max_val=2030, width=80, colors=self.colors)
        self.spinbox_year.set(cur_year)
        self.spinbox_year.pack(side="left")
        ctk.CTkLabel(date_frame, text="년", text_color=self.colors["text"], font=ctk.CTkFont(family="Segoe UI", size=13)).pack(side="left", padx=(2,10))
        
        # 월
        self.spinbox_month = CTkSpinbox(date_frame, min_val=1, max_val=12, width=70, colors=self.colors)
        self.spinbox_month.set(now.month)
        self.spinbox_month.pack(side="left")
        ctk.CTkLabel(date_frame, text="월", text_color=self.colors["text"], font=ctk.CTkFont(family="Segoe UI", size=13)).pack(side="left", padx=(2,10))
        
        # 일
        self.spinbox_day = CTkSpinbox(date_frame, min_val=1, max_val=31, width=70, colors=self.colors)
        self.spinbox_day.set(now.day)
        self.spinbox_day.pack(side="left")
        ctk.CTkLabel(date_frame, text="일", text_color=self.colors["text"], font=ctk.CTkFont(family="Segoe UI", size=13)).pack(side="left", padx=(2,5))
        
        # 추가 버튼
        add_btn = ctk.CTkButton(inner, text="➕ 과제 추가", font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
                                fg_color=self.colors["accent2"], hover_color="#4f6672", text_color=self.colors["text"],
                                cursor="hand2", command=self._add_assignment)
        add_btn.grid(row=0, column=4, padx=(15, 0))
        
        inner.columnconfigure(1, weight=1)
        
        # ---- 과제 리스트 (스크롤 가능) ----
        self.scrollable_frame = ctk.CTkScrollableFrame(self.root, fg_color="transparent")
        self.scrollable_frame.pack(fill="both", expand=True, padx=20, pady=(5, 15))
        
        # ---- 하단 상태바 ----
        status_bar = ctk.CTkFrame(self.root, fg_color=self.colors["bg_dark"], corner_radius=0)
        status_bar.pack(fill="x", side="bottom")
        
        self.status_label = ctk.CTkLabel(status_bar, text="과제를 추가해보세요!",
                                      text_color=self.colors["text_dim"], font=ctk.CTkFont(family="Segoe UI", size=12))
        self.status_label.pack(side="left", padx=15, pady=5)
        
        self.clock_label = ctk.CTkLabel(status_bar, text="",
                                     text_color=self.colors["text_dim"], font=ctk.CTkFont(family="Segoe UI", size=12))
        self.clock_label.pack(side="right", padx=15, pady=5)
        
    def _update_clock(self):
        """하단 시계 업데이트"""
        now = datetime.now().strftime("%Y년 %m월 %d일 %H:%M:%S")
        self.clock_label.configure(text=f"🕐 {now}")
        self.root.after(1000, self._update_clock)

    def _get_urgency_color(self, days_left):
        """남은 일수에 따른 색상 반환"""
        if days_left < 0:
            return "#d63031"      # 마감 지남 - 진한 빨강
        elif days_left == 0:
            return "#e17055"      # 오늘 마감 - 빨강
        elif days_left <= 1:
            return "#e74c3c"      # 1일 - 빨강/주황
        elif days_left <= 3:
            return "#f39c12"      # 3일 이내 - 주황
        elif days_left <= 7:
            return "#fdcb6e"      # 7일 이내 - 노랑
        elif days_left <= 14:
            return "#00b894"      # 14일 이내 - 초록
        else:
            return "#0984e3"      # 여유 - 파랑

    def _get_urgency_bg(self, days_left):
        """남은 일수에 따른 배경색 반환"""
        if days_left < 0:
            return "#3d0000"
        elif days_left == 0:
            return "#4a1010"
        elif days_left <= 1:
            return "#3d1515"
        elif days_left <= 3:
            return "#3d2a00"
        elif days_left <= 7:
            return "#2d2a10"
        else:
            return self.colors["bg_card"]

    def _get_character_state(self, days_left):
        """Return the character asset state for the deadline bucket."""
        if days_left < 0:
            return "ace"
        if days_left == 0:
            return "bomb"
        if days_left <= 1:
            return "flag"
        if days_left <= 3:
            return "crying"
        if days_left <= 7:
            return "fine"
        return "happy"

    def _add_assignment(self):
        """과제 추가"""
        name = self.entry_name.get().strip()
        if not name:
            messagebox.showwarning("입력 오류", "과제명을 입력해주세요!")
            return
        
        try:
            year = int(self.spinbox_year.get())
            month = int(self.spinbox_month.get())
            day = int(self.spinbox_day.get())
            deadline = datetime(year, month, day)
            deadline_str = deadline.strftime("%Y-%m-%d")
        except ValueError:
            messagebox.showwarning("입력 오류", "올바른 날짜를 입력해주세요!")
            return
        
        assignment = {
            "name": name,
            "deadline": deadline_str,
            "created": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "completed": False
        }
        
        self.assignments.append(assignment)
        save_assignments(self.assignments)
        
        self.entry_name.delete(0, tk.END)
        self._refresh_list()
        self.status_label.configure(text=f"✅ '{name}' 과제가 추가되었습니다!")

    def _delete_assignment(self, index):
        """과제 삭제"""
        name = self.assignments[index]["name"]
        if messagebox.askyesno("삭제 확인", f"'{name}' 과제를 삭제할까요?"):
            self.assignments.pop(index)
            save_assignments(self.assignments)
            self._refresh_list()
            self.status_label.configure(text=f"🗑️ '{name}' 과제가 삭제되었습니다.")

    def _toggle_complete(self, index):
        """과제 완료 토글"""
        self.assignments[index]["completed"] = not self.assignments[index]["completed"]
        save_assignments(self.assignments)
        self._refresh_list()
        
        name = self.assignments[index]["name"]
        if self.assignments[index]["completed"]:
            self.status_label.configure(text=f"🎉 '{name}' 과제 완료!")
        else:
            self.status_label.configure(text=f"↩️ '{name}' 과제가 미완료로 변경됨")

    def _refresh_list(self):
        """과제 리스트 새로고침"""
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        
        self.char_canvases = []
        
        if not self.assignments:
            empty_frame = ctk.CTkFrame(self.scrollable_frame, fg_color="transparent")
            empty_frame.pack(fill="x", pady=50)
            ctk.CTkLabel(empty_frame, text="📋 등록된 과제가 없습니다",
                     text_color=self.colors["text_dim"],
                     font=ctk.CTkFont(family="Segoe UI", size=18)).pack()
            ctk.CTkLabel(empty_frame, text="위에서 과제를 추가해보세요!",
                     text_color=self.colors["text_dim"],
                     font=ctk.CTkFont(family="Segoe UI", size=13)).pack(pady=(5, 0))
            return
            
        sorted_indices = sorted(range(len(self.assignments)),
            key=lambda i: (
                self.assignments[i].get("completed", False),
                datetime.strptime(self.assignments[i]["deadline"], "%Y-%m-%d")
            ))
        
        now = datetime.now()
        
        for idx in sorted_indices:
            a = self.assignments[idx]
            deadline = datetime.strptime(a["deadline"], "%Y-%m-%d")
            delta = (deadline - now).total_seconds() / 86400
            days_left = math.ceil(delta)
            
            is_completed = a.get("completed", False)
            
            if is_completed:
                card_bg = "#1a2a1a"
                accent_color = self.colors["success"]
            else:
                card_bg = self._get_urgency_bg(days_left)
                accent_color = self._get_urgency_color(days_left)
            
            emotion = DotCharacter.get_emotion_level(days_left) if not is_completed else 0
            character_state = self._get_character_state(days_left) if not is_completed else "complete"
            
            card = ctk.CTkFrame(self.scrollable_frame, fg_color=card_bg,
                                border_color=accent_color, border_width=2, corner_radius=10)
            card.pack(fill="x", pady=5, padx=5)
            
            # 모든 캐릭터 캔버스를 동일 크기(140x140)로 통일
            _is_chopper = (not is_completed and emotion == 0 and self._chopper_loaded)
            char_canvas = tk.Canvas(card, width=140, height=140,
                                     bg=card_bg, highlightthickness=0)
            char_canvas.pack(side="left", padx=(15, 10), pady=10)
            
            base_cx, base_cy = 70, 65
            if not is_completed:
                _img_cy = 70
                if emotion == 0 and self._chopper_loaded:
                    _img_cy = 55
                    char_canvas.create_image(70, _img_cy, image=self._chopper_normal, tags="character")
                elif emotion == 1 and getattr(self, '_chopper_fine_loaded', False):
                    _img_cy = 55
                    char_canvas.create_image(70, _img_cy, image=self._chopper_fine_gif[0], tags="character")
                elif emotion == 2 and getattr(self, '_chopper_crying_loaded', False):
                    _img_cy = 70
                    char_canvas.create_image(70, _img_cy, image=self._chopper_crying_frames[0], tags="character")
                elif character_state == "flag" and getattr(self, '_chopper_flag_loaded', False):
                    _img_cy = 65
                    char_canvas.create_image(70, _img_cy, image=self._chopper_flag_gif[0], tags="character")
                elif character_state == "bomb" and getattr(self, '_bomb_loaded', False):
                    _img_cy = 70
                    char_canvas.create_image(70, _img_cy, image=self._bomb_gif[0], tags="character")
                elif character_state == "ace" and getattr(self, '_ace_death_loaded', False):
                    _img_cy = 70
                    char_canvas.create_image(70, _img_cy, image=self._ace_death_gif[0], tags="character")
                else:
                    DotCharacter.draw_character(char_canvas, emotion, base_cx, base_cy, scale=2.0)
                self.char_canvases.append({
                    "canvas": char_canvas,
                    "emotion": emotion,
                    "cx": base_cx,
                    "cy": base_cy,
                    "bg": card_bg,
                    "state": character_state,
                    "img_cx": 70,
                    "img_cy": _img_cy
                })
            else:
                char_canvas.create_text(70, 70, text="✅",
                                        font=("Segoe UI", 36), fill=self.colors["success"])
            
            info_frame = ctk.CTkFrame(card, fg_color="transparent")
            info_frame.pack(side="left", fill="both", expand=True, padx=10, pady=10)
            
            name_text = a["name"]
            if is_completed:
                name_text = f"✅ {name_text}"
            
            name_fg = self.colors["text"] if not is_completed else self.colors["success"]
            ctk.CTkLabel(info_frame, text=name_text, text_color=name_fg,
                     font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"), anchor="w", justify="left").pack(anchor="w")
            
            deadline_text = f"📅 마감: {a['deadline']}"
            ctk.CTkLabel(info_frame, text=deadline_text, text_color=self.colors["text_dim"],
                     font=ctk.CTkFont(family="Segoe UI", size=13), anchor="w", justify="left").pack(anchor="w", pady=(2, 0))
            
            if is_completed:
                remain_text = "🎉 완료!"
                remain_fg = self.colors["success"]
            elif days_left < 0:
                remain_text = f"⚠️ 마감 {abs(days_left)}일 지남!!!"
                remain_fg = self.colors["critical"]
            elif days_left == 0:
                remain_text = "🔥 오늘이 마감일!!!"
                remain_fg = self.colors["danger"]
            elif days_left == 1:
                remain_text = "⏰ 내일 마감!"
                remain_fg = self.colors["danger"]
            elif days_left <= 3:
                remain_text = f"😰 {days_left}일 남음"
                remain_fg = self.colors["warning"]
            elif days_left <= 7:
                remain_text = f"📌 {days_left}일 남음"
                remain_fg = self.colors["warning"]
            else:
                remain_text = f"📆 {days_left}일 남음"
                remain_fg = self.colors["success"]
            
            ctk.CTkLabel(info_frame, text=remain_text, text_color=remain_fg,
                     font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"), anchor="w", justify="left").pack(anchor="w", pady=(2, 0))
            
            if not is_completed:
                emo = DotCharacter.EMOTIONS[emotion]
                ctk.CTkLabel(info_frame, text=f"캐릭터: {emo['name']} - {emo['desc']}",
                         text_color=self.colors["text_dim"], font=ctk.CTkFont(family="Segoe UI", size=12), anchor="w", justify="left").pack(anchor="w", pady=(2, 0))
            
            btn_frame = ctk.CTkFrame(card, fg_color="transparent")
            btn_frame.pack(side="right", padx=15, pady=15)
            
            complete_text = "↩️ 취소" if is_completed else "✅ 완료"
            complete_btn = ctk.CTkButton(btn_frame, text=complete_text,
                                      font=ctk.CTkFont(family="Segoe UI", size=13), width=80,
                                      fg_color=self.colors["success"] if not is_completed else self.colors["bg_input"],
                                      hover_color="#008f73" if not is_completed else "#0a2649",
                                      cursor="hand2", command=lambda i=idx: self._toggle_complete(i))
            complete_btn.pack(pady=(0, 6))
            
            del_btn = ctk.CTkButton(btn_frame, text="🗑️ 삭제",
                                 font=ctk.CTkFont(family="Segoe UI", size=13), width=80,
                                 fg_color=self.colors["critical"], hover_color="#b82626",
                                 cursor="hand2", command=lambda i=idx: self._delete_assignment(i))
            del_btn.pack()
        
        total = len(self.assignments)
        completed = sum(1 for a in self.assignments if a.get("completed", False))
        urgent = sum(1 for a in self.assignments 
                     if not a.get("completed", False) and
                     (datetime.strptime(a["deadline"], "%Y-%m-%d") - now).days <= 3)
        
        self.status_label.configure(
            text=f"📊 전체: {total}개 | ✅ 완료: {completed}개 | 🔥 긴급: {urgent}개")

    def _cleanup_expired(self):
        """만료된 과제 자동 삭제
        - 완료된 과제: 마감일 다음날 삭제
        - 미완료 과제: 마감일 2일 후 삭제
        """
        now = datetime.now()
        before_count = len(self.assignments)
        
        remaining = []
        for a in self.assignments:
            deadline = datetime.strptime(a["deadline"], "%Y-%m-%d")
            days_past = (now - deadline).days  # 마감일로부터 지난 일수
            
            is_completed = a.get("completed", False)
            
            if is_completed and days_past >= 1:
                # 완료된 과제: 마감일 다음날 삭제
                continue
            elif not is_completed and days_past >= 2:
                # 미완료 과제: 마감일 2일 후 삭제
                continue
            else:
                remaining.append(a)
        
        removed = before_count - len(remaining)
        if removed > 0:
            self.assignments = remaining
            save_assignments(self.assignments)
    
    def _animate(self):
        """애니메이션 루프 (캐릭터 떨림 효과)"""
        import random
        self.animation_frame += 1
        t = self.animation_frame
        
        for info in self.char_canvases:
            try:
                canvas = info["canvas"]
                emotion = info["emotion"]
                character_state = info.get("state")
                base_cx = info["cx"]
                base_cy = info["cy"]

                if character_state == "flag" and getattr(self, '_chopper_flag_loaded', False):
                    canvas.delete("character")
                    frame_idx = self.animation_frame % len(self._chopper_flag_gif)
                    img_cx = info.get("img_cx", 70)
                    img_cy = info.get("img_cy", 65)
                    canvas.create_image(img_cx, img_cy, image=self._chopper_flag_gif[frame_idx], tags="character")
                    continue
                elif character_state == "bomb" and getattr(self, '_bomb_loaded', False):
                    canvas.delete("character")
                    frame_idx = (self.animation_frame // 2) % len(self._bomb_gif)
                    img_cx = info.get("img_cx", 70)
                    img_cy = info.get("img_cy", 70)
                    canvas.create_image(img_cx, img_cy, image=self._bomb_gif[frame_idx], tags="character")
                    continue
                elif character_state == "ace" and getattr(self, '_ace_death_loaded', False):
                    canvas.delete("character")
                    frame_idx = (self.animation_frame // 2) % len(self._ace_death_gif)
                    img_cx = info.get("img_cx", 70)
                    img_cy = info.get("img_cy", 70)
                    canvas.create_image(img_cx, img_cy, image=self._ace_death_gif[frame_idx], tags="character")
                    continue
                
                # 감정 레벨에 따라 움직임 강도/패턴 결정
                if emotion == 0 and self._chopper_loaded:
                    # 행복: 쵸파 이미지 좌우 반전 번갈아 (걷는 효과)
                    canvas.delete("character")
                    use_flipped = (self.animation_frame // 6) % 2 == 1  # ~0.5초마다 반전
                    offset_y = int(math.sin(t * 0.15) * 2)
                    img = self._chopper_flipped if use_flipped else self._chopper_normal
                    img_cx = info.get("img_cx", 40)
                    img_cy = info.get("img_cy", 40)
                    canvas.create_image(img_cx, img_cy + offset_y, image=img, tags="character")
                    continue
                elif emotion == 0:
                    # 행복: 부드럽게 위아래로 통통 바운스
                    offset_x = 0
                    offset_y = int(math.sin(t * 0.15) * 2)
                elif emotion == 1 and getattr(self, '_chopper_fine_loaded', False):
                    # 보통 상태: GIF 애니메이션 프레임 순차 재생
                    canvas.delete("character")
                    frame_idx = self.animation_frame % len(self._chopper_fine_gif)
                    img_cx = info.get("img_cx", 40)
                    img_cy = info.get("img_cy", 40)
                    canvas.create_image(img_cx, img_cy, image=self._chopper_fine_gif[frame_idx], tags="character")
                    continue
                elif emotion == 2 and getattr(self, '_chopper_crying_loaded', False):
                    # 걱정 상태: 폴더 PNG 시퀀스 재생
                    canvas.delete("character")
                    frame_idx = self.animation_frame % len(self._chopper_crying_frames)
                    img_cx = info.get("img_cx", 40)
                    img_cy = info.get("img_cy", 40)
                    canvas.create_image(img_cx, img_cy, image=self._chopper_crying_frames[frame_idx], tags="character")
                    continue
                elif emotion == 3 and getattr(self, '_chopper_flag_loaded', False):
                    # 초조 상태: GIF 재생
                    canvas.delete("character")
                    frame_idx = self.animation_frame % len(self._chopper_flag_gif)
                    img_cx = info.get("img_cx", 70)
                    img_cy = info.get("img_cy", 65)
                    canvas.create_image(img_cx, img_cy, image=self._chopper_flag_gif[frame_idx], tags="character")
                    continue
                elif emotion == 4 and getattr(self, '_bomb_loaded', False):
                    # 오늘 마감: 폭탄 GIF 재생
                    canvas.delete("character")
                    frame_idx = (self.animation_frame // 2) % len(self._bomb_gif)
                    img_cx = info.get("img_cx", 70)
                    img_cy = info.get("img_cy", 70)
                    canvas.create_image(img_cx, img_cy, image=self._bomb_gif[frame_idx], tags="character")
                    continue
                elif emotion == 5 and getattr(self, '_ace_death_loaded', False):
                    # 마감 지남: ace death GIF 재생
                    canvas.delete("character")
                    frame_idx = (self.animation_frame // 2) % len(self._ace_death_gif)
                    img_cx = info.get("img_cx", 70)
                    img_cy = info.get("img_cy", 70)
                    canvas.create_image(img_cx, img_cy, image=self._ace_death_gif[frame_idx], tags="character")
                    continue
                elif emotion == 1:
                    # 보통: 아주 미세하게 좌우 흔들림
                    offset_x = int(math.sin(t * 0.1) * 1)
                    offset_y = 0
                elif emotion == 2:
                    # 걱정: 약간 떨리듯 좌우 흔들
                    offset_x = int(math.sin(t * 0.3) * 2)
                    offset_y = int(math.cos(t * 0.2) * 1)
                elif emotion == 3:
                    # 초조: 빠르게 좌우 떨림 + 위아래
                    offset_x = int(math.sin(t * 0.6) * 3)
                    offset_y = int(math.cos(t * 0.5) * 2)
                elif emotion == 4:
                    # 화남: 격렬하게 부들부들 떨림
                    offset_x = random.randint(-3, 3)
                    offset_y = random.randint(-2, 2)
                else:
                    # 폭발(5): 극심한 진동 + 커졌다 작아졌다
                    offset_x = random.randint(-5, 5)
                    offset_y = random.randint(-4, 4)
                
                # 캐릭터를 새 위치에 다시 그리기
                DotCharacter.draw_character(
                    canvas, emotion,
                    base_cx + offset_x,
                    base_cy + offset_y,
                    scale=2.0
                )
            except tk.TclError:
                # 캔버스가 이미 파괴된 경우 무시
                pass
        
        # 매 30초마다 리스트 새로고침 + 만료 과제 정리
        if self.animation_frame % 300 == 0:
            self._cleanup_expired()
            self._refresh_list()
        
        # 약 80ms 간격으로 애니메이션 (~12fps)
        self.root.after(80, self._animate)

    def _check_notifications(self):
        """마감 2일 전~당일인 과제에 대해 Windows 알림 표시"""
        now = datetime.now()
        
        for a in self.assignments:
            if a.get("completed", False):
                continue
            
            deadline = datetime.strptime(a["deadline"], "%Y-%m-%d")
            days_left = (deadline - now).days
            
            # 마감 2일 전부터 당일까지 알림
            if days_left < 0 or days_left > 2:
                continue
            
            # 중복 알림 방지 (과제명+마감일 조합으로 체크)
            notify_key = f"{a['name']}_{a['deadline']}"
            if notify_key in self._notified_keys:
                continue
            self._notified_keys.add(notify_key)
            
            # 알림 메시지 구성
            if days_left == 0:
                title = "🔥 오늘 마감!"
                msg = f"'{a['name']}' 과제가 오늘까지입니다! 지금 바로 마무리하세요!"
            elif days_left == 1:
                title = "⏰ 내일 마감!"
                msg = f"'{a['name']}' 과제가 내일까지입니다! 서두르세요!"
            else:
                title = "📌 마감 임박"
                msg = f"'{a['name']}' 과제 마감이 {days_left}일 남았습니다. 준비하세요!"
            
            try:
                toast = Notification(
                    app_id="스마트 과제 마감 스케줄러",
                    title=title,
                    msg=msg,
                    duration="long"
                )
                toast.set_audio(audio.Default, loop=False)
                toast.show()
            except Exception:
                pass  # 알림 실패 시 무시
    
    def _schedule_notification_check(self):
        """30분마다 알림을 다시 체크합니다."""
        self._notified_keys.clear()  # 30분마다 알림 초기화
        self._check_notifications()
        # 30분 = 1,800,000ms
        self.root.after(1800000, self._schedule_notification_check)

    # --------------------------------------------------------
    # 시작 프로그램 등록 기능 (레지스트리 조작)
    # --------------------------------------------------------
    def _get_autostart_cmd(self):
        if getattr(sys, 'frozen', False):
            return f'"{sys.executable}"'
        else:
            return f'"{sys.executable}" "{os.path.abspath(__file__)}"'

    def _check_autostart(self):
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_READ)
            value, _ = winreg.QueryValueEx(key, "SmartScheduler")
            winreg.CloseKey(key)
            return value == self._get_autostart_cmd()
        except FileNotFoundError:
            return False

    def _toggle_autostart(self):
        enable = self.startup_var.get()
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE)
            if enable:
                winreg.SetValueEx(key, "SmartScheduler", 0, winreg.REG_SZ, self._get_autostart_cmd())
                messagebox.showinfo("설정 완료", "시작 프로그램으로 등록되었습니다.\nPC가 켜질 때 자동 실행됩니다.")
            else:
                try:
                    winreg.DeleteValue(key, "SmartScheduler")
                except FileNotFoundError:
                    pass
                messagebox.showinfo("설정 완료", "시작 프로그램 등록이 해제되었습니다.")
            winreg.CloseKey(key)
        except Exception as e:
            messagebox.showerror("오류", f"시작 프로그램 설정 중 오류가 발생했습니다:\n{e}")
            self.startup_var.set(not enable) # 원상복구

    # --------------------------------------------------------
    # 시스템 트레이 기능
    # --------------------------------------------------------
    def create_image(self):
        # 64x64 크기의 간단한 아이콘 이미지 생성
        image = Image.new('RGB', (64, 64), color=(26, 26, 46))
        draw = ImageDraw.Draw(image)
        draw.rectangle((16, 16, 48, 48), fill=(233, 69, 96)) # 빨간색 사각형
        draw.rectangle((24, 24, 40, 40), fill=(255, 255, 255)) # 내부 흰색 사각형
        return image

    def hide_window(self):
        self.root.withdraw() # 메인 창 숨기기
        if self.tray_icon is None:
            image = self.create_image()
            menu = pystray.Menu(
                pystray.MenuItem("열기", self.show_window, default=True),
                pystray.MenuItem("종료", self.quit_window)
            )
            self.tray_icon = pystray.Icon("SmartScheduler", image, "스마트 과제 마감 스케줄러", menu)
            # 블로킹되지 않게 쓰레드로 실행
            threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def show_window(self, icon=None, item=None):
        if self.tray_icon:
            self.tray_icon.stop()
            self.tray_icon = None
        self.root.after(0, self.root.deiconify) # 창 다시 보이기
        self.root.after(50, self.root.lift)
        self.root.after(50, self.root.focus_force)


    def quit_window(self, icon, item):
        if self.tray_icon:
            self.tray_icon.stop()
        self.root.quit()

# ============================================================
# 실행
# ============================================================
if __name__ == "__main__":
    import socket
    PORT = 61234
    
    # 이미 실행 중인 인스턴스 확인 (소켓 통신)
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.5)
            s.connect(('127.0.0.1', PORT))
            s.sendall(b"SHOW") # 실행 중인 인스턴스에 창을 띄우라는 메시지 전송
        sys.exit(0) # 메시지 전송 후 현재 프로세스 종료
    except OSError:
        pass # 연결 실패 (최초 실행)
        
    root = ctk.CTk()
    
    # 앱 아이콘 설정 시도 (없으면 무시)
    try:
        root.iconbitmap(default="")
    except:
        pass
    
    app = SchedulerApp(root)
    
    # 다른 앱 인스턴스에서 보내는 띄우기 요청 대기 (IPC 서버)
    def ipc_listener():
        # 이미 사용중인 포트 에러 방지
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
                server.bind(('127.0.0.1', PORT))
                server.listen()
                while True:
                    try:
                        conn, _ = server.accept()
                        with conn:
                            data = conn.recv(1024)
                            if data == b"SHOW":
                                # 메인 스레드에서 창 띄우기 실행
                                root.after(0, app.show_window)
                    except Exception:
                        pass
        except OSError:
            pass

    threading.Thread(target=ipc_listener, daemon=True).start()
    
    root.mainloop()
