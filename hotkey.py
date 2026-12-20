"""Non-suppressing global single-key binding for Windows."""
from threading import Lock


class GlobalHotkey:
    def __init__(self, keyboard, binding, events):
        self.keyboard = keyboard
        self.binding = binding
        self.events = events
        self.lock = Lock()
        self.down = set()
        self.capturing = False
        self.hook = keyboard.hook(self.handle, suppress=False)

    def capture(self, enabled):
        with self.lock:
            self.capturing = enabled

    def handle(self, event):
        key = event.scan_code, bool(event.is_keypad)
        with self.lock:
            if event.event_type == "up":
                self.down.discard(key)
                return
            if event.event_type != "down" or key in self.down or not key[0]:
                return
            self.down.add(key)
            if self.capturing:
                self.capturing = False
                if event.name == "esc":
                    self.events.put(("cancel", None))
                    return
                label = event.name or f"Scan code {key[0]}"
                if key[1]:
                    label = f"Numpad {label}"
                self.binding = dict(scan_code=key[0], keypad=key[1], label=label)
                self.events.put(("binding", self.binding))
            elif key == (self.binding["scan_code"], self.binding["keypad"]):
                self.events.put(("ack", None))

    def close(self):
        self.keyboard.unhook(self.hook)
