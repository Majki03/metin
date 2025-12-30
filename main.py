import time
import sys
import os
import config
# from window_manager import WindowManager # Nie używamy już menedżera okien opartego na nazwach
from bot_logic import MetinBot

def main():
    print("--- Metin2 Auto-Reply Bot ---")
    print(f"Liczba monitorowanych okien: {len(config.WINDOW_POSITIONS)}")
    print("Naciśnij Ctrl+C, aby zatrzymać bota.")
    
    # Sprawdzenie Tesseract
    if not os.path.exists(config.TESSERACT_CMD):
        print("\n[BŁĄD KRYTYCZNY] Nie znaleziono pliku Tesseract OCR!")
        print(f"Ścieżka z config.py: {config.TESSERACT_CMD}")
        print("Upewnij się, że zainstalowałeś Tesseract i podałeś poprawną ścieżkę.")
        # input("Naciśnij Enter, aby wyjść...")
        return

    # wm = WindowManager(config.WINDOW_NAMES) # Zastąpione stałymi pozycjami
    bot = MetinBot()
    
    try:
        while True:
            # Iteruj po zdefiniowanych pozycjach okien
            for i, (x, y) in enumerate(config.WINDOW_POSITIONS):
                w, h = config.WINDOW_SIZE
                rect = (x, y, w, h)
                
                # Używamy indeksu 'i' jako identyfikatora okna (zamiast HWND)
                window_id = i 
                
                # Sprawdź czy jest koperta
                # Sprawdzenie odbywa się na podstawie zrzutu ekranu w danym obszarze
                if bot.check_envelope(rect, window_id):
                    print(f"\n[AKCJA] Znaleziono wiadomość w oknie nr {i+1} (Pos: {x},{y})")
                    
                    # Nie musimy aktywować okna przez WinAPI, bo pydirectinput.click() w handle_interaction
                    # kliknie w kopertę, co powinno przenieść focus na okno.
                    # Dla pewności można dodać małe opóźnienie przed interakcją.
                    
                    time.sleep(0.5)
                    bot.handle_interaction(rect, window_id)
                    print(f"[AKCJA] Zakończono obsługę wiadomości w oknie nr {i+1}.")
                
            sys.stdout.flush() # Wymuś wypisanie bufora
            time.sleep(config.CHECK_INTERVAL)
            
    except KeyboardInterrupt:
        print("\n[STOP] Bot zatrzymany przez użytkownika.")
    except Exception as e:
        print(f"\n[BŁĄD] Wystąpił nieoczekiwany błąd: {e}")
        input("Naciśnij Enter, aby zamknąć...")

if __name__ == "__main__":
    main()
