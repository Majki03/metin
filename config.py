# Konfiguracja Bota Metin2

# Stałe pozycje okien gry (Lewy górny róg X, Y)
# Bot będzie sprawdzał tylko te konkretne miejsca na ekranie
WINDOW_POSITIONS = [
    (0, 0),
    (888, 0),
    (1759, 0),
    (0, 766),
    (1759, 766)
]

# Rozdzielczość pojedynczego okna gry
WINDOW_SIZE = (800, 630)

# Ścieżka do pliku wykonywalnego Tesseract OCR
# Użytkownik musi zainstalować Tesseract i podać tutaj poprawną ścieżkę
# Do pobrania stąd: https://github.com/UB-Mannheim/tesseract/wiki
TESSERACT_CMD = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# --- KOORDYNATY (Względem lewego górnego rogu okna gry) ---
# Rozdzielczość okna gry: 800x630
# Należy je ustalić robiąc zrzut ekranu samego okna gry i mierząc piksele w Paincie lub innym programie.

# Pozycja koperty (X, Y)
ENVELOPE_POS = (745, 215)
# Kolor koperty (RGB), który uznajemy za "biały" (lub bardzo jasny)
ENVELOPE_COLOR_THRESHOLD = 200  # Obniżono z 240 na 200, aby łapał też lekko szare/przezroczyste koperty

# Pozycja przycisku zamknięcia czatu (X, Y)
CLOSE_CHAT_BTN_POS = (600, 400) # Przykładowe wartości, DO ZMIANY

# Obszar czatu do odczytania wiadomości (X, Y, Szerokość, Wysokość)
# To jest obszar, w którym pojawia się tekst wiadomości od innego gracza
CHAT_REGION = (300, 200, 400, 100) # Przykładowe wartości, DO ZMIANY

# Pole tekstowe, gdzie kliknąć, aby zacząć pisać odpowiedź (X, Y)
REPLY_INPUT_POS = (350, 350) # Przykładowe wartości, DO ZMIANY

# --- KONFIGURACJA ODPOWIEDZI ---

# Czas (w sekundach) między sprawdzeniem kolejnych okien
CHECK_INTERVAL = 1.0

# Opóźnienia dla "ludzkiego" zachowania (min, max) w sekundach
DELAY_CLICK = (0.2, 0.5)
DELAY_TYPE = (0.05, 0.15) # Czas między znakami
DELAY_READING = (1.5, 3.0) # Czas na "przeczytanie" wiadomości

# Baza odpowiedzi
# Klucze to słowa kluczowe (małe litery), wartości to lista możliwych odpowiedzi
RESPONSES = {
    "hej": ["siema", "hej", "witam"],
    "siema": ["elo", "siema", "hej"],
    "sprzedasz": ["nie", "nie sprzedaje", "sory nie"],
    "ile": ["oferuj", "nie wiem", "pw"],
    "bot": ["?", "co?", "nie jestem botem"],
    "jestes": ["jestem", "co tam?", "tak"],
    "expi": ["tak", "zajete", "spadaj"],
    "wolne": ["zajete", "nie", "zajete sory"],
}

# Odpowiedź domyślna, gdy nie znaleziono słowa kluczowego
DEFAULT_RESPONSES = ["?", "zaraz odpisze", "zw chwila", "nie teraz"]
CONVO_TTL_MINUTES = 30
ALLOW_ESC_FALLBACK = True
