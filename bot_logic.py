import time
import random
import pytesseract
import cv2
import numpy as np
import pydirectinput
from PIL import ImageGrab
import config
from datetime import datetime
import pyautogui
import config_vision
import win32api
import win32con
import os

class MetinBot:
    def __init__(self):
        # Konfiguracja ścieżki do Tesseract
        pytesseract.pytesseract.tesseract_cmd = config.TESSERACT_CMD
        self.replied_history = {} # Słownik: {nick: timestamp}
        self.window_cooldowns = {} # Słownik: {window_id: timestamp}
        self.conversations = {}
        self.busy_window = None
        self.busy_window_rect = None
        
    def human_delay(self, min_time, max_time):
        time.sleep(random.uniform(min_time, max_time))

    def log_action(self, message):
        """Zapisuje logi do pliku i wypisuje na konsolę"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}"
        print(log_entry)
        try:
            with open("bot_logs.txt", "a", encoding="utf-8") as f:
                f.write(log_entry + "\n")
        except Exception as e:
            print(f"Błąd zapisu logu: {e}")

    def check_envelope(self, window_rect, window_id):
        """Sprawdza czy koperta jest widoczna w danym oknie"""
        # Sprawdź cooldown dla tego okna
        if window_id in self.window_cooldowns:
            if time.time() - self.window_cooldowns[window_id] < 10: # 10 sekund cooldownu
                return False
        if self.busy_window is not None and self.busy_window != window_id:
            return False

        x, y, _, _ = window_rect
        env_rel_x, env_rel_y = config.ENVELOPE_POS
        
        # Oblicz absolutne współrzędne
        abs_x = x + env_rel_x
        abs_y = y + env_rel_y
        
        # Pobierz kolor piksela (lub małego obszaru 3x3 dla pewności)
        # ImageGrab.grab(bbox) zwraca obraz RGB
        bbox = (abs_x, abs_y, abs_x + 5, abs_y + 5) # Zwiększono obszar do 5x5
        try:
            img = ImageGrab.grab(bbox=bbox)
            # Konwersja na numpy array
            img_np = np.array(img)
            
            # Oblicz średni kolor w tym obszarze
            avg_color = np.mean(img_np, axis=(0, 1))
            
            # Debugowanie (opcjonalne - można wyłączyć w produkcji)
            # print(f"[DEBUG] Kolor w oknie {window_id}: {avg_color}")

            # Sprawdź czy średni kolor jest jasny (biały)
            if np.all(avg_color > config.ENVELOPE_COLOR_THRESHOLD):
                self.log_action(f"[DETEKCJA] Wykryto kopertę w oknie {window_id} (Kolor: {avg_color})")
                return True
        except Exception as e:
            self.log_action(f"[BŁĄD] Nie udało się sprawdzić piksela: {e}")
            
        return False

    def read_chat(self, window_rect):
        """Robi zrzut czatu i odczytuje tekst"""
        x, y, _, _ = window_rect
        chat_x, chat_y, chat_w, chat_h = config.CHAT_REGION
        
        abs_bbox = (x + chat_x, y + chat_y, x + chat_x + chat_w, y + chat_y + chat_h)
        
        try:
            # Zrzut ekranu
            img = ImageGrab.grab(bbox=abs_bbox)
            
            # Przetwarzanie obrazu dla lepszego OCR
            img_np = np.array(img)
            gray = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY)
            
            # Progowanie (Thresholding) - zamiana na czarno-biały
            # Wartości trzeba dobrać eksperymentalnie, tu zakładamy ciemny tekst na jasnym tle lub odwrotnie
            # Metin2 ma często biały tekst na ciemnym tle
            _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY_INV)
            
            # OCR
            # --psm 6 zakłada blok tekstu
            text = pytesseract.image_to_string(thresh, lang='pol', config='--psm 6')
            self.log_action(f"[OCR] Odczytany tekst:\n{text}")
            return text.strip()
        except Exception as e:
            self.log_action(f"[BŁĄD] OCR nieudany: {e}")
            return ""

    def generate_response(self, text):
        text_lower = text.lower()
        for keyword, responses in config.RESPONSES.items():
            if keyword in text_lower:
                r = random.choice(responses)
                return r[:20]
        r = random.choice(config.DEFAULT_RESPONSES)
        return r[:20]
    
    def parse_nick_and_message(self, text):
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        if not lines:
            return None, text.strip()
        first = lines[0]
        if ":" in first:
            parts = first.split(":", 1)
            nick = parts[0].strip()
            msg = parts[1].strip()
            return nick, msg
        return None, text.strip()
    
    def should_respond(self, nick, msg):
        if not nick:
            return True
        now = time.time()
        ttl = config.CONVO_TTL_MINUTES * 60
        conv = self.conversations.get(nick)
        if not conv:
            self.conversations[nick] = {"last_ts": now, "last_msg": msg}
            return True
        if now - conv["last_ts"] > ttl:
            self.conversations[nick] = {"last_ts": now, "last_msg": msg}
            return True
        if msg and msg != conv.get("last_msg"):
            self.conversations[nick] = {"last_ts": now, "last_msg": msg}
            return True
        return False

    def type_message(self, message):
        """Wpisuje wiadomość znak po znaku"""
        for char in message:
            pydirectinput.write(char)
            # Bardzo krótkie losowe opóźnienie między znakami
            time.sleep(random.uniform(*config.DELAY_TYPE))
        
        pydirectinput.press('enter')
    
    def find_chat_window(self):
        try:
            rect = self.cv_locate_on_screen(config_vision.CHAT_HEADER_IMG, 0.65)
            if rect:
                self.log_action(f"Znaleziono okno czatu w: {rect}")
                return rect
            rect2 = self.cv_locate_on_screen(config_vision.SEND_BUTTON_IMG, 0.65)
            if rect2:
                self.log_action(f"Znaleziono okno czatu (send) w: {rect2}")
                return rect2
        except Exception as e:
            self.log_action(f"Błąd szukania okna czatu: {e}")
            pass
        return None
    
    def cv_locate_on_screen(self, template_path, threshold=0.7):
        try:
            if not template_path or not os.path.exists(template_path):
                return None
            screen = ImageGrab.grab(all_screens=True)
            scr_np = np.array(screen)
            scr_gray = cv2.cvtColor(scr_np, cv2.COLOR_RGB2GRAY)
            tpl = cv2.imread(template_path, cv2.IMREAD_GRAYSCALE)
            if tpl is None:
                return None
            h0, w0 = tpl.shape[:2]
            best = None
            best_val = 0.0
            scales = [0.8, 0.9, 1.0, 1.1, 1.2]
            for s in scales:
                tw = max(1, int(w0 * s))
                th = max(1, int(h0 * s))
                tpl_s = cv2.resize(tpl, (tw, th), interpolation=cv2.INTER_AREA if s < 1.0 else cv2.INTER_LINEAR)
                res = cv2.matchTemplate(scr_gray, tpl_s, cv2.TM_CCOEFF_NORMED)
                min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)
                if max_val > best_val and max_val >= threshold:
                    best_val = max_val
                    x1, y1 = max_loc
                    best = (x1, y1, tw, th)
            return best
        except Exception:
            return None
    
    def cv_locate_in_region(self, template_path, region, threshold=0.7):
        try:
            if not template_path or not os.path.exists(template_path):
                return None
            x1, y1, w, h = region
            x2 = x1 + w
            y2 = y1 + h
            screen = ImageGrab.grab(bbox=(x1, y1, x2, y2))
            scr_np = np.array(screen)
            scr_gray = cv2.cvtColor(scr_np, cv2.COLOR_RGB2GRAY)
            tpl = cv2.imread(template_path, cv2.IMREAD_GRAYSCALE)
            if tpl is None:
                return None
            h0, w0 = tpl.shape[:2]
            best = None
            best_val = 0.0
            scales = [0.9, 1.0, 1.1]
            for s in scales:
                tw = max(1, int(w0 * s))
                th = max(1, int(h0 * s))
                tpl_s = cv2.resize(tpl, (tw, th), interpolation=cv2.INTER_AREA if s < 1.0 else cv2.INTER_LINEAR)
                res = cv2.matchTemplate(scr_gray, tpl_s, cv2.TM_CCOEFF_NORMED)
                min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)
                if max_val > best_val and max_val >= threshold:
                    best_val = max_val
                    rx, ry = max_loc
                    best = (x1 + rx, y1 + ry, tw, th)
            return best
        except Exception:
            return None
    
    def get_predicted_chat_rects(self, window_rect):
        x, y, w, h = window_rect
        sx, sy = config_vision.CHAT_START_OFFSET
        dx, dy = config_vision.CHAT_STEP
        cw, ch = config_vision.CHAT_SIZE
        rects = []
        for i in range(config_vision.CHAT_POSITIONS):
            rx = x + sx + i * dx
            ry = y + sy + i * dy
            rects.append((rx, ry, cw, ch))
        return rects
    
    def is_chat_open(self, window_rect):
        preds = self.get_predicted_chat_rects(window_rect)
        for r in preds:
            found = self.cv_locate_in_region(config_vision.CHAT_HEADER_IMG, r, 0.6)
            if found:
                return found
        found_full = self.cv_locate_on_screen(config_vision.CHAT_HEADER_IMG, 0.6)
        return found_full
    
    def ensure_chat_closed(self, window_rect, chat_location=None):
        loc = chat_location if chat_location else self.is_chat_open(window_rect)
        if not loc:
            return True
        r = loc
        rx, ry, rw, rh = r
        sw = int(config_vision.CHAT_X_SIZE[0] + 2 * config_vision.CHAT_X_SEARCH_PAD)
        sh = int(config_vision.CHAT_X_SIZE[1] + 2 * config_vision.CHAT_X_SEARCH_PAD)
        sx1 = int(rx + rw - sw)
        sy1 = int(ry)
        region_top_right = (sx1, sy1, sw, sh)
        found_x = self.cv_locate_in_region(config_vision.CLOSE_BUTTON_IMG, region_top_right, config_vision.CHAT_X_THRESHOLD)
        if not found_x:
            found_x = self.cv_locate_in_region(config_vision.CLOSE_BUTTON_IMG, r, max(0.75, config_vision.CHAT_X_THRESHOLD - 0.05))
        if not found_x:
            found_x = self.cv_locate_on_screen(config_vision.CLOSE_BUTTON_IMG, max(0.85, config_vision.CHAT_X_THRESHOLD))
        if found_x:
            cx = int(found_x[0] + found_x[2] / 2)
            cy = int(found_x[1] + found_x[3] / 2)
        else:
            if hasattr(config_vision, "CHAT_CLOSE_REL"):
                cx = int(r[0] + (r[2] * config_vision.CHAT_CLOSE_REL[0]))
                cy = int(r[1] + (r[3] * config_vision.CHAT_CLOSE_REL[1]))
            else:
                offx, offy = config_vision.CHAT_CLOSE_OFFSET
                cx = r[0] + offx
                cy = r[1] + offy
        self.strong_click(cx, cy)
        pydirectinput.click(x=cx, y=cy)
        self.human_delay(0.2, 0.4)
        return True
    

    def handle_interaction(self, window_rect, window_id):
        """Obsługuje całą interakcję: kliknięcie, czytanie, odpisanie, zamknięcie"""
        x, y, _, _ = window_rect
        self.busy_window = window_id
        self.busy_window_rect = window_rect
        center_x = x + config.WINDOW_SIZE[0] // 2
        center_y = y + config.WINDOW_SIZE[1] // 2
        try:
            self.strong_click(center_x, center_y)
            self.human_delay(0.1, 0.2)
        except Exception:
            pass
        env_x, env_y = config.ENVELOPE_POS
        chat_location = None
        offsets = [(0,0), (2,0), (-2,0), (0,2), (0,-2)]
        try:
            for dx, dy in offsets:
                click_x = x + env_x + dx
                click_y = y + env_y + dy
                self.strong_click(click_x, click_y)
                pydirectinput.click(x=click_x, y=click_y)
                self.log_action(f"Kliknięto w kopertę w oknie {window_id} ({click_x},{click_y})")
                self.human_delay(0.4, 0.8)
                preds = self.get_predicted_chat_rects(window_rect)
                found = None
                for r in preds:
                    found = self.cv_locate_in_region(config_vision.CHAT_HEADER_IMG, r, 0.6)
                    if found:
                        break
                chat_location = found if found else self.find_chat_window()
                if chat_location:
                    break
            if not chat_location:
                self.log_action("[OSTRZEŻENIE] Nie wykryto okna czatu po kliknięciach! Przerywam.")
                return
            chat_x, chat_y, _, _ = chat_location
            text_off_x, text_off_y, text_w, text_h = config_vision.CHAT_TEXT_AREA_OFFSET
            text_area = (chat_x + text_off_x, chat_y + text_off_y, text_w, text_h)
            grab_bbox = (text_area[0], text_area[1], text_area[0] + text_area[2], text_area[1] + text_area[3])
            incoming_text = ""
            try:
                img = ImageGrab.grab(bbox=grab_bbox)
                img_np = np.array(img)
                gray = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY)
                _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY_INV)
                incoming_text = pytesseract.image_to_string(thresh, lang='pol', config='--psm 6').strip()
                self.log_action(f"[OCR] Odczytany tekst: {incoming_text}")
            except Exception as e:
                self.log_action(f"[BŁĄD] OCR: {e}")
            nick, msg = self.parse_nick_and_message(incoming_text)
            if not self.should_respond(nick, msg):
                self.window_cooldowns[window_id] = time.time()
                return
            btn = self.cv_locate_in_region(config_vision.SEND_BUTTON_IMG, chat_location, 0.6)
            if not btn:
                btn = self.cv_locate_on_screen(config_vision.SEND_BUTTON_IMG, 0.6)
            if btn:
                bx = int(btn[0] + btn[2] / 2)
                by = int(btn[1] + btn[3] / 2)
                self.strong_click(bx, by)
                pydirectinput.click(x=bx, y=by)
                self.human_delay(0.2, 0.4)
            if hasattr(config_vision, "CHAT_INPUT_REL"):
                base_inp_x = int(chat_x + (chat_location[2] * config_vision.CHAT_INPUT_REL[0]))
                base_inp_y = int(chat_y + (chat_location[3] * config_vision.CHAT_INPUT_REL[1]))
            else:
                inp_off_x, inp_off_y = config_vision.CHAT_INPUT_OFFSET
                base_inp_x = chat_x + inp_off_x
                base_inp_y = chat_y + inp_off_y
            self.strong_click(base_inp_x, base_inp_y)
            pydirectinput.click(x=base_inp_x, y=base_inp_y)
            response = self.generate_response(incoming_text)
            self.human_delay(*config.DELAY_READING)
            self.type_message(response)
            self.human_delay(0.3, 0.6)
            self.ensure_chat_closed(window_rect, chat_location)
            self.window_cooldowns[window_id] = time.time()
        finally:
            self.busy_window = None
            self.busy_window_rect = None
        chat_x, chat_y, _, _ = chat_location
        text_off_x, text_off_y, text_w, text_h = config_vision.CHAT_TEXT_AREA_OFFSET
        text_area = (chat_x + text_off_x, chat_y + text_off_y, text_w, text_h)
        grab_bbox = (text_area[0], text_area[1], text_area[0] + text_area[2], text_area[1] + text_area[3])
        return
    
    def strong_click(self, abs_x, abs_y):
        try:
            vx = win32api.GetSystemMetrics(76)
            vy = win32api.GetSystemMetrics(77)
            vw = win32api.GetSystemMetrics(78)
            vh = win32api.GetSystemMetrics(79)
            tx = int(abs_x)
            ty = int(abs_y)
            if self.busy_window_rect:
                wx, wy, ww, wh = self.busy_window_rect
                tx = max(wx, min(tx, wx + ww - 1))
                ty = max(wy, min(ty, wy + wh - 1))
            tx = max(vx, min(tx, vx + vw - 1))
            ty = max(vy, min(ty, vy + vh - 1))
            win32api.SetCursorPos((tx, ty))
        except Exception as e:
            try:
                pyautogui.moveTo(int(abs_x), int(abs_y))
            except Exception:
                return
        time.sleep(random.uniform(0.03, 0.08))
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        time.sleep(random.uniform(0.02, 0.06))
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
