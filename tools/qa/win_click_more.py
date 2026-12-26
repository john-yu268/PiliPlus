import ctypes, time
from ctypes import wintypes
user32 = ctypes.windll.user32
# Find window 'PiliPlus'
hwnd = user32.FindWindowW(None, 'PiliPlus')
rect = wintypes.RECT()
user32.GetWindowRect(hwnd, ctypes.byref(rect))
print('window rect:', rect.left, rect.top, rect.right, rect.bottom)
# Bring window foreground
user32.SetForegroundWindow(hwnd)
time.sleep(0.4)
def click_px(x, y):
    user32.SetCursorPos(x, y)
    time.sleep(0.15)
    user32.mouse_event(0x0002, 0, 0, 0, 0)
    time.sleep(0.05)
    user32.mouse_event(0x0004, 0, 0, 0, 0)
# Click the ⋮ more menu at top right of video player area:
# In screenshot width 2560 (actual window width check), ⋮ is at x=1804/2560, y=75/1380
W = rect.right - rect.left; H = rect.bottom - rect.top
x = rect.left + int(W * 1804 / 2560)
y = rect.top + int(H * 75 / 1380)
print('clicking more menu at', x, y)
click_px(x, y)
time.sleep(1.5)