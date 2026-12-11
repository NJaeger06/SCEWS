
import grpc
import time
from pathlib import Path
from google.protobuf import descriptor_pb2
from google.protobuf import descriptor_pool
from google.protobuf import message_factory


# ==========================================
# SCSAM - Star Citizen Sound Assist Module
# Telemetry Decoder v0.1
# ==========================================

HOST = "127.0.0.1"
PORT = 2942

BASE_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = BASE_DIR / "Schema" / "sc_extrait.desc"

SERVICE = (
    "/sc.game.telemetry.v1."
    "GameTelemetryService/TelemetryStream"
)

MESSAGE_TYPE = (
    "sc.game.telemetry.v1.TelemetryStreamResponse"
)


# ==========================================
# ANNUNCIATOR STATES
# ==========================================

ANNUNCIATOR_STATES = {
    0: "UNSPECIFIED",
    1: "NOMINAL",
    2: "OFF",
    3: "MINOR_FLASHING",
    4: "MINOR_ON",
    5: "MAJOR_FLASHING",
    6: "MAJOR_ON",
}

ANNUNCIATORS = {
    "pwr": "POWER",
    "wpn": "WEAPONS",
    "thr": "THRUSTERS",
    "shld": "SHIELDS",
    "cool": "COOLING",
    "qdrv": "QUANTUM DRIVE",
    "radr": "RADAR",
    "prox": "PROXIMITY",
    "hit": "DAMAGE",
    "misl": "MISSILE",
}


# ==========================================
# LOAD PROTOBUF SCHEMA
# ==========================================

def load_schema():

    print("[SCSAM] Loading telemetry schema...")

    descriptor_set = descriptor_pb2.FileDescriptorSet()

    descriptor_set.ParseFromString(
        SCHEMA_PATH.read_bytes()
    )

    pool = descriptor_pool.DescriptorPool()

    for file_descriptor in descriptor_set.file:

        pool.Add(file_descriptor)

    descriptor = pool.FindMessageTypeByName(
        MESSAGE_TYPE
    )

    message_class = message_factory.GetMessageClass(
        descriptor
    )

    print("[OK] Telemetry schema loaded.")

    return message_class


# ==========================================
# TELEMETRY MONITOR
# ==========================================

class TelemetryMonitor:

    def __init__(self):

        self.previous_states = {}
        self.current_ship = None
        self.last_report = 0

    def process(self, data):

        if not data.HasField("vehicle"):
            return

        if not data.vehicle.HasField("state"):
            return

        vehicle = data.vehicle.state

        if not vehicle.class_name:
            return

        # Detect ship changes

        if vehicle.name != self.current_ship:

            self.current_ship = vehicle.name
            self.previous_states.clear()
            self.last_report = 0

            print("\n" + "=" * 50)
            print(f"[SHIP] {vehicle.class_name}")
            print("=" * 50)

        # Monitor annunciators

        if vehicle.HasField("annunciators"):

            annunciators = vehicle.annunciators

            for field, label in ANNUNCIATORS.items():

                value = getattr(annunciators, field)

                state = ANNUNCIATOR_STATES.get(
                    value,
                    f"UNKNOWN_{value}"
                )

                previous = self.previous_states.get(
                    field
                )

                if state != previous:

                    if previous is None:

                        print(
                            f"[STATUS] {label}: "
                            f"{state}"
                        )

                    else:

                        print(
                            f"[CHANGE] {label}: "
                            f"{previous} -> {state}"
                        )

                    self.previous_states[field] = state

        # Report flight information every 5 seconds

        now = time.monotonic()

        if now - self.last_report >= 5:

            self.report_flight_data(data)

            self.last_report = now

    # ======================================
    # FLIGHT INFORMATION
    # ======================================

    def report_flight_data(self, data):

        vehicle = data.vehicle.state

        print("\n----- FLIGHT STATUS -----")

        if (
            vehicle.HasField("flight")
            and vehicle.flight.HasField("instruments")
        ):

            instruments = vehicle.flight.instruments

            available = {
                field.name
                for field, value in instruments.ListFields()
            }

            print(
                f"Speed: "
                f"{instruments.speed:.1f} m/s"
            )

            if "hydrogen_fuel" in available:

                print(
                    f"Hydrogen fuel: "
                    f"{instruments.hydrogen_fuel * 100:.1f}%"
                )

            else:

                print("Hydrogen fuel: unavailable or zero")

            print(
                f"Heading: "
                f"{instruments.heading:.1f} degrees"
            )

            print(
                f"Altitude: "
                f"{instruments.altitude:.1f} m"
            )

        if data.HasField("weapons"):

            for cm in data.weapons.countermeasures:

                cm_type = (
                    cm.DESCRIPTOR
                    .fields_by_name["type"]
                    .enum_type
                    .values_by_number.get(cm.type)
                )

                name = (
                    cm_type.name
                    if cm_type is not None
                    else str(cm.type)
                )

                name = name.replace(
                    "COUNTERMEASURE_TYPE_",
                    ""
                )

                print(f"{name}: {cm.amount}")

        print("-------------------------\n")


# ==========================================
# MAIN TELEMETRY CONNECTION
# ==========================================

def main():

    print("=" * 50)
    print("SCSAM TELEMETRY DECODER V0.1")
    print("=" * 50)

    try:

        message_class = load_schema()

    except Exception as error:

        print(f"[ERROR] Schema loading failed: {error}")
        return

    monitor = TelemetryMonitor()

    address = f"{HOST}:{PORT}"

    channel = grpc.insecure_channel(address)
    stream = None

    try:

        print(f"[SCSAM] Connecting to {address}...")

        grpc.channel_ready_future(channel).result(
            timeout=10
        )

        print("[OK] Connected to Star Citizen.")

        telemetry = channel.unary_stream(
            SERVICE,
            request_serializer=lambda data: data,
            response_deserializer=lambda data: data
        )

        stream = telemetry(b"")

        print("[SCSAM] Monitoring live telemetry.")
        print("[SCSAM] Press CTRL+C to stop.")

        for packet in stream:

            data = message_class()

            data.ParseFromString(packet)

            monitor.process(data)

    except grpc.FutureTimeoutError:

        print("[ERROR] Connection timed out.")

    except grpc.RpcError as error:

        print(f"[gRPC] Status: {error.code()}")
        print(f"[gRPC] Details: {error.details()}")

    except KeyboardInterrupt:

        print("\n[SCSAM] Stopping telemetry monitor...")

    finally:

        if stream is not None:
            stream.cancel()

        channel.close()

        print("[SCSAM] Telemetry decoder offline.")


if __name__ == "__main__":

    main() 
