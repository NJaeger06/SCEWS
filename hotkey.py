"""Non-suppressing Windows keyboard input. Only mapped actions reach Tk."""
from threading import Lock


class GlobalHotkey:
    def __init__(self, keyboard, routes, events):
        self.keyboard = keyboard
        self.routes = routes
        self.events = events
        self.lock = Lock()
        self.down = set()
        self.capture = None
        self.hook = keyboard.hook(self.handle, suppress=False)

    def configure(self, routes, capture=None):
        with self.lock:
            self.routes = routes
            self.capture = capture

    def handle(self, event):
        key = event.scan_code, bool(event.is_keypad)
        with self.lock:
            if event.event_type == "up":
                self.down.discard(key)
                return
            if event.event_type != "down" or key in self.down or not key[0]:
                return
            self.down.add(key)
            if self.capture is not None:
                token, self.capture = self.capture, None
                value = None
                if event.name != "esc":
                    label = event.name or f"Scan code {key[0]}"
                    if key[1]:
                        label = f"Numpad {label}"
                    value = dict(scan_code=key[0], keypad=key[1], label=label)
                self.events.put(("binding", (token, value)))
            elif key in self.routes:
                self.events.put(("action", self.routes[key]))

    def close(self):
        self.keyboard.unhook(self.hook)
