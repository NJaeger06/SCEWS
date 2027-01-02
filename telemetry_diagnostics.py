"""Read-only SDK inventory and labelled full-stream capture. No game actions."""
import argparse
import base64
from collections import Counter
from datetime import datetime, timezone
import getpass
import json
import math
from pathlib import Path
import re
import threading
import time

import grpc
from google.protobuf import message_factory

from app_paths import user_data_dir
import telemetry_decoder as sdk


PHASES = (
    ("baseline", "SCM, no target, missile mode OFF"),
    ("radar_target", "Select a target; stay OUT of missile mode"),
    ("missile_mode", "Enter missile mode with NO seeker lock"),
    ("acquiring", "Attempt acquisition; note if it completes during this stage"),
    ("confirmed_lock", "Hold a visibly confirmed missile lock; do not fire"),
    ("lock_lost", "Break seeker lock while keeping the same selected target if possible"),
)
FOCUS = re.compile(r"miss|lock|target|weapon|operator|health|annunciator", re.I)


def json_value(value):
    if isinstance(value, bytes):
        return {"base64": base64.b64encode(value).decode("ascii")}
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    return value


def scalar(field, value):
    if field.enum_type:
        enum = field.enum_type.values_by_number.get(value)
        return {"number": value, "name": enum.name if enum else "UNKNOWN_ENUM_VALUE"}
    return json_value(value)


def flatten(message, prefix=""):
    """Include zero/false defaults; omit genuinely absent optional fields."""
    result = {prefix + "$present": True}
    for field in message.DESCRIPTOR.fields:
        path = prefix + field.name
        value = getattr(message, field.name)
        if field.is_repeated:
            is_map = field.message_type and field.message_type.GetOptions().map_entry
            result[path + ".$length"] = len(value)
            if is_map:
                item = field.message_type.fields_by_name["value"]
                for key in sorted(value, key=str):
                    child = path + "[" + json.dumps(str(key)) + "]"
                    if item.message_type:
                        result.update(flatten(value[key], child + "."))
                    else:
                        result[child] = scalar(item, value[key])
            else:
                for index, element in enumerate(value):
                    child = f"{path}[{index}]"
                    if field.message_type:
                        result.update(flatten(element, child + "."))
                    else:
                        result[child] = scalar(field, element)
        elif field.has_presence and not message.HasField(field.name):
            continue
        elif field.message_type:
            result.update(flatten(value, path + "."))
        else:
            result[path] = scalar(field, value)
    return result


def inventory(descriptor):
    """Walk ALL reachable types, including fields absent in live frames."""
    types = {}

    def visit(message):
        if message.full_name in types:
            return
        fields = []
        types[message.full_name] = fields
        for field in message.fields:
            row = {"name": field.name, "number": field.number,
                   "repeated": field.is_repeated, "presence": field.has_presence,
                   "type_code": field.type}
            if field.message_type:
                row["message_type"] = field.message_type.full_name
                visit(field.message_type)
            elif field.enum_type:
                row["enum"] = {str(v.number): v.name for v in field.enum_type.values}
            fields.append(row)

    visit(descriptor)
    return {"root": descriptor.full_name, "messages": types,
            "candidate_fields": [name + "." + row["name"]
                                 for name, fields in types.items() for row in fields
                                 if FOCUS.search(name + "." + row["name"])]}


