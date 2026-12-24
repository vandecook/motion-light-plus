"""Behaviour tests: the blueprint runs in a real Home Assistant core with a simulated clock."""
import asyncio
import logging
import os
import shutil
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import async_fire_time_changed

BP = Path(os.environ.get("BLUEPRINT") or Path(__file__).parents[1] / "blueprints/automation/motion_light_plus.yaml")
TZ = ZoneInfo("Europe/Vienna")
S1, S2, L1, L2 = "binary_sensor.m1", "binary_sensor.m2", "light.a", "light.b"
LUX, OVR, BTN, OFF = "sensor.lux", "input_boolean.ovr", "input_button.clean", "input_boolean.off"
BASE = {
    "motion_sensors": [S1], "light_entity": L1, "no_motion_wait": 30,
    "normal_brightness": 80, "night_brightness": 20, "sleep_brightness": 5,
}


class Env:
    def __init__(self, hass, freezer):
        self.hass, self.freezer, self.calls, self.log = hass, freezer, [], []
        self.latency = 0

    def on(self, e=L1):
        return self.hass.states.is_state(e, "on")

    def pct(self, e=L1):
        return round(self.hass.states.get(e).attributes.get("brightness", 0) / 2.55)

    async def set(self, entity, state, **attrs):
        self.hass.states.async_set(entity, state, attrs)
        await self.settle()

    async def settle(self):
        # async_block_till_done() would wait for the running delay, so just spin the loop.
        for _ in range(60):
            await asyncio.sleep(0)

    async def go(self, seconds, step=1):
        for _ in range(int(seconds / step)):
            self.freezer.tick(step)
            async_fire_time_changed(self.hass)
            await self.settle()

    async def at(self, hhmmss, day=15):
        h, m, s = map(int, hhmmss.split(":"))
        self.freezer.move_to(datetime(2026, 1, day, h, m, s, tzinfo=TZ))
        async_fire_time_changed(self.hass)
        await self.settle()

    @property
    def runs(self):
        return len(self.log)


@pytest.fixture
async def env(hass, freezer, caplog):
    await hass.config.async_set_time_zone("Europe/Vienna")
    e = Env(hass, freezer)
    freezer.move_to(datetime(2026, 1, 15, 12, 0, 0, tzinfo=TZ))
    dst = Path(hass.config.path("blueprints/automation/t"))
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copy(BP, dst / "mlp.yaml")

    async def turn(call):
        ids = call.data["entity_id"]
        ids = [ids] if isinstance(ids, str) else ids
        e.calls.append((call.service, dict(call.data)))
        for i in ids:
            if e.latency:
                await asyncio.sleep(0)
            if call.service == "turn_on":
                hass.states.async_set(i, "on", {"brightness": round(call.data["brightness_pct"] * 2.55)},
                                      context=call.context)
            else:
                hass.states.async_set(i, "off", {}, context=call.context)

    hass.services.async_register("light", "turn_on", turn)
    hass.services.async_register("light", "turn_off", turn)
    for s in (S1, S2, L1, L2, OVR, OFF):
        hass.states.async_set(s, "off")
    hass.states.async_set(LUX, "10")
    hass.states.async_set(BTN, "unknown")
    hass.bus.async_listen("automation_triggered", lambda ev: e.log.append(ev))

    async def start(**inputs):
        assert await async_setup_component(hass, "automation", {"automation": {
            "id": "x", "alias": "x", "use_blueprint": {"path": "t/mlp.yaml", "input": {**BASE, **inputs}}}})
        await e.settle()
        assert hass.states.get("automation.x").state == "on"
        await e.go(200, 50)
        e.calls.clear()
        e.log.clear()
        return e

    yield start
    # Turning the automation off cancels a pending delay.
    if hass.services.has_service("automation", "turn_off"):
        await hass.services.async_call("automation", "turn_off", {"entity_id": "all"}, blocking=True)
    shutil.rmtree(dst, ignore_errors=True)
    bad = [r.getMessage() for r in caplog.records
           if r.levelno >= logging.WARNING and ("automation" in r.name or "template" in r.name)]
    assert bad == []


async def press(e):
    await e.set(BTN, e.hass.states.get(BTN).state and datetime.now(TZ).isoformat())


async def test_basic(env):
    e = await env()
    await e.set(S1, "on")
    assert e.on() and e.pct() == 80 and e.calls[0][1]["color_temp_kelvin"] == 4000
    await e.go(600, 10)
    assert e.on()
    await e.set(S1, "off")
    await e.go(29)
    assert e.on()
    await e.go(3)
    assert not e.on()
    assert [c[0] for c in e.calls] == ["turn_on", "turn_off"]


