"""Exercise gear transitions through the SDK wire format and pygame mixer."""


def check_gear(processor, frame):
    audio = processor.audio
    ship = frame.vehicle.state
    ship.class_name = "GearTest"
    state = ship.flight.state
    enum = state.DESCRIPTOR.fields_by_name["gear"].enum_type

    def step(gear, prox=1, height=150, speed=0, missile=1):
        if gear is None:
            state.ClearField("gear")
        else:
            name = "VEHICLE_COMPONENT_DEPLOYMENT_STATE_" + gear
            state.gear = enum.values_by_name[name].number
        ship.annunciators.prox = prox
        ship.annunciators.misl = missile
        ship.flight.instruments.radar_altitude = height
        ship.flight.instruments.vertical_speed_indicator = speed
        processor.process(type(frame).FromString(frame.SerializeToString()))
        if gear == "DEPLOYED":
            assert processor.active.isdisjoint({"RED", "YELLOW", "PULL"})
            assert processor.prox is None and processor.clear_at is None
            assert "PULL" not in processor.holds and "RED" not in processor.holds

    def quiet():
        assert audio.state is None
        assert not audio.tone.get_busy() and not audio.voice.get_busy()

    # Both proximity levels, including cancellation of existing audio.
    for prox, key in ((3, "YELLOW"), (4, "YELLOW"), (5, "RED"), (6, "RED")):
        processor.reset()
        step("RETRACTED", prox)
        assert audio.tone.get_sound() is audio.b[key]
        if key == "RED":
            assert audio.voice.get_sound() is audio.v[key]
        step("DEPLOYED", prox)
        quiet()
        step("DEPLOYED", prox)
        quiet()
        step("RETRACTING", prox)
        assert audio.tone.get_sound() is audio.b[key]
        step("DEPLOYED", prox)
        step("RETRACTED")
        quiet()

    # Cancel the combined woop and Pull Up loop even during its hold.
    processor.reset()
    step("RETRACTED", 5, 60, -20)
    assert audio.voice.get_sound() is audio.v["TERRAIN"]
    step("DEPLOYED", 5, 60, -20)
    quiet()
    step("RETRACTED", 5, 60, -20)
    assert audio.voice.get_sound() is audio.v["TERRAIN"]
    step("RETRACTED")
    assert audio.state == "PULL"
    step("DEPLOYED")
    quiet()
    step("RETRACTED")
    quiet()

    # Neither a simultaneous hazard nor changing gear should lose a crossing.
    processor.reset()
    step("RETRACTED", 5, 55, -15)
    step("DEPLOYED", 5, 49, -15)
    assert audio.voice.get_sound() is audio.v["50"]
    assert not audio.tone.get_busy()
    step("DEPLOYED", 3, 48, -15)
    assert audio.voice.get_sound() is audio.v["50"]

    processor.reset()
    step("RETRACTED", 5, 130, -50)
    assert audio.state == "PULL"
    step("DEPLOYED", 5, 125, -50, 6)
    assert audio.state == "SINK" and audio.voice.get_sound() is audio.v["SINK"]
    assert not audio.tone.get_busy() and audio.radar.get_sound() is audio.b["LOCK"]
    step("DEPLOYED", 5, 120, -50, 5)
    assert audio.state == "MISSILE" and audio.tone.get_sound() is audio.b["MISSILE"]
    state.is_landed = True
    step("DEPLOYED", 5, 115, -50)
    quiet()
    state.is_landed = False

    for gear in (None, "UNSPECIFIED", "DEPLOYING", "RETRACTING", "RETRACTED"):
        step("DEPLOYED", 5)
        quiet()
        step(gear, 5)
        assert audio.state == "RED"
        step(gear, 5, 60, -20)
        assert audio.state == "PULL"

    # Gear cycling must respect disabled alerts.
    processor.reset()
    processor.warnings.update(SINK=False, ALTITUDE=False, RED=False, PULL=False)
    step("DEPLOYED", 5, 55, -50)
    step("DEPLOYED", 5, 49, -15)
    step("RETRACTED", 5, 45, -15)
    quiet()
    processor.reset()