class Recorder:
    def __init__(self, directory, method, max_bytes):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=False)
        (self.directory / "schema.desc").write_bytes(sdk.SCHEMA_PATH.read_bytes())
        self.schema = inventory(method.output_type)
        self.save("schema.json", self.schema)
        self.frames = (self.directory / "frames.jsonl").open("w", encoding="utf-8")
        self.lock = threading.RLock()
        self.start = time.monotonic()
        self.phase = "setup"
        self.previous = {}
        self.count = 0
        self.bytes = 0
        self.max_bytes = max_bytes
        self.stages = {}
        self.seen = set()
        self.unknown_frames = 0
        self.unknown_bytes_max = 0
        self.error = None

    def save(self, name, data):
        (self.directory / name).write_text(json.dumps(data, indent=2, ensure_ascii=False,
                                                    allow_nan=False) + "\n", encoding="utf-8")

    def write(self, record):
        line = json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n"
        size = len(line.encode("utf-8"))
        if self.bytes + size > self.max_bytes:
            raise RuntimeError("Capture size limit reached; start another session if needed")
        self.frames.write(line)
        self.bytes += size

    def mark(self, phase):
        with self.lock:
            self.phase = phase
            self.write({"kind": "marker", "elapsed": time.monotonic() - self.start,
                        "phase": phase})
            self.frames.flush()

    def record(self, frame):
        with self.lock:
            snapshot = flatten(frame)
            wire = frame.SerializeToString()
            known = type(frame)()
            known.CopyFrom(frame)
            known.DiscardUnknownFields()
            unknown = len(wire) - len(known.SerializeToString())
            changed = {key: value for key, value in snapshot.items()
                       if key not in self.previous or self.previous[key] != value}
            removed = sorted(self.previous.keys() - snapshot.keys())
            elapsed = time.monotonic() - self.start
            self.write({"kind": "frame", "elapsed": elapsed, "phase": self.phase,
                        "fields": snapshot, "changed": changed, "removed": removed,
                        "unknown_wire_bytes": unknown,
                        "protobuf_base64": base64.b64encode(wire).decode("ascii")})
            self.count += 1
            self.seen.update(snapshot)
            stage = self.stages.setdefault(self.phase, {"frames": 0, "changes": Counter(),
                                                       "first": snapshot, "last": snapshot})
            stage["frames"] += 1
            # Count changes after the initial baseline, including optional fields disappearing.
            if self.previous:
                stage["changes"].update(set(changed) | set(removed))
            stage["last"] = snapshot
            self.previous = snapshot
            if unknown:
                self.unknown_frames += 1
                self.unknown_bytes_max = max(self.unknown_bytes_max, unknown)
            if self.count % 20 == 0:
                self.frames.flush()

    def close(self):
        with self.lock:
            self.frames.close()
            phases = {phase: {**stage, "changes": dict(stage["changes"])}
                      for phase, stage in self.stages.items()}
            self.save("summary.json", {"frames": self.count, "bytes": self.bytes,
                      "seen_field_paths": sorted(self.seen), "phases": phases,
                      "frames_with_unknown_data": self.unknown_frames,
                      "max_unknown_wire_bytes": self.unknown_bytes_max, "error": self.error})
            lines = ["SCEWS telemetry diagnostics", f"Frames: {self.count}",
                     f"Frames with schema-unknown data: {self.unknown_frames}",
                     "Stage labels describe your test, not a detected seeker state.",
                     "Acquiring and confirmed lock must be verified on the game HUD.",
                     "Repeated array indices are positions, not stable weapon identities.", ""]
            for phase, stage in self.stages.items():
                lines += [f"[{phase}] {stage['frames']} frames", "Candidate field changes:"]
                candidates = [(k, n) for k, n in stage["changes"].most_common() if FOCUS.search(k)]
                lines += [f"  {key}: {count}" for key, count in candidates] or ["  None"]
                lines += [""]
            lines += ["schema.json inventories every supported field and enum.",
                      "frames.jsonl keeps every received decoded frame and protobuf payload.",
                      "summary.json includes first/last snapshots and all change counts.",
                      "Unknown data is preserved but its meaning is not inferred.",
                      "A correlation does not prove seeker lock; repeat with control tests."]
            if self.error:
                lines += ["Capture ended with: " + self.error]
            (self.directory / "report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def positive(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("Use a positive finite number")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schema-only", action="store_true", help="Inventory without the game")
    parser.add_argument("--auto", action="store_true", help="Read the running game's local profile")
    parser.add_argument("--guided", action="store_true", help="Label six missile-lock test stages")
    parser.add_argument("--seconds", type=positive, default=12, help="Seconds per guided stage")
    parser.add_argument("--settle", type=positive, default=5, help="Time to return to the game")
    parser.add_argument("--duration", type=positive, default=180, help="Unguided capture duration")
    parser.add_argument("--max-mb", type=positive, default=100, help="Maximum capture file size")
    parser.add_argument("--output", type=Path, help="New session directory (must not exist)")
    args = parser.parse_args()
    method = sdk.load_schema()
    directory = args.output or user_data_dir() / "Diagnostics" / datetime.now(
        timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    recorder = Recorder(directory, method, int(args.max_mb * 1024 * 1024))
    print("Diagnostic folder:", directory.resolve())
    if args.schema_only:
        recorder.close()
        print("Schema inventory saved; no connection made.")
        return 0
    stop = threading.Event()
    channel = None
    stream = None
    worker = None

    def capture():
        try:
            for frame in stream:
                if stop.is_set():
                    break
                recorder.record(frame)
        except grpc.RpcError as error:
            if not stop.is_set():
                # Do not log server-provided details or metadata containing session secrets.
                recorder.error = "Telemetry stream ended: " + error.code().name
        except RuntimeError:
            recorder.error = "Capture file size limit reached"
        except Exception as error:
            recorder.error = type(error).__name__ + ": capture stopped"
        finally:
            stop.set()

    try:
        if args.auto:
            from game_profile import AutoConnect
            passphrase, error = AutoConnect().retrieve()
            if error:
                print("Auto Connect unavailable. Run without --auto for hidden manual entry.")
                return 1
        else:
            passphrase = getpass.getpass("Game Telemetry Passphrase (not your RSI password): ")
        if not sdk.valid_passphrase(passphrase):
            print("Invalid telemetry passphrase.")
            return 1
        channel = sdk.open_channel()
        stream = sdk.subscribe(channel, method, passphrase)
        passphrase = None
        worker = threading.Thread(target=capture, daemon=True)
        worker.start()
        print("Recording ALL received fields. Ctrl+C stops and saves the report.")
        if args.guided:
            for phase, instruction in PHASES:
                if stop.is_set():
                    break
                print(f"\n{phase}: {instruction}")
                input("When ready, press Enter and return to Star Citizen. ")
                recorder.mark("setup_" + phase)
                if stop.wait(args.settle):
                    break
                recorder.mark(phase)
                print(f"Recording {phase} for {args.seconds:g} seconds...")
                if stop.wait(args.seconds):
                    break
                print("\aStage finished. Return here for the next stage.")
        else:
            recorder.mark("free_capture")
            stop.wait(args.duration)
    except (KeyboardInterrupt, EOFError):
        print("\nStopping and saving.")
    except (OSError, ValueError, AttributeError):
        recorder.error = "Could not start capture; check local telemetry and connection settings"
    finally:
        stop.set()
        if stream is not None:
            stream.cancel()
        if channel is not None:
            channel.close()
        if worker is not None:
            worker.join()
        recorder.close()
    print(f"Saved {recorder.count} frames. Open report.txt in the diagnostic folder.")
    if recorder.error:
        print(recorder.error)
        return 1
    return 0 if recorder.count else 1


if __name__ == "__main__":
    raise SystemExit(main())
