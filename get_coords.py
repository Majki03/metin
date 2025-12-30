import pyautogui
import time
import os
import sys

def get_coords():
    print("--- Narzędzie do pobierania współrzędnych ---")
    print("Najedź myszką na interesujący Cię element w oknie gry.")
    print("Naciśnij Ctrl+C, aby zakończyć.")
    print("\nZa 3 sekundy zaczynam wyświetlać pozycję...")
    time.sleep(3)
    
    try:
        while True:
            x, y = pyautogui.position()
            # Wyświetl pozycję globalną
            # Aby uzyskać pozycję względną, użytkownik musi odjąć pozycję lewego górnego rogu okna.
            # Ale możemy to ułatwić.
            
            print(f"Pozycja myszy (Globalna): X={x}, Y={y}      ", end='\r')
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("\nZakończono.")

if __name__ == "__main__":
    get_coords()
