
import grpc
import time
import queue
import threading

from audio_engine import AudioEngine
from telemetry_decoder import load_schema


# ==========================================
# SCSAM V0.5.1
# STAR CITIZEN SOUND ASSIST MODULE
# DEFENSIVE WARNING SYSTEM
# AUDIO REFINEMENT
# ==========================================

HOST = "127.0.0.1"
PORT = 2942

SERVICE = (
    "/sc.game.telemetry.v1."
    "GameTelemetryService/TelemetryStream"
)

CLEAR_DELAY = 1.0
RECONNECT_DELAY = 3.0
TELEMETRY_TIMEOUT = 3.0
MISSILE_VOICE_INTERVAL = 2.0


# ==========================================
# WARNING CONTROLLER
# ==========================================

class WarningController:

    def __init__(self, audio):

        self.audio = audio

        self.proximity = "CLEAR"
        self.missile = "CLEAR"

        self.active_warning = "CLEAR"

        self.proximity_clear_since = None
        self.last_missile_voice = 0.0

    # ======================================
    # PROXIMITY TELEMETRY
    # ======================================

    def update_proximity(self, value):

        now = time.monotonic()

        # Red proximity warning

        if value in (5, 6):

            self.proximity_clear_since = None
            self.proximity = "RED"

        # Yellow proximity warning

        elif value in (3, 4):

            self.proximity_clear_since = None
            self.proximity = "YELLOW"

        # Nominal

        elif value == 1:

            if self.proximity_clear_since is None:

                self.proximity_clear_since = now

            if (
                now - self.proximity_clear_since
                >= CLEAR_DELAY
            ):

                self.proximity = "CLEAR"

        # OFF or unknown

        else:

            self.proximity = "CLEAR"
            self.proximity_clear_since = None

    # ======================================
    # MISSILE TELEMETRY
    # ======================================

    def update_missile(self, value):

        previous = self.missile

        # MAJOR_FLASHING
        # Incoming missile

        if value == 5:

            self.missile = "INCOMING"

        # MAJOR_ON
        # Enemy missile lock

        elif value == 6:

            self.missile = "LOCK"

        # No missile threat

        else:

            self.missile = "CLEAR"

        if previous != self.missile:

            print(
                f"[MISSILE] "
                f"{previous} -> {self.missile}"
            )

    # ======================================
    # AUDIO PRIORITY SYSTEM
    # ======================================

    def get_priority_warning(self):

        # Priority 1
        # Incoming missile

        if self.missile == "INCOMING":

            return "INCOMING_MISSILE"

        # Priority 2
        # Critical obstacle

        if self.proximity == "RED":

            return "OBSTACLE_RED"

        # Priority 3
        # Enemy missile lock

        if self.missile == "LOCK":

            return "ENEMY_LOCK"

        # Priority 4
        # Proximity caution

        if self.proximity == "YELLOW":

            return "OBSTACLE_YELLOW"

        return "CLEAR"

    # ======================================
    # STOP CURRENT AUDIO
    # ======================================

    def stop_current_audio(self):

        self.audio.stop_obstacle()
        self.audio.stop_all()

    # ======================================
    # CHANGE ACTIVE WARNING
    # ======================================

    def set_warning(self, warning):

        if warning == self.active_warning:

            return

        previous = self.active_warning

        self.stop_current_audio()

        self.active_warning = warning

        print(
            f"[AUDIO] {previous} -> {warning}"
        )

        # ----------------------------------
        # INCOMING MISSILE
        # Continuous tone + repeating voice
        # ----------------------------------

        if warning == "INCOMING_MISSILE":

            self.audio.play_beep(
                "INCOMING_MISSILE",
                loop=True
            )

            self.audio.play_voice("MISSILE")

            self.last_missile_voice = (
                time.monotonic()
            )

        # ----------------------------------
        # CRITICAL OBSTACLE
        # Alternating voice and tone
        # ----------------------------------

        elif warning == "OBSTACLE_RED":

            self.audio.start_obstacle()

        # ----------------------------------
        # ENEMY MISSILE LOCK
        # Continuous RWR tone only
        # No voice announcement
        # ----------------------------------

        elif warning == "ENEMY_LOCK":

            self.audio.play_beep(
                "ENEMY_LOCK",
                loop=True
            )

        # ----------------------------------
        # PROXIMITY CAUTION
        # Continuous warning tone only
        # ----------------------------------

        elif warning == "OBSTACLE_YELLOW":

            self.audio.play_beep(
                "OBSTACLE",
                loop=True
            )

        # ----------------------------------
        # ALL CLEAR
        # ----------------------------------

        elif warning == "CLEAR":

            print("[SCSAM] Threat clear.")

    # ======================================
    # REPEATING VOICE WARNINGS
    # ======================================

    def tick(self):

        if self.active_warning != "INCOMING_MISSILE":

            return

        now = time.monotonic()

        if (
            now - self.last_missile_voice
            >= MISSILE_VOICE_INTERVAL
        ):

            self.audio.play_voice("MISSILE")

            self.last_missile_voice = now

    # ======================================
    # PROCESS WARNING STATES
    # ======================================

    def update(self, annunciators):

        self.update_proximity(
            annunciators.prox
        )

        self.update_missile(
            annunciators.misl
        )

        warning = self.get_priority_warning()

        self.set_warning(warning)

        self.tick()

    # ======================================
    # RESET ALL WARNINGS
    # ======================================

    def reset(self):

        self.proximity = "CLEAR"
        self.missile = "CLEAR"

        self.proximity_clear_since = None
        self.last_missile_voice = 0.0

        self.set_warning("CLEAR")


