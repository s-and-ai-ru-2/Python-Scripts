import win32api, win32con, time, random
# Complexity: for coordinate magnitude M = max(|x|, |y|), worst-case work per
# click(x, y) call is O(1) (always 3 Win32 API calls: SetCursorPos + 2 mouse_event).
# Over n sequential click(x, y) calls, worst-case API call count is O(n) (3 * n calls;
# verified in work/R35-T049/ for M in {10, 1000, 100000} and n in {10, 100, 1000}).
def click(x,y):
    win32api.SetCursorPos((x,y))
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN,x,y,0,0)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP,x,y,0,0)

while True:
	click(random.randint(0, 100), random.randint(0,100))
	time.sleep(15)