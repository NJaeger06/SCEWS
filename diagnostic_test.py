"""Exercise actual SDK decoding, unknown data, stage reports and local streaming."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

import grpc
from google.protobuf import message_factory

import telemetry_diagnostics as diagnostic
import telemetry_decoder as sdk


class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.method = sdk.load_schema()
        self.Frame = message_factory.GetMessageClass(self.method.output_type)

    def test_presence_defaults_inventory_and_unknown_data(self):
        frame = self.Frame()
        frame.vehicle.state.health = 0
        frame.weapons.weapons.add(name="Test", ready_to_fire=False)
        flat = diagnostic.flatten(frame)
        self.assertEqual(flat["vehicle.state.health"], 0)
        self.assertIs(flat["weapons.weapons[0].ready_to_fire"], False)
        frame.vehicle.state.ClearField("health")
        self.assertNotIn("vehicle.state.health", diagnostic.flatten(frame))
        # An unknown top-level field (#100, varint = 1) must survive capture.
        unknown = self.Frame.FromString(frame.SerializeToString() + b"\xa0\x06\x01")
        # Also preserve an unknown field nested inside the vehicle state.
        unknown.vehicle.state.MergeFromString(b"\xa0\x06\x02")
        with TemporaryDirectory() as temporary:
            output = Path(temporary) / "capture"
            record = diagnostic.Recorder(output, self.method, 1000000)
            record.mark("confirmed_lock")
            record.record(unknown)
            record.mark("lock_lost")
            unknown.weapons.ClearField("weapons")
            record.record(unknown)
            record.close()
            lines = [json.loads(line) for line in (output / "frames.jsonl").read_text().splitlines()]
            first = next(row for row in lines if row["kind"] == "frame")
            self.assertEqual(first["unknown_wire_bytes"], 6)
            import base64
            restored = self.Frame.FromString(base64.b64decode(first["protobuf_base64"]))
            known = self.Frame()
            known.CopyFrom(restored)
            known.DiscardUnknownFields()
            self.assertEqual(restored.ByteSize() - known.ByteSize(), 6)
            summary = json.loads((output / "summary.json").read_text())
            self.assertEqual(summary["frames_with_unknown_data"], 2)
            self.assertIn("weapons.weapons[0].ready_to_fire", summary["phases"]["lock_lost"]["changes"])
            schema = json.loads((output / "schema.json").read_text())
            state = schema["messages"]["sc.game.telemetry.v1.VehicleState"]
            self.assertTrue(any(f["name"] == "health" and f["presence"] for f in state))
            self.assertIn("UNKNOWN", diagnostic.scalar(
                self.method.output_type.fields_by_name["game"].message_type.fields_by_name["state"],
                999)["name"])

    def test_size_limit_retains_valid_json(self):
        with TemporaryDirectory() as temporary:
            record = diagnostic.Recorder(Path(temporary) / "capture", self.method, 1)
            with self.assertRaises(RuntimeError):
                record.record(self.Frame())
            record.close()
            self.assertEqual((record.directory / "frames.jsonl").read_text(), "")

    def test_cli_streams_only_read_rpc_and_keeps_token_out_of_reports(self):
        def frames(request, context):
            self.assertEqual(request, b"")
            metadata = dict(context.invocation_metadata())
            self.assertEqual(metadata["authorization"], "Bearer diagnostic-fixture")
            for number in range(3):
                frame = self.Frame()
                frame.header.sequence = number + 1
                frame.vehicle.state.health = .75
                yield frame.SerializeToString()
                time.sleep(.01)

        with ThreadPoolExecutor(max_workers=1) as pool, TemporaryDirectory() as temporary:
            server = grpc.server(pool)
            server.add_generic_rpc_handlers((grpc.method_handlers_generic_handler(
                sdk.SERVICE, {"TelemetryStream": grpc.unary_stream_rpc_method_handler(frames)}),))
            port = server.add_insecure_port("127.0.0.1:0")
            self.assertGreater(port, 0)
            server.start()
            output = Path(temporary) / "session"
            try:
                with patch.object(sdk, "ENDPOINT", f"127.0.0.1:{port}"), patch(
                    "sys.argv", ["telemetry_diagnostics.py", "--duration", "1", "--output", str(output)]
                ), patch.object(diagnostic.getpass, "getpass", return_value="diagnostic-fixture"), redirect_stdout(io.StringIO()):
                    self.assertEqual(diagnostic.main(), 0)
                summary = json.loads((output / "summary.json").read_text())
                self.assertEqual(summary["frames"], 3)
                for path in output.iterdir():
                    self.assertNotIn(b"diagnostic-fixture", path.read_bytes())
            finally:
                server.stop(0).wait()


if __name__ == "__main__":
    unittest.main()