# ==========================================
# TELEMETRY PROCESSOR
# ==========================================

class TelemetryProcessor:

    def __init__(self, audio):

        self.warnings = WarningController(audio)

        self.current_ship = None

    def process(self, data):

        if not data.HasField("vehicle"):

            self.reset()
            return

        if not data.vehicle.HasField("state"):

            self.reset()
            return

        vehicle = data.vehicle.state

        if not vehicle.class_name:

            self.reset()
            return

        ship = (
            vehicle.class_name,
            vehicle.name
        )

        # Detect ship changes

        if ship != self.current_ship:

            self.warnings.reset()

            self.current_ship = ship

            print("\n" + "=" * 50)
            print(f"[SHIP] {vehicle.class_name}")
            print("[SCSAM] Warning system armed.")
            print("=" * 50)

        # Process annunciators

        if vehicle.HasField("annunciators"):

            self.warnings.update(
                vehicle.annunciators
            )

        else:

            self.warnings.reset()

    def reset(self):

        self.warnings.reset()

        self.current_ship = None


# ==========================================
# TELEMETRY CONNECTION
# ==========================================

def connect(message_class, processor):

    address = f"{HOST}:{PORT}"

    channel = grpc.insecure_channel(address)

    stream = None

    try:

        print(
            f"[SCSAM] Connecting to {address}..."
        )

        grpc.channel_ready_future(channel).result(
            timeout=5
        )

        print("[OK] Connected to Star Citizen.")

        telemetry = channel.unary_stream(
            SERVICE,
            request_serializer=lambda data: data,
            response_deserializer=lambda data: data
        )

        stream = telemetry(b"")

        print("[SCSAM] Live monitoring active.")
        print("[SCSAM] Press CTRL+C to exit.")

        last_packet = time.monotonic()

        packets = queue.Queue(maxsize=128)

        stopped = threading.Event()

        # ----------------------------------
        # TELEMETRY READER THREAD
        # ----------------------------------

        def read_stream():

            try:

                for packet in stream:

                    if stopped.is_set():

                        break

                    try:

                        packets.put_nowait(packet)

                    except queue.Full:

                        try:

                            packets.get_nowait()

                        except queue.Empty:

                            pass

                        packets.put_nowait(packet)

            except grpc.RpcError as error:

                if not stopped.is_set():

                    print(
                        f"[gRPC] {error.code()}"
                    )

            finally:

                stopped.set()

        reader = threading.Thread(
            target=read_stream,
            daemon=True
        )

        reader.start()

        # ----------------------------------
        # PROCESS INCOMING TELEMETRY
        # ----------------------------------

        try:

            while not stopped.is_set():

                try:

                    packet = packets.get(
                        timeout=0.1
                    )

                except queue.Empty:

                    if (
                        time.monotonic() - last_packet
                        >= TELEMETRY_TIMEOUT
                    ):

                        print(
                            "[WARNING] Telemetry stalled."
                        )

                        break

                    continue

                last_packet = time.monotonic()

                data = message_class()

                data.ParseFromString(packet)

                processor.process(data)

        finally:

            stopped.set()

            stream.cancel()

            reader.join(timeout=1)

    except grpc.FutureTimeoutError:

        print(
            "[SCSAM] Star Citizen not reachable."
        )

    except grpc.RpcError as error:

        print(f"[gRPC] {error.code()}")
        print(f"[gRPC] {error.details()}")

    finally:

        processor.reset()

        if stream is not None:

            stream.cancel()

        channel.close()

        print(
            "[SCSAM] Telemetry disconnected."
        )


# ==========================================
# MAIN PROGRAM
# ==========================================

def main():

    print("=" * 50)
    print("SCSAM V0.5.1")
    print("STAR CITIZEN SOUND ASSIST MODULE")
    print("DEFENSIVE WARNING SYSTEM")
    print("AUDIO REFINEMENT")
    print("=" * 50)

    audio = AudioEngine()

    try:

        message_class = load_schema()

        processor = TelemetryProcessor(audio)

        print("\n[SCSAM] Systems initialized.")
        print("[SCSAM] Proximity warning enabled.")
        print("[SCSAM] Enemy lock RWR enabled.")
        print("[SCSAM] Enemy lock voice disabled.")
        print("[SCSAM] Incoming missile warning enabled.")
        print("[SCSAM] Audio priority system enabled.")
        print("[SCSAM] Betty standing by.\n")

        while True:

            connect(
                message_class,
                processor
            )

            print(
                f"[SCSAM] Reconnecting in "
                f"{RECONNECT_DELAY:.0f} seconds..."
            )

            time.sleep(RECONNECT_DELAY)

    except KeyboardInterrupt:

        print(
            "\n[SCSAM] Shutdown requested."
        )

    finally:

        audio.stop_obstacle()
        audio.shutdown()

        print(
            "[SCSAM] All systems offline."
        )


if __name__ == "__main__":

    main()

