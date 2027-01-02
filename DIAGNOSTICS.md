# Telemetry diagnostic recorder

Use this separate tool to investigate missile seeker state without changing SCEWS's warning logic. It subscribes only to the official local telemetry stream. It never calls game-action RPCs, reads game memory or sends flight controls.

The bundled sc-5.0.4 schema has missile operator mode, weapon `ready_to_fire`, and incoming-warning annunciators. It has no explicitly named outgoing seeker acquisition/confirmed-lock field. Those other fields must not be treated as proof of missile lock. `vehicle.state.health` is an optional overall item/Maelstrom health ratio, not a documented destruction-critical hull pool.

## Run on the game PC

Use Python 3.12 (64-bit). Extract the complete diagnostic package or run from the source folder. Open a terminal in that folder:

```powershell
python -m pip install grpcio protobuf
python telemetry_diagnostics.py --schema-only
python telemetry_diagnostics.py --guided
```

Or run `Install_Diagnostic_Dependencies.bat` once, then `5_Telemetry_Diagnostics.bat`. The diagnostic is separate from the SCEWS executable; it does not require pygame, audio devices or a rebuild of the app.

Enable **Local Services Access: Local Only** and **Game Telemetry: Yes** in Star Citizen. Leave **Game Telemetry Actions** off. Enter the **Game Telemetry Passphrase** at the hidden console prompt; do not enter your RSI password. To use the running game's local profile on Windows instead:

```powershell
python telemetry_diagnostics.py --guided --auto
```

The passphrase stays in memory and is not included in reports. Connection errors record only the gRPC status code, not server details or authentication metadata. Reports do contain gameplay telemetry, potentially including position, character vitals and shard information. They stay on your PC; review before sharing.

## Missile-lock test

Use Arena Commander with a willing org mate or a predictable target. Keep the same ship, missile type and selected target where possible. Record the game video for comparison with telemetry timestamps.

The recorder prompts for these stages:

1. Baseline: SCM, no target, missile mode off.
2. Radar target: target selected while outside missile mode.
3. Missile mode with no confirmed seeker lock.
4. Acquiring: attempt seeker acquisition.
5. Confirmed lock: verify the game HUD shows a completed lock, hold it and do not fire.
6. Lock lost: break seeker lock while retaining the selected target if possible.

For each stage, press Enter in the console and return to the game. There are five settling seconds before the named stage starts, followed by twelve capture seconds. Setup frames are retained under a separate label. At the end, a console bell may sound depending on terminal settings; return to the console for the next prompt.

Labels are your annotations, not detections. Acquisition can complete during the acquiring stage; note the actual moment in your video. Repeat several lock/loss cycles and compare against radar targeting, entering/exiting missile mode, weapon-power changes and targets that cannot be locked. Repeat with another ship or missile before deciding that a field is a reliable seeker signal.

For a continuous three-minute capture without prompts:

```powershell
python telemetry_diagnostics.py --auto --duration 180
```

`--seconds` changes each guided stage's duration; `--settle` changes the return-to-game delay. Ctrl+C stops and saves. The recorder stops at 100 MiB of capture data by default; `--max-mb` changes that limit. It does not reconnect automatically, so a connection break is visible rather than silently joining separate sessions.

## Results

The console prints the exact session folder. It is normally under `%LOCALAPPDATA%\SCEWS\Diagnostics` (or the existing SCSAM data folder for upgrades). `--output PATH` chooses a new folder, which must not already exist.

- `schema.json`: all recursively reachable message types, field numbers, presence rules, enum values and candidate field names, including fields never received in this session.
- `schema.desc`: the exact bundled descriptor used to decode this session.
- `frames.jsonl`: every received frame's full decoded field values, changes, removals, phase label, elapsed time and serialized protobuf payload encoded as base64. No sampling filter is applied. It cannot capture frames the game never sends or that are lost before delivery.
- `summary.json`: observed paths, counts per phase, all field-change counts and first/last snapshots for each phase.
- `report.txt`: readable candidate-change summary.

Zero and false values are included for scalar fields without presence tracking. Missing optional fields are omitted and their disappearance is recorded. Repeated fields use array positions, not stable weapon identities. Changing list order can therefore produce apparent weapon changes.

Schema-unknown protobuf bytes are retained in each payload and counted, including unknown nested data. Their presence could indicate a schema mismatch; it does not establish what the fields mean. A diagnostic cannot reveal a state that the game does not transmit. A correlated field is a lead for testing, not confirmation that a reliable lock-warning feature is possible.

## Offline verification

```powershell
python -m unittest diagnostic_test.py
```

Tests use synthetic frames and a temporary local server; no game or real passphrase is needed. Live missile-lock testing must be performed on the game PC.
