
# Star Citizen Telemetry Schema

SCSAM requires a compatible Protobuf descriptor to decode Star Citizen's gRPC telemetry stream.

## Installation

Open PowerShell in the SCSAM project directory and execute:

    New-Item -ItemType Directory -Force Schema

    Invoke-WebRequest -Uri "https://raw.githubusercontent.com/Sokren/sc-telemetry-deck/main/schema/sc_extrait.desc" -OutFile "Schema/sc_extrait.desc"

## Credits

Special thanks to Sokren and the SC Telemetry Deck project for making their telemetry research available to the community.

Upstream repository:
https://github.com/Sokren/sc-telemetry-deck

## Compatibility

Star Citizen telemetry may change between game updates.

The downloaded schema must be compatible with the installed game version.

## Licensing

The telemetry descriptor is an external dependency and is not covered by SCSAM's MIT licence.
Consult the upstream project for applicable licensing conditions.
