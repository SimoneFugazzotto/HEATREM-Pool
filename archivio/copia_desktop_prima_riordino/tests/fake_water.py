"""Fluido matematico ARTIFICIALE per test, non usarlo per run HEATREM."""
from properties import WaterState
import math

class FakeWater:
    def saturation_temperature_C(self,p_Pa):
        return 295.0 if p_Pa>1e6 else 100.0
    def state(self,t_C,p_Pa):
        if t_C>=self.saturation_temperature_C(p_Pa):
            raise ValueError('test medium saturation')
        return WaterState(float(t_C),float(p_Pa),985.,4200.,4200.*t_C,0.0005,0.61,0.0003)
    def vapor_enthalpy_and_pressure(self,t_C):
        pv=611.0*math.exp(17.27*t_C/(t_C+237.3))
        return (2.5e6+4200*t_C,pv)

    def saturation_properties(self,p_Pa):
        from boiling import SaturationState,surface_tension_iapws
        ts=self.saturation_temperature_C(p_Pa)
        return SaturationState(ts,float(p_Pa),958.0,0.62,4200.,0.00028,0.68,
                               2.26e6,surface_tension_iapws(ts))
