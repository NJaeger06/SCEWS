"""Read SDL joystick buttons on the Tk main thread."""
import os


class JoystickInput:
    def __init__(self, pygame, binding):
        self.pygame = pygame
        self.binding = binding
        self.capturing = False
        self.devices = {}
        self.down = set()
        os.environ["SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS"] = "1"
        pygame.display.init()  # SDL event pumping requires the video subsystem.
        try:
            pygame.joystick.init()
            for index in range(pygame.joystick.get_count()):
                self.add(index, prime=True)
        except Exception:
            self.close()
            raise

    def add(self, index, prime=False):
        try:
            joystick = self.pygame.joystick.Joystick(index)
            instance = joystick.get_instance_id()
            if instance in self.devices:
                return
            guid, name = joystick.get_guid(), joystick.get_name() or "Controller"
            slots = {
                slot for _, device_guid, device_name, slot in self.devices.values()
                if (device_guid, device_name) == (guid, name)
            }
            slot = next(n for n in range(len(slots) + 1) if n not in slots)
            pressed = {
                (instance, button) for button in range(joystick.get_numbuttons())
                if prime and joystick.get_button(button)
            }
        except self.pygame.error:
            # A device may disappear between enumeration and opening it.
            return
        self.devices[instance] = joystick, guid, name, slot
        self.down.update(pressed)

    @staticmethod
    def identity(binding):
        return binding["guid"], binding["name"], binding["slot"]

    def describe(self):
        count = len(self.devices)
        if self.capturing:
            if not count:
                return "Connect a controller, then press a button."
            return "Press the controller button to bind."
        if self.binding is None:
            if not count:
                return "No controllers detected"
            return f"Unassigned · {count} connected"
        binding = self.binding
        suffix = f" #{binding['slot'] + 1}" if binding["slot"] else ""
        label = f"{binding['name']}{suffix} · Button {binding['button'] + 1}"
        if not any(device[1:] == self.identity(binding) for device in self.devices.values()):
            label += " (disconnected)"
        return label

    def poll(self):
        p = self.pygame
        for event in p.event.get():
            if event.type == p.JOYDEVICEADDED:
                self.add(event.device_index)
            elif event.type == p.JOYDEVICEREMOVED:
                device = self.devices.pop(event.instance_id, None)
                if device is not None:
                    device[0].quit()
                self.down = {key for key in self.down if key[0] != event.instance_id}
            elif event.type == p.JOYBUTTONUP:
                self.down.discard((event.instance_id, event.button))
            elif event.type == p.JOYBUTTONDOWN:
                key = event.instance_id, event.button
                if event.instance_id not in self.devices or key in self.down:
                    continue
                self.down.add(key)
                _, guid, name, slot = self.devices[event.instance_id]
                if self.capturing:
                    self.binding = dict(guid=guid, name=name, slot=slot, button=event.button)
                    self.capturing = False
                    yield "binding", self.binding
                elif (self.binding is not None
                      and self.identity(self.binding) == (guid, name, slot)
                      and self.binding["button"] == event.button):
                    yield "ack", None

    def close(self):
        self.pygame.joystick.quit()
        self.pygame.display.quit()