async def test_new_motion_restarts_delay(env):
    e = await env(no_motion_wait=300)
    await e.set(S1, "on"); await e.go(5)
    await e.set(S1, "off"); await e.go(100)
    await e.set(S1, "on"); await e.go(190)
    await e.set(S1, "off"); await e.go(295)
    assert e.on()
    await e.go(8)
    assert not e.on()


async def test_all_sensors_clear(env):
    e = await env(motion_sensors=[S1, S2])
    await e.set(S1, "on"); await e.set(S2, "on")
    await e.set(S1, "off"); await e.go(60)
    assert e.on()
    await e.set(S2, "off"); await e.go(33)
    assert not e.on()


async def test_only_configured_entities_start_runs(env):
    e = await env(illuminance_sensor=LUX, override_switch=OVR, cleaning_button=BTN,
                  automation_disable_switch=OFF, night_switch="input_boolean.unused")
    for i in range(50):
        await e.set(f"sensor.other_{i % 5}", str(i))
        await e.set("binary_sensor.other", "on" if i % 2 else "off")
        await e.set("sun.sun", "above_horizon", elevation=i - 25)
        await e.set("input_boolean.unused", "on" if i % 2 else "off")
        await e.set(LUX, str(i + 200))
        await e.set(OVR, "off", friendly_name=str(i))
        await e.set(BTN, "unknown", friendly_name=str(i))
    await e.go(7200, 60)
    assert e.runs == 0 and e.calls == []


def test_no_global_listener():
    text = BP.read_text()
    assert "event_type: state_changed" not in text
    assert "trigger: time_pattern" not in text
    assert "trigger: template" not in text


async def test_lux(env):
    e = await env(illuminance_sensor=LUX, lux_threshold=50)
    await e.set(LUX, "100"); await e.set(S1, "on")
    assert not e.on()
    await e.go(300, 10)
    await e.set(LUX, "20")
    assert e.on()


async def test_manual_off_not_relit_by_lux(env):
    e = await env(illuminance_sensor=LUX, lux_threshold=50)
    await e.set(S1, "on"); await e.set(LUX, "100"); await e.go(300, 10)
    await e.set(L1, "off"); await e.go(20)
    await e.set(LUX, "10")
    assert not e.on()


@pytest.mark.parametrize("fallback,sun,expected", [
    ("off", "below_horizon", False), ("on", "above_horizon", True),
    ("sun", "below_horizon", True), ("sun", "above_horizon", False)])
async def test_lux_fallback(env, fallback, sun, expected):
    e = await env(illuminance_sensor=LUX, lux_fallback=fallback)
    await e.set("sun.sun", sun); await e.set(LUX, "unavailable")
    await e.set(S1, "on")
    assert e.on() is expected


async def test_night_and_mode_switch_while_present(env):
    e = await env(sleep_enabled=False, night_no_motion_wait=0)
    await e.at("21:59:00"); await e.set(S1, "on")
    assert e.pct() == 80
    await e.go(62)
    assert e.pct() == 20
    await e.go(600, 10); await e.set(S1, "off"); await e.go(1)
    assert not e.on()
    await e.at("05:59:00", 16); await e.set(S1, "on")
    assert e.pct() == 20
    await e.go(62)
    assert e.pct() == 80


async def test_sleep_limit_and_reactivation(env):
    e = await env(sleep_enabled=True, sleep_max_duration=10, sleep_start="22:00:00")
    await e.at("23:00:00"); await e.set(S1, "on")
    assert e.pct() == 5
    await e.go(9); assert e.on()
    await e.go(3); assert not e.on()
    await e.go(100, 5); assert not e.on()
    await e.set(S1, "off"); await e.go(2); await e.set(S1, "on")
    assert e.on()


async def test_sleep_limit_not_extended(env):
    e = await env(sleep_enabled=True, sleep_max_duration=20)
    await e.at("23:45:00")
    for _ in range(3):
        await e.set(S1, "on"); await e.go(3); await e.set(S1, "off"); await e.go(3)
    assert e.on()
    await e.go(4)
    assert not e.on()


async def test_sleep_wait_zero(env):
    e = await env(sleep_enabled=True, sleep_max_duration=30, sleep_no_motion_wait=0)
    await e.at("23:45:00"); await e.set(S1, "on"); await e.go(10)
    assert e.on()
    await e.set(S1, "off"); await e.go(1)
    assert not e.on()


async def test_sleep_start_with_presence(env):
    e = await env(sleep_enabled=True, sleep_max_duration=60)
    await e.at("23:20:00"); await e.set(S1, "on"); await e.go(602, 1)
    assert e.pct() == 5
    await e.go(50); assert e.on()
    await e.go(12); assert not e.on()


