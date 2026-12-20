"""Read-only Star Citizen Alpha 5.0 client, SDK sc-5.0.4."""
from pathlib import Path

import grpc
from google.protobuf import descriptor_pb2, descriptor_pool, message_factory

ENDPOINT = "127.0.0.1:2942"
SCHEMA_PATH = Path(__file__).resolve().parent / "SDK" / "telemetry.desc"
SERVICE = "sc.game.telemetry.v1.GameTelemetryService"


def load_schema():
    files = descriptor_pb2.FileDescriptorSet.FromString(SCHEMA_PATH.read_bytes())
    pool = descriptor_pool.DescriptorPool()
    # protoc --include_imports puts dependencies before the importing file.
    for file in files.file:
        pool.Add(file)
    method = pool.FindServiceByName(SERVICE).methods_by_name["TelemetryStream"]
    if not method.server_streaming or method.client_streaming:
        raise ValueError("Unsupported telemetry stream type")
    return method


def valid_passphrase(value):
    return (1 <= len(value) <= 128 and value.isascii()
            and value.isprintable() and bool(value.strip()))


def open_channel():
    return grpc.insecure_channel(ENDPOINT, options=(
        ("grpc.enable_http_proxy", 0), ("grpc.enable_retries", 0),
    ))


def subscribe(channel, method, passphrase):
    if not valid_passphrase(passphrase):
        raise ValueError("Invalid Game Telemetry Passphrase")
    request = message_factory.GetMessageClass(method.input_type)
    response = message_factory.GetMessageClass(method.output_type)
    stream = channel.unary_stream(
        f"/{method.containing_service.full_name}/{method.name}",
        request_serializer=request.SerializeToString,
        response_deserializer=response.FromString,
    )
    return stream(request(), metadata=(("authorization", "Bearer " + passphrase),))
