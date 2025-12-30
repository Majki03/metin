import win32gui
import win32con
import win32com.client

class WindowManager:
    def __init__(self, window_titles):
        """
        :param window_titles: Lista nazw okien (stringów) lub pojedynczy string
        """
        if isinstance(window_titles, str):
            self.window_titles = [window_titles]
        else:
            self.window_titles = window_titles
        self.hwnds = []

    def enum_window_callback(self, hwnd, _):
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd)
            for name in self.window_titles:
                if name.lower() in title.lower():
                    self.hwnds.append(hwnd)
                    break # Znaleziono pasującą nazwę, nie trzeba sprawdzać reszty dla tego okna

    def get_windows(self):
        self.hwnds = []
        win32gui.EnumWindows(self.enum_window_callback, None)
        return self.hwnds

    def activate_window(self, hwnd):
        try:
            # Wymagane, aby przywrócić okno jeśli jest zminimalizowane
            if win32gui.IsIconic(hwnd):
                win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            
            # Przeniesienie na wierzch
            shell = win32com.client.Dispatch("WScript.Shell")
            shell.SendKeys('%') # Hack na "focus stealing" w Windowsie
            win32gui.SetForegroundWindow(hwnd)
            return True
        except Exception as e:
            print(f"Błąd aktywacji okna {hwnd}: {e}")
            return False

    def get_window_rect(self, hwnd):
        try:
            rect = win32gui.GetWindowRect(hwnd)
            x = rect[0]
            y = rect[1]
            w = rect[2] - x
            h = rect[3] - y
            return (x, y, w, h)
        except Exception as e:
            print(f"Błąd pobierania wymiarów okna {hwnd}: {e}")
            return None