async def test_cleaning_during_sleep_not_cut(env):
    e = await env(sleep_enabled=True, sleep_max_duration=60, cleaning_button=BTN, cleaning_duration=600,
                  cleaning_brightness=90)
    await e.at("23:29:50"); await e.set(S1, "on"); await e.go(30)
    await press(e); assert e.pct() == 90
    await e.go(590, 5); assert e.on() and e.pct() == 90
    await e.go(15); assert e.pct() == 5
    await e.go(65); assert not e.on()


async def test_cleaning_end(env):
    e = await env(cleaning_button=BTN, cleaning_duration=600, illuminance_sensor=LUX, lux_threshold=50)
    await press(e); assert e.pct() == 100
    await e.go(300, 5); await press(e); await e.go(590, 5); assert e.on()
    await e.go(15); assert not e.on() and e.calls[-1][1]["transition"] == 2
    await press(e); await e.set(S1, "on"); await e.set(LUX, "500"); await e.go(610, 5)
    assert e.on() and e.pct() == 80


async def test_override(env):
    e = await env(override_switch=OVR, override_brightness=60)
    await e.set(OVR, "on"); assert e.pct() == 60
    await e.set(S1, "on"); assert e.pct() == 60
    await e.set(S1, "off"); await e.go(3600, 60); assert e.on()
    await e.set(OVR, "unavailable"); await e.go(20); assert e.on()
    await e.set(OVR, "on"); await e.set(OVR, "off"); await e.go(1); assert not e.on()
    await e.set(OVR, "on"); await e.set(S1, "on"); await e.set(OVR, "off")
    assert e.on() and e.pct() == 80


async def test_override_end_in_sleep_is_limited(env):
    e = await env(override_switch=OVR, sleep_enabled=True, sleep_max_duration=60)
    await e.at("23:45:00"); await e.set(OVR, "on"); await e.set(S1, "on"); await e.go(300, 10)
    await e.set(OVR, "off"); assert e.pct() == 5
    await e.go(55); assert e.on()
    await e.go(8); assert not e.on()


async def test_unavailable_sensor(env):
    e = await env(watchdog_timeout=900)
    await e.set(S1, "on"); await e.go(60); await e.set(S1, "unavailable")
    await e.go(800, 10); assert e.on()
    await e.go(110, 5); assert not e.on()


async def test_manual_light_watchdog(env):
    e = await env(watchdog_timeout=900, sleep_enabled=True)
    await e.set(L1, "on", brightness=100)
    await e.go(890, 10); assert e.on()
    await e.go(20); assert not e.on()
    # a long motion phase must not shorten the delay
    await e.set(S1, "on"); await e.go(1200, 10); await e.set(S1, "off")
    await e.go(28); assert e.on()
    await e.go(5); assert not e.on()


async def test_respect_manual(env):
    e = await env(respect_manual=True)
    await e.set(S1, "on"); await e.go(20)
    await e.set(L1, "on", brightness=102); await e.set(S1, "off"); await e.go(5)
    await e.set(S1, "on"); assert e.pct() == 40
    await e.set(S1, "off"); await e.go(33); assert not e.on()
    await e.set(S1, "on"); assert e.pct() == 80


async def test_manual_overwritten_by_default(env):
    e = await env()
    await e.set(L1, "on", brightness=102); await e.go(60); await e.set(S1, "on")
    assert e.pct() == 80


async def test_disabled(env):
    e = await env(automation_disable_switch=OFF, override_switch=OVR, cleaning_button=BTN, watchdog_timeout=60)
    await e.set(S1, "on"); await e.set(S1, "off"); await e.set(OFF, "on"); await e.go(60)
    assert e.on()
    e.calls.clear()
    await e.set(S1, "on"); await e.set(OVR, "on"); await e.set(OVR, "off"); await press(e); await e.set(S1, "off")
    assert e.calls == []
    await e.go(3600, 60)
    await e.set(OFF, "off"); await e.go(50); assert e.on() and e.calls == []
    await e.go(15); assert not e.on()


async def test_modes_by_entity_and_sun(env):
    N, Z = "input_boolean.night", "input_boolean.sleep"
    e = await env(night_source="entity", night_switch=N, sleep_enabled=True, sleep_source="entity", sleep_switch=Z,
                  sleep_max_duration=60)
    await e.set(N, "off"); await e.set(Z, "off")
    await e.set(S1, "on"); assert e.pct() == 80
    await e.set(N, "on"); assert e.pct() == 20
    await e.set(Z, "on"); assert e.pct() == 5
    await e.set(Z, "off"); assert e.pct() == 20
    await e.set(N, "off"); assert e.pct() == 80


async def test_mode_by_sun(env):
    e = await env(night_source="sun", night_sun_elevation=-4)
    await e.set("sun.sun", "above_horizon", elevation=5)
    await e.set(S1, "on"); assert e.pct() == 80
    await e.set("sun.sun", "below_horizon", elevation=-5); assert e.pct() == 20
    n = e.runs
    await e.set("sun.sun", "below_horizon", elevation=-8); assert e.runs == n
    await e.set("sun.sun", "below_horizon", elevation=-3); assert e.pct() == 80


async def test_multiple_lights_and_area(env, hass):
    from homeassistant.helpers import area_registry as ar, entity_registry as er
    area = ar.async_get(hass).async_create("Flur")
    reg = er.async_get(hass)
    ent = reg.async_get_or_create("light", "demo", "c", suggested_object_id="c")
    reg.async_update_entity(ent.entity_id, area_id=area.id)
    hass.states.async_set(ent.entity_id, "off")
    e = await env(light_entity=[L1, L2], additional_lights={"area_id": area.id})
    e.latency = 1
    await e.set(S1, "on")
    assert e.on(L1) and e.on(L2) and e.on(ent.entity_id)
    await e.set(S1, "off"); await e.go(33)
    assert not (e.on(L1) or e.on(L2) or e.on(ent.entity_id))


async def test_custom_actions(env, hass):
    ev = []
    for n in ("mlp_on", "mlp_off"):
        hass.bus.async_listen(n, lambda x: ev.append(x.event_type))
    e = await env(turn_on_actions=[{"event": "mlp_on"}], turn_off_actions=[{"event": "mlp_off"}])
    await e.set(S1, "on"); await e.set(S1, "off"); await e.go(33)
    assert ev == ["mlp_on", "mlp_off"]


async def test_no_color_temp(env):
    e = await env(color_temp_enabled=False)
    await e.set(S1, "on")
    assert "color_temp_kelvin" not in e.calls[0][1]


async def test_ha_start(env, hass):
    from homeassistant.core import CoreState
    hass.set_state(CoreState.not_running)
    hass.states.async_set(L1, "on", {"brightness": 200})
    e = await env(startup_delay=30)
    await e.set(S1, "unknown")
    await hass.async_start()
    await e.settle()
    await e.go(10); await e.set(S1, "off")  # sensor reports late, must not lose the start run
    await e.go(45); assert e.on()
    await e.go(8); assert not e.on()


async def test_cleaning_resumes_after_reload(env, hass):
    e = await env(cleaning_button=BTN, cleaning_duration=600)
    await press(e); await e.go(100, 10)
    await hass.services.async_call("automation", "turn_off", {"entity_id": "automation.x"}, blocking=True)
    await hass.services.async_call("automation", "turn_on", {"entity_id": "automation.x"}, blocking=True)
    hass.bus.async_fire("automation_reloaded"); await e.settle()
    await e.go(480, 10); assert e.on()
    await e.go(30); assert not e.on()


async def test_config_from_1_2_keeps_working(env):
    """Inputs as stored by a 1.2.2 instance: no new keys, light as plain string."""
    e = await env(illuminance_sensor=LUX, lux_threshold=20, night_start="19:30:00", night_brightness=5,
                  normal_brightness=28, sleep_start="22:00:00", sleep_color_temp=2516, night_color_temp=2516,
                  sleep_max_duration=10, sleep_enabled=True, normal_color_temp=2394, normal_fade_in=2,
                  sleep_fade_in=2)
    await e.set(S1, "on"); assert e.pct() == 28
    await e.set(S1, "off"); await e.go(33); assert not e.on()
    await e.at("20:00:00"); await e.set(S1, "on"); await e.go(10); await e.set(S1, "off")
    await e.go(28); assert e.on() and e.pct() == 5
    await e.go(5); assert not e.on()
    await e.at("23:00:00"); await e.set(S1, "on"); await e.go(12); assert not e.on()


async def test_slow_lights_are_all_switched(env):
    """The state change of the first light must not abort the call for the others."""
    e = await env(light_entity=[L1, L2])
    hass = e.hass

    async def slow(call):
        for i in call.data["entity_id"]:
            for _ in range(5):
                await asyncio.sleep(0)
            hass.states.async_set(i, "on", {"brightness": 204}, context=call.context)

    hass.services.async_register("light", "turn_on", slow)
    await e.set(S1, "on"); await e.settle()
    assert e.on(L1) and e.on(L2)
