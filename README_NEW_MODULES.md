# Life in Paradise — New Modules (`jobs_sim`, `driving_sim`, `sound_gen`)

Three modular, zero-dependency, screen-reader-ready (Persian `fa` & English `en`) Python packages designed for `omidbadv/life-in-paradise`.

## Packages
- **`jobs_sim/`**: Interactive shift/action job simulators for 8 Paradise careers (`transit_driver`, `doctor_paramedic`, `firefighter`, `chef`, `engineer_mechanic`, `software_developer`, `teacher`, `shopkeeper`) with stamina/energy/stress/reputation/XP/leveling/salary, optional `weather_time` modifiers, `aria-live` announcements, and JSON save/load.
- **`driving_sim/`**: Accessible driving simulator for `car`, `motorcycle`, and `bicycle` with speed, gears/RPM (or cadence for bicycle), lanes, braking, fuel/stamina/tire wear, traffic signals, road hazards/collisions, weather grip/visibility hooks for `weather_time`, turn-by-turn announcements, and JSON save/load.
- **`sound_gen/`**: Pure-Python (`wave`, `struct`, `math`, `random`) 16-bit PCM procedural synthesizer producing real playable mono/stereo `.wav` files (19 presets across driving, job/UI, and weather/ambience), safe normalization (zero clipping), WAV validator, and `sound_manifest.json`.

## Quick Integration Example
```python
from weather_time import WeatherTimeManager
from jobs_sim import JobSimulator
from driving_sim import DrivingSimulator, VehicleClass
from sound_gen import generate_all_presets

wt = WeatherTimeManager(seed=42)
jobs = JobSimulator(seed=42)
drive = DrivingSimulator(VehicleClass.CAR, seed=42)

jobs.start_shift("transit_driver", lang="fa")
res = jobs.perform_task(quality=1.2, weather_time=wt, lang="fa")
print(res["announcement"]["text"])

drive_step = drive.step(dt_seconds=1.5, throttle=0.8, weather_time=wt, lang="fa")
print(drive_step["telemetry"]["text"], drive_step["sound_events"])

# Generate real playable .wav files + manifest JSON
generate_all_presets("assets/sounds")
```

## Git Push Commands (Local)
```bash
git checkout expansion/paradise-5300km2-core
git checkout -b feature/jobs-driving-sound
unzip -o /path/to/life_in_paradise_jobs_driving_sound.zip -d .
pytest -v tests/test_jobs_sim.py tests/test_driving_sim.py tests/test_sound_gen.py
git add jobs_sim driving_sim sound_gen tests/test_jobs_sim.py tests/test_driving_sim.py tests/test_sound_gen.py README_NEW_MODULES.md
git commit -m "Add jobs_sim, driving_sim, and pure-Python sound_gen packages with tests"
git push -u origin feature/jobs-driving-sound
```
