"""Estimates the electrical power and energy of the heat pump, which does not measure them itself.

The numbers are in power_estimate.yml. Nothing here depends on Home Assistant.
"""
import os
import yaml

# What the estimate is made from
TAG_PERCENT = '2_PRIKAZ_Reg_temp_vode'
TAG_OUTSIDE = '2_Temp_Zunanja'
TAG_WATER = '2_Poti1'
TAG_STATE = '2_Rezim_delov_TC'
TAG_PUMP = '2_Vklop_C0'


def read_settings():
    current_dir = os.path.dirname(os.path.realpath(__file__))
    with open(f'{current_dir}/power_estimate.yml', mode='r', encoding='utf8') as f:
        return yaml.safe_load(f)


class PowerEstimate:
    def __init__(self, settings):
        self.settings = settings
        # When it already heats at the first look, after a restart of Home Assistant, that is no start of the heat pump
        self._heating_since = float('-inf')

    def update(self, data, now):
        """Watts for what the heat pump reports, or None if it can not be told. now: seconds of a clock that only goes forward."""
        state = self._value(data, TAG_STATE)
        percent = self._value(data, TAG_PERCENT)

        if state != 'heating' or not percent:
            self._heating_since = None  # the next heating is a new start
        if state == 'defrost':
            return self.settings['defrost']
        if state == 'idle' or (state == 'heating' and percent == 0):
            return self.settings['pump'] if self._value(data, TAG_PUMP) else 0
        if state != 'heating' or percent is None:
            return None  # cooling was never measured

        if self._heating_since is None:
            self._heating_since = now
        outside = self._temperature(data, TAG_OUTSIDE)
        water = self._temperature(data, TAG_WATER)
        if outside is None or water is None:
            return None
        return round(min(self._steady(percent, outside, water), self._start_limit(now)))

    def _steady(self, percent, outside, water):
        s = self.settings
        step = next((x for x in s['steps'] if percent <= x['up_to']), s['steps'][-1])
        watts = step['cold'] if outside < s['cold_below'] else step['mild']
        return max(watts + s['per_water_degree'] * (water - s['water_reference']), 0)

    def _start_limit(self, now):
        s = self.settings
        minutes = (now - self._heating_since) / 60
        return s['start_limit'] + s['start_rise'] * max(minutes - s['start_minutes'], 0)

    @staticmethod
    def _value(data, tag):
        sensor = data.get(tag)
        return sensor.value if sensor else None

    def _temperature(self, data, tag):
        value = self._value(data, tag)
        # -999.9 is what the heat pump reports for a sensor that is not there
        return value if isinstance(value, (int, float)) and value > -100 else None


class EnergyCount:
    """Adds up watts to kWh. What was drawn counts until the next report; a gap in the reports does not count."""
    LONGEST = 300  # seconds between two reports, more is a gap

    def __init__(self):
        self.kwh = 0.0
        self._last = None

    def add(self, watts, now):
        """watts from now on, or None if not known."""
        if self._last is not None:
            before, since = self._last
            if now - since <= self.LONGEST:
                self.kwh += before * (now - since) / 3_600_000
        self._last = None if watts is None else (watts, now)
