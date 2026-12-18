# Tribalist 0.4.0 Streams

Esoteric Devices. Windows playtest, 18 December 2026. Built on the 0.3.1 platform with the Rainforest kick and four granular streams. Press L to toggle all leads or 1–4 to mute them separately. Shift-click a lead mute to fade over one master bar. The stream strips share their levels, clock and mute state across Mixer and Devices. The default Canopy theme adds an original pixel art faceplate and stereo peak meters. Earlier .emxstudy sessions remain readable. See docs/Start-here.txt for performance instructions, sample privacy and limitations. The app is separate from the current release.

## Build on Windows x64

Use Visual Studio 2026 with the desktop C++ workload, CMake and a checkout of JUCE 9.0.6. Pass the framework root explicitly when building outside the project workspace. The JUCE checkout and Microsoft runtime are external dependencies. Keep the tests and notices alongside the sources. From this folder, run in PowerShell with CMake on PATH.

```powershell
cmake -S . -B b -G "Visual Studio 18 2026" -A x64 -DEMX_BUILD_APP=ON -DEMX_JUCE_DIR=C:/path/to/JUCE
cmake --build b --config Release -- /m:1 /nodeReuse:false
ctest --test-dir b -C Release --verbose
.\b\Release\DeviceTests.exe --soak
.\b\Release\DeviceTour.exe Listening
```

The audio core uses C++17 without JUCE. With EMX_BUILD_APP=OFF the engine, tests and offline render tools can be built separately. DeviceTour uses the same engine, preset and event paths as the app and renders 48 kHz stereo PCM24. A 20 ms endpoint fade is applied to avoid an abrupt end. The 32-bar tour demonstrates both solo leads and group fades. The two Forest renders keep the same patches and change the seed.

Use a copy of the executable for standalone checks. The command wrapper logs source and executable hashes, uses the CMake installation that comes with Visual Studio and waits for the GUI to exit. Choose a fresh output directory for each run.

```powershell
New-Item -ItemType Directory -Path playtests/20261218-local
Copy-Item b/EmxStandalone_artefacts/Release/Tribalist.exe playtests/20261218-local/
.\run.ps1 appcheck ./playtests/20261218-local/Tribalist.exe -Arguments @('--check','playtests/20261218-local/checks')
.\run.ps1 hardware ./playtests/20261218-local/Tribalist.exe -Arguments @('--soak','playtests/20261218-local/silent.txt','90')
```

The hardware test uses the default shared WASAPI device and silences the output after processing. It cannot confirm what comes out of a speaker. For an optional speech check, put an authorized WAV named SpeechFixture.wav in the fresh checks directory before running the first command. Keep the test directory private.

## Source map

- core/Engine.cpp owns the master bar, immutable sample views, manual and generated routing, master stage and stop semantics.
- core/Forest.h holds the starter session and five patches. core/Devices.h defines parameter bounds and serialized defaults.
- core/RainKick.h generates the impact and pitched tail. core/Granular.h contains the four overlapping-grain voices, original source tapes, resonator, ring modulation and delays.
- core/Weave.h drives per-stream envelopes and phrases only during explicit GEN Weave. Each path uses a separate seed state. core/Engine.cpp owns the per-row sixteenth clocks, delayed onsets, session mute flags and cancellation. The six classic tracks use their original indices. Stream controls follow the Accent row.
- app/Panel.cpp and Studio.cpp draw and control the device page. SessionFile.cpp handles format versions 1 to 5, integrity checks and WAV import. A stream edit that needs v5 requires Save As from an earlier file. Exports.cpp renders programmed patterns and honours lead mutes on the mix. Solo stems deliberately include muted parts.
- tests/DeviceTests.cpp and app/Checks.cpp exercise the independent core and JUCE interface.

The application source carries AGPL-3.0-only identifiers. See notices/ for the licence and JUCE notices. No user recordings or private session files are included.


