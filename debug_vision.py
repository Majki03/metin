import cv2
import numpy as np
from PIL import ImageGrab
import config
import os

def debug_vision():
    print("--- Tryb Debugowania Wizji ---")
    print("Robię zrzut ekranu całego pulpitu...")
    
    # Zrzut całego ekranu
    screenshot = ImageGrab.grab(all_screens=True)
    img_np = np.array(screenshot)
    
    # Konwersja RGB na BGR (dla OpenCV)
    img_bgr = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)
    
    print(f"Rozmiar zrzutu: {img_bgr.shape[1]}x{img_bgr.shape[0]}")
    
    for i, (win_x, win_y) in enumerate(config.WINDOW_POSITIONS):
        # Oblicz pozycję koperty
        env_rel_x, env_rel_y = config.ENVELOPE_POS
        abs_x = win_x + env_rel_x
        abs_y = win_y + env_rel_y
        
        print(f"Okno {i+1} (Pos: {win_x},{win_y}): Szukam koperty w punkcie ({abs_x}, {abs_y})")
        
        # Narysuj kółko w miejscu gdzie bot szuka koperty (Czerwone)
        # Radius 5, grubość -1 (wypełnione)
        cv2.circle(img_bgr, (abs_x, abs_y), 5, (0, 0, 255), -1)
        
        # Narysuj prostokąt wokół okna gry (Zielony)
        w, h = config.WINDOW_SIZE
        cv2.rectangle(img_bgr, (win_x, win_y), (win_x + w, win_y + h), (0, 255, 0), 2)
        
        # Pobierz kolor w tym punkcie
        try:
            if 0 <= abs_y < img_bgr.shape[0] and 0 <= abs_x < img_bgr.shape[1]:
                pixel_color = img_bgr[abs_y, abs_x] # BGR
                pixel_rgb = (pixel_color[2], pixel_color[1], pixel_color[0])
                print(f"   -> Kolor w tym punkcie (RGB): {pixel_rgb}")
                
                if np.all(np.array(pixel_rgb) > config.ENVELOPE_COLOR_THRESHOLD):
                     print("   -> [SUKCES] Bot uznałby to za kopertę!")
                     cv2.circle(img_bgr, (abs_x, abs_y), 5, (0, 255, 0), -1) # Zmień na zielone
                else:
                     print(f"   -> [FAIL] Zbyt ciemno (Próg: {config.ENVELOPE_COLOR_THRESHOLD})")
            else:
                print("   -> [BŁĄD] Punkt poza ekranem!")
        except Exception as e:
            print(f"   -> [BŁĄD] {e}")

    # Zapisz wynik
    filename = "debug_screenshot.png"
    cv2.imwrite(filename, img_bgr)
    print(f"\nZapisano podgląd w pliku: {os.path.abspath(filename)}")
    print("Otwórz ten obraz i sprawdź, czy czerwon/zielone kropki pokrywają się z kopertami.")

if __name__ == "__main__":
    debug_vision()
