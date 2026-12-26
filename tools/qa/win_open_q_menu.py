import ctypes, time
from ctypes import wintypes
user32 = ctypes.windll.user32
hwnd = user32.FindWindowW(None, 'PiliPlus')
rect = wintypes.RECT()
user32.GetWindowRect(hwnd, ctypes.byref(rect))
W = rect.right - rect.left; H = rect.bottom - rect.top
user32.SetForegroundWindow(hwnd)
# Hover over bottom bar of embedded player: player width is ~1844/2560 of W, y ~ 1040/1380
x = rect.left + int(W * 1000/2560)
y = rect.top + int(H * 1000/1380)
user32.SetCursorPos(x, y); time.sleep(0.15)
user32.SetCursorPos(x+15, y+5); time.sleep(0.6)
# Click quality button (in embedded mode, quality label sits near bottom right of player, to the left of fullscreen icon):
# Fullscreen icon was at x~1795/2560; quality label sits around x~1700/2560, y~1078/1380
qx = rect.left + int(W * 1715/2560)
qy = rect.top + int(H * 1072/1380)
user32.SetCursorPos(qx, qy); time.sleep(0.3)
user32.mouse_event(0x0002, 0, 0, 0, 0); time.sleep(0.05); user32.mouse_event(0x0004, 0, 0, 0, 0)
time.sleep(1.2)