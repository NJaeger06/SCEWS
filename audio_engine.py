
import pygame
import threading
from pathlib import Path


# ==========================================
# SCSAM - Star Citizen Sound Assist Module
# Version 0.3
# Audio Engine
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
VOICE_DIR = BASE_DIR / "Assets" / "Voices"
BEEP_DIR = BASE_DIR / "Assets" / "warning Beeps"


# ==========================================
# VOICE ASSETS
# ==========================================

VOICE_FILES = {
    "MISSILE": "Missile.mp3",
    "LOCK": "Lock.mp3",
    "ENEMY_LOCK": "EnemyLock.mp3",
    "OBSTACLE": "Obstacle.mp3",
    "HULL_CRITICAL": "Hull critical!.mp3",
    "SHIELDS_DOWN": "Shields down!.mp3",
    "SHIELDS_CRITICAL": "ShieldsCritical.mp3",
    "TAKING_DAMAGE": "Taking Damage.mp3",
    "COOLING_CRITICAL": "Cooling critical!.mp3",
    "POWER_CRITICAL": "Power critical!.mp3",
    "THRUSTER_WARNING": "Thruster warning!.mp3",
    "WEAPONS_CRITICAL": "Weapons critical!.mp3",
    "BINGO_FUEL": "Bingo fuel!.mp3",
    "BINGO_CM": "Bingo countermeasures!.mp3",
    "CM_DEPLETED": "Countermeasures depleted!.mp3",
}


# ==========================================
# WARNING SOUND ASSETS
# ==========================================

BEEP_FILES = {
    "MISSILE_LOCK": "MissileLockBeep.wav",
    "ENEMY_LOCK": "RWRDEDODEDO.wav",
    "INCOMING_MISSILE": "Smokeinthespace.wav",
    "OBSTACLE": "woop_woop.mp3",
}


# ==========================================
# AUDIO ENGINE
# ==========================================

class AudioEngine:

    def __init__(self):

        pygame.mixer.init(
            frequency=44100,
            size=-16,
            channels=2,
            buffer=512
        )

        self.voice_channel = pygame.mixer.Channel(0)
        self.beep_channel = pygame.mixer.Channel(1)

        self.voices = {}
        self.beeps = {}

        self.voice_channel.set_volume(1.0)
        self.beep_channel.set_volume(0.5)

        self.obstacle_stop = threading.Event()
        self.obstacle_thread = None

        self.load_audio()

    # ======================================
    # LOAD AUDIO
    # ======================================

    def load_audio(self):

        print("[SCSAM] Loading audio assets...")

        for event, filename in VOICE_FILES.items():

            path = VOICE_DIR / filename

            try:

                self.voices[event] = pygame.mixer.Sound(
                    str(path)
                )

                print(f"[OK] Voice: {event}")

            except (pygame.error, OSError) as error:

                print(f"[ERROR] {filename}: {error}")

        for event, filename in BEEP_FILES.items():

            path = BEEP_DIR / filename

            try:

                self.beeps[event] = pygame.mixer.Sound(
                    str(path)
                )

                print(f"[OK] Beep: {event}")

            except (pygame.error, OSError) as error:

                print(f"[ERROR] {filename}: {error}")

        print(
            f"[SCSAM] Loaded {len(self.voices)} voices "
            f"and {len(self.beeps)} warning sounds."
        )

    # ======================================
    # PLAY VOICE
    # ======================================

    def play_voice(self, event):

        if event in self.voices:

            self.voice_channel.play(
                self.voices[event]
            )

            print(f"[BETTY] {event}")

        else:

            print(f"[ERROR] Unknown voice: {event}")

    # ======================================
    # PLAY WARNING SOUND
    # ======================================

    def play_beep(self, event, loop=False):

        if event in self.beeps:

            self.beep_channel.play(
                self.beeps[event],
                loops=-1 if loop else 0
            )

            print(f"[WARNING] {event}")

        else:

            print(f"[ERROR] Unknown beep: {event}")

    # ======================================
    # OBSTACLE WARNING SEQUENCE
    # ======================================

    def obstacle_sequence(self):

        while not self.obstacle_stop.is_set():

            # First voice callout

            self.play_voice("OBSTACLE")

            while self.voice_channel.get_busy():

                if self.obstacle_stop.wait(0.02):
                    return

            if self.obstacle_stop.is_set():
                return

            # Play the complete WOOP WOOP sound

            self.play_beep("OBSTACLE")

            while self.beep_channel.get_busy():

                if self.obstacle_stop.wait(0.02):
                    return

            if self.obstacle_stop.is_set():
                return

            # Repeat from the voice callout

    # ======================================
    # START OBSTACLE WARNING
    # ======================================

    def start_obstacle(self):

        if (
            "OBSTACLE" not in self.voices
            or "OBSTACLE" not in self.beeps
        ):
            print("[ERROR] Obstacle audio missing.")
            return

        self.stop_all()

        self.obstacle_stop.clear()

        self.obstacle_thread = threading.Thread(
            target=self.obstacle_sequence,
            daemon=True
        )

        self.obstacle_thread.start()

        print("[SCSAM] Obstacle warning active.")

    # ======================================
    # STOP OBSTACLE WARNING
    # ======================================

    def stop_obstacle(self):

        self.obstacle_stop.set()

        if self.obstacle_thread is not None:

            self.obstacle_thread.join()

            self.obstacle_thread = None

            self.voice_channel.stop()
            self.beep_channel.stop()

    # ======================================
    # AUDIO CONTROLS
    # ======================================

    def stop_beep(self):

        self.beep_channel.stop()

    def stop_voice(self):

        self.voice_channel.stop()

    def stop_all(self):

        self.stop_obstacle()

        self.voice_channel.stop()
        self.beep_channel.stop()

    def shutdown(self):

        self.stop_all()

        pygame.mixer.quit()


