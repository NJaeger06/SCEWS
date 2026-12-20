def check_shields(processor, msg):
    ship = msg.vehicle.state
    power = ship.power
    power.powerplants = power.shield_generators = power.shield_emitters = True
    t = 0
    def step(level, expected=None, dt=.25):
        nonlocal t
        t += dt
        ship.shields.level = level
        frame = type(msg).FromString(msg.SerializeToString()).vehicle.state
        processor.update_shields(frame, t)
        assert list(processor.pending) == ([expected] if expected else []), (level,processor.pending)
        processor.pending.clear()
    for flag in ("powerplants", "shield_generators", "shield_emitters"):
        step(1)
        step(0)
        setattr(power, flag, False)
        step(0)
        step(.1)
        step(0)
        setattr(power, flag, True)
        for value in (0,.05,.15,.2,.30,.5):
            step(value)
    for value,key in ((.30,"SH_LOW"),(.15,"SH_CRIT"),(0,"SH_DOWN")):
        step(value)
        step(value,key)
        step(value)
    for value in (.01,.14,.16,.29,.31,.32,.8):
        step(value)
    step(.12)
    step(.12,"SH_CRIT")
    step(.16)
    step(.14)
    step(.14)
    step(.7)
    step(0)
    step(0,"SH_DOWN")
    step(.6)
    step(.1)
    step(.11)
    step(.11)
    ship.ClearField("shields")
    processor.update_shields(ship,t)
    step(0)
    step(0)

    step(.9)
    step(.28)
    step(.281)
    step(.28,"SH_LOW")
    step(.8)
    step(.1)
    step(.11)
    # Out-of-range samples invalidate the baseline, never change units.
    for value in (100,30,29,15,14,1.1,-1,float("nan"),0):
        step(value)
