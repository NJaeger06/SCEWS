
# SCSAM — Star Citizen Sound Assist Module

**Fly by instinct. Listen to your ship.**

![Status](https://img.shields.io/badge/Status-Alpha-orange)
![Version](https://img.shields.io/badge/Version-0.5.1-blue)
![Platform](https://img.shields.io/badge/Platform-Windows-blue)
![License](https://img.shields.io/badge/License-MIT-green)

## About

SCSAM is a free, open-source audio assistance system for Star Citizen, inspired by real-world aviation warning systems and the iconic "Bitching Betty".

The project uses Star Citizen's gRPC telemetry interface to monitor live ship conditions and provide custom audible warnings, improving situational awareness and cockpit immersion.

SCSAM is designed to operate externally, without modifying game files or automating player controls.

## Current Features

- Live ship telemetry monitoring
- Automatic ship detection
- Two-stage proximity warnings
- Enemy missile lock warning
- Incoming missile warning
- Custom voice announcements
- Intelligent warning prioritisation
- Automatic telemetry reconnection

## Project Status

**Version 0.5.1 — Early Alpha**

The core warning system has been tested in Arena Commander.

This project is under active development. Bugs, false warnings and compatibility issues may occur, particularly following Star Citizen updates.

## Requirements

- Windows
- Star Citizen
- Python 3.14 (current development environment)
- pygame-ce
- grpcio
- protobuf
- Compatible telemetry schema
- Compatible audio assets

## Installation

Full installation instructions and dependency files are currently being prepared.

### Enable Star Citizen Telemetry

Open PowerShell and enter:

    setx GRPC_CLIENT_SERVER_ENABLED true

Completely restart the RSI Launcher and Star Citizen after executing the command.

SCSAM connects to the local telemetry interface at:

    127.0.0.1:2942

### Running SCSAM

Once all dependencies and required assets are installed, launch Star Citizen and run:

    python main.py

### Telemetry Debugging

Developers can monitor available telemetry using:

    python telemetry_decoder.py

## Future Vision

The long-term goal of SCSAM is to become a modular, intelligent audio avionics assistance system.

Rather than simply repeating existing in-game warnings, SCSAM aims to combine available telemetry data to generate additional flight and combat advisories.

### Flight Assistance

- [ ] Ground Proximity Warning System (GPWS)
- [ ] Altitude monitoring
- [ ] Descent rate monitoring
- [ ] Predictive terrain warnings
- [ ] Landing assistance
- [ ] Distinct master obstacle warning

### Combat Assistance

- [ ] Outgoing missile lock confirmation
- [ ] Advanced radar warning receiver
- [ ] Hull damage warnings
- [ ] Shield warnings
- [ ] Component failure warnings
- [ ] Thruster warnings

### Resource Management

- [ ] Bingo fuel
- [ ] Bingo countermeasures
- [ ] Countermeasure depletion warnings
- [ ] Ammunition warnings, if supported by telemetry

### Customisation and Accessibility

- [ ] Custom voice packs
- [ ] Adjustable warning volumes
- [ ] Configurable warning priorities
- [ ] Individual warning toggles
- [ ] Graphical user interface
- [ ] Standalone Windows executable

## Contributing

Community contributions are welcome!

You do not need to be an experienced programmer to contribute.

Ways to help include:

- Exploring Star Citizen telemetry
- Developing new warning systems
- Reporting bugs
- Testing different ships
- Improving documentation
- Creating original warning sounds
- Suggesting new features
- Improving code performance and reliability

Feel free to open an issue, submit a pull request or propose an improvement.

## Development Philosophy

SCSAM is a passion project made by players, for players.

AI-assisted programming is openly acknowledged as part of the project's development process.

The intention is to keep SCSAM free, accessible and community-driven.

No subscriptions. No paywalls. No paid features.

## Licence

The original SCSAM source code is released under the MIT License.

Third-party audio assets, voice recordings and telemetry schemas may be subject to separate licensing conditions.

## Disclaimer

SCSAM is an unofficial community project and is not affiliated with, sponsored by or endorsed by Cloud Imperium Games or Roberts Space Industries.

Compatibility with future Star Citizen updates is not guaranteed.

---

**No mission too far. No task too small.**

— Jaeger, SCSAM Project