# ==========================================
# MANUAL AUDIO TEST
# ==========================================

if __name__ == "__main__":

    audio = AudioEngine()

    print("\n===== SCSAM AUDIO TEST V0.3 =====")

    try:

        while True:

            print("\n1 - Incoming missile")
            print("2 - Enemy lock")
            print("3 - Hull critical")
            print("4 - Bingo fuel")
            print("5 - Terrain / collision")
            print("6 - Test all voices")
            print("7 - Test all warning sounds")
            print("8 - Silence all audio")
            print("9 - Missile lock acquired")
            print("0 - Exit")

            choice = input("\nSelect: ").strip()

            # Incoming missile

            if choice == "1":

                audio.stop_all()

                audio.play_beep(
                    "INCOMING_MISSILE",
                    loop=True
                )

                audio.play_voice("MISSILE")

            # Enemy lock

            elif choice == "2":

                audio.stop_all()

                audio.play_beep(
                    "ENEMY_LOCK",
                    loop=True
                )

                audio.play_voice("ENEMY_LOCK")

            # Hull critical

            elif choice == "3":

                audio.stop_all()

                audio.play_voice("HULL_CRITICAL")

            # Bingo fuel

            elif choice == "4":

                audio.stop_all()

                audio.play_voice("BINGO_FUEL")

            # Terrain / collision warning

            elif choice == "5":

                audio.start_obstacle()

            # Test all voices

            elif choice == "6":

                audio.stop_all()

                for event in audio.voices:

                    audio.play_voice(event)

                    while audio.voice_channel.get_busy():

                        pygame.time.wait(50)

                    pygame.time.wait(500)

            # Test all warning sounds

            elif choice == "7":

                audio.stop_all()

                for event in audio.beeps:

                    audio.play_beep(event)

                    while audio.beep_channel.get_busy():

                        pygame.time.wait(50)

                    pygame.time.wait(500)

            # Silence all audio

            elif choice == "8":

                audio.stop_all()

                print("[SCSAM] Audio silenced.")

            # Missile lock acquired

            elif choice == "9":

                audio.stop_all()

                audio.play_beep("MISSILE_LOCK")
                audio.play_voice("LOCK")

            # Exit

            elif choice == "0":

                break

            else:

                print("[SCSAM] Invalid selection.")

    except KeyboardInterrupt:

        pass

    finally:

        audio.shutdown()

        print("[SCSAM] Audio engine offline.")
