# Geant4 Simulation of a Cherenkov Detector and a NaI Scintillation Spectrometer (Co-60 and Cs-137)

![Geant4](https://img.shields.io/badge/Geant4-11.x-blue)
![C++](https://img.shields.io/badge/C%2B%2B-17-orange)
![Multithreaded](https://img.shields.io/badge/run%20manager-multithreaded-green)

A Geant4 application with **two detector models** that can be switched at run time:

| | Model 1: **Aerogel Cherenkov detector** | Model 2: **NaI scintillation spectrometer** |
|---|---|---|
| Source | 10 GeV protons / pions (particle gun) | Co-60 and Cs-137 radioactive sources at rest |
| Detector | aerogel radiator (n = 1.1) + pixelated photon-detector plane (configurable grid, wavelength-dependent quantum efficiency) | hollow NaI cylinder surrounding the source |
| Observable | ring of Cherenkov photons on the pixel plane | energy deposited per decay, i.e. a gamma-ray spectrum |
| Validation | photon yield and ring radius checked against optics | peak positions checked against a **lab gamma-ray spectrometer** (Nucleonix GR 611M) |

---

## Results at a glance

- **Cherenkov model.** A 10 GeV proton produces **600 photons per event**; the Frank–Tamm formula predicts 593. The photons form a ring of mean radius **11.6 cm** on the detector plane; Cherenkov angle plus refraction at the aerogel/air surface predicts 11.5 cm. Particles below the Cherenkov threshold (protons below about 2 GeV/c) produce no light.
- **Cs-137 and Co-60 spectra.** The simulation gives one photopeak at **0.662 MeV** for Cs-137, and photopeaks at **1.173 MeV and 1.333 MeV** (plus a 2.506 MeV sum peak) for Co-60.
- **Comparison with the lab.** The spectrometer's gain was set with the Cs-137 662 keV line on an oscilloscope. In the lab's lower-level-discriminator (LLD) scan, the two Co-60 photopeaks appear at **7.42 V and 8.41 V**. These two peaks alone give a linear calibration of **6.19 V/MeV**. With only that calibration, the third lab feature (the bump at 1.47 V) falls at **0.212 MeV**, matching the **0.210–0.214 MeV** Compton-backscatter energy from kinematics. See [Comparison with the lab spectrometer](#comparison-with-the-lab-spectrometer), which also lists what does *not* agree.

![Geant4 vs lab](docs/figures/co60_geant4_vs_lab.png)

---

## Repository layout

```
.
├── CMakeLists.txt        # builds `sim`; copies *.mac and *.dat into build/ and re-copies on change
├── sim.cc                # main(): multithreaded run manager, UI / macro handling, Co-60 decay threshold
├── construction.cc/.hh   # geometry: world, Cherenkov setup, NaI scintillator; UI commands /detector/...
├── physics.cc/.hh        # EM + optical + decay + radioactive-decay physics
├── generator.cc/.hh      # primary generator (particle gun; radioactive ion at rest)
├── detector.cc/.hh       # sensitive detector: photon hits, quantum efficiency (eff.dat)
├── event.cc/.hh          # per-event energy deposit
├── stepping.cc/.hh       # adds up the energy deposited inside the scoring volume
├── action.cc/.hh         # user-action initialisation (master and worker threads)
├── run.cc/.hh            # run action, ROOT output
├── eff.dat               # quantum efficiency table: wavelength [nm]  QE [%]
├── run_proton.mac        # Cherenkov run (10 GeV protons)
├── co60.mac, cs137.mac   # scintillator runs (Co-60, Cs-137)
├── det.mac, scandet.mac  # pixel-grid scan
├── vis.mac, rebuild.mac  # visualisation, and rebuild after a geometry change
├── analysis/             # Geant4-vs-lab comparison and spectrum summary scripts
├── data/                 # lab LLD scan (CSV) and 50,000-decay Geant4 output files
└── docs/                 # screenshots and figures used in this README
```

(Adjust the file list to match your repository.)

## Build and run

Requires Geant4 11.x built with multithreading (`geant4-config --has-feature multithreading` should print `yes`), CMake and a C++17 compiler.

```bash
mkdir build && cd build
cmake ..
make -j4
./sim               # interactive session with visualisation (runs vis.mac)
./sim run_proton.mac   # Cherenkov detector, batch run
./sim co60.mac         # Co-60 spectrum
./sim cs137.mac        # Cs-137 spectrum
```

Always start `./sim` from the `build/` folder: `eff.dat` and the macros are read from the working directory.
`CMakeLists.txt` uses `CONFIGURE_DEPENDS`, so a plain `make` also picks up new `.cc`/`.hh` files and re-copies changed macros.

UI commands (in a macro or typed in the interactive session):

| Command | Effect |
|---|---|
| `/detector/Cherenkov true` | build the aerogel radiator and pixel plane (default: off) |
| `/detector/Scintillator true` | build the NaI scintillator (default: **on**) |
| `/detector/nCols N`, `/detector/nRows N` | pixel grid of the Cherenkov detector plane |
| `/run/numberOfThreads N` | worker threads (must come **before** `/run/initialize`) |
| `/gun/particle ion` then `/gun/ion Z A 0` | choose the radioactive source without recompiling (Co-60: `27 60`, Cs-137: `55 137`) |

The detector switches (`/detector/...`) can be set **before** `/run/initialize`, so no geometry rebuild is needed. Do not switch both models on at once: the radiator slab geometrically overlaps the NaI annulus (Geant4's overlap check reports `physScintillator` with `physRadiator`).

---

## Model 1: Aerogel Cherenkov detector

### Physics background

A charged particle with velocity β emits Cherenkov light in a medium of refractive index n when β > 1/n. With n = 1.1 the threshold is β = 0.909 (γ = 2.40):

| Particle | Momentum threshold |
|---|---|
| π⁺ | about 0.30 GeV/c |
| proton | about 2.05 GeV/c |

The emission angle is cos θ = 1/(nβ), which is 24.6° for β → 1. The light refracts at the aerogel/air surface (sin θ' = n sin θ, giving 27.3°) and forms a ring on the detector plane.

### Geometry

| Volume | Description |
|---|---|
| World | 1 m × 1 m × 1 m, air (n = 1.0) |
| Radiator | aerogel box, 80 cm × 80 cm × 2 cm at z = 0.25 m (SiO₂ 62.5 %, H₂O 37.4 %, C 0.1 %, density 0.2 g/cm³, n = 1.1) |
| Detector plane | 1 m × 1 m at z = 0.49 m, divided into `nCols × nRows` pixels (default 100 × 100) |

Photon hits are recorded in two ROOT ntuples:

- `Photons`: every photon that reaches the plane (event, x, y, z, wavelength)
- `Hits`: only photons that survive the **wavelength-dependent quantum efficiency** read from `eff.dat` (event, pixel x, y, z)

`eff.dat` holds the photon-detector quantum efficiency from 202 to 850 nm in 2 nm steps (peak 20.4 % at 388 nm, 0.41 % at 850 nm). A photon is kept with probability QE(λ).

![Cherenkov event](docs/images/cherenkov_1_proton.png)
*One primary particle (green track) crossing the aerogel (blue) towards the pixel plane (orange wireframe).*

### Running it

`run_proton.mac` selects the Cherenkov model and shoots 10 GeV protons:

```
/detector/Scintillator false
/detector/Cherenkov true
/run/initialize
/gun/particle proton
/gun/momentumAmp 10 GeV
/run/beamOn 200000
```

1000 events give a ROOT file of about 5 MB, so the full macro writes about 1 GB. Use `/run/beamOn 1000` for a quick look.

### Results (Geant4 11.4.3, before quantum efficiency)

Quantitative checks against optics:

| Quantity | 10 GeV protons (`run_proton.mac`, 1000 events) | 5 GeV π⁺ (100 events) | Expectation |
|---|---|---|---|
| photons per event | 600 | 626 | 593 / 619 (Frank–Tamm: 370 eV⁻¹cm⁻¹ · sin²θ · ΔE · L, ΔE = 4.82 eV, L = 2 cm) |
| mean ring radius on the plane | 11.6 cm | 11.9 cm | 11.5 cm / 11.9 cm (Snell refraction, 0.23 m lever arm) |

Threshold behaviour, with the same detector (100 events per run, using `/gun/particle` and `/gun/momentumAmp`):

| Beam | Hits on plane |
|---|---|
| proton, 0.5 GeV/c | 0 (below threshold) |
| proton, 1 GeV/c | 1 (a single delta electron) |
| proton, 2.5 / 3 / 5 GeV/c | 20,383 / 34,106 / 51,524 |
| π⁺, 0.5 / 1 / 5 GeV/c | 39,222 / 56,230 / 63,153 |

The photon yield rises with momentum because β → 1 increases sin²θ.

### Detector granularity scan

`det.mac` loops the pixel grid from 10 × 10 up to 100 × 100 in steps of 10 and writes one ROOT file per grid size, rebuilding the geometry each time (`scandet.mac`):

```
/detector/nCols {cols}
/detector/nRows {cols}
/run/reinitializeGeometry
/run/beamOn 100
```

When changing the geometry interactively, use `rebuild.mac` (see [Implementation notes](#implementation-notes-and-pitfalls)).

---

## Model 2: NaI scintillation spectrometer

### Sources

**Co-60** decays by β⁻ (E_max ≈ 318 keV) to Ni-60*, followed by **two gamma rays in cascade**:

```
Co-60 --β⁻, ν̄ₑ--> Ni-60* (2505.7 keV) --γ 1173.2 keV--> Ni-60* (1332.5 keV) --γ 1332.5 keV--> Ni-60
```

**Cs-137** decays by β⁻ mostly (94 %) to the metastable Ba-137m, which emits a single **661.7 keV** gamma ray (β⁻ endpoint 514 keV for this branch).

Each source is an ion placed at rest at the origin; Geant4 handles the decays with `G4RadioactiveDecay`. In the viewer, neutral particles (gammas and antineutrinos) are green and electrons are red.

![Co-60 tracks](docs/images/scintillator_1000_events_tracks.png)
*1000 Co-60 decays: neutral tracks (gammas and antineutrinos) leave the source isotropically.*

### Geometry

| Volume | Description |
|---|---|
| Source | radioactive ion at rest at the origin |
| Crystal | NaI (3.67 g/cm³), hollow cylinder (`G4Tubs`): inner radius 10 cm, outer radius 20 cm, half-length 30 cm |

![Scintillator geometry](docs/images/scintillator_geometry_1_event.png)
*The NaI annulus (rings at both ends) inside the world volume.*

The crystal's inner hole subtends about 95 % of 4π as seen from the source. The stepping action adds up the energy deposited **inside the crystal** per event, and the event action writes it to the ntuple `Scoring` (column `fEdep`, in MeV).

### Results: Co-60 (50,000 decays, `co60.mac`)

![Co-60 Edep histogram](docs/images/co60_edep_root_histogram.png)
*Energy deposited per decay (ROOT histogram of `fEdep`, 1000 decays).*

| Feature | Energy | Origin |
|---|---|---|
| photopeak 1 | 1.173 MeV | full absorption of the first gamma: 8.0 % of decays within ±5 keV |
| photopeak 2 | 1.333 MeV | full absorption of the second gamma: 7.6 % of decays within ±5 keV |
| sum peak | 2.506 MeV | both gammas absorbed in the same decay: 28.8 % of decays within ±5 keV |
| Compton continua | up to the Compton edges at 0.963 and 1.118 MeV, plus scattered-and-absorbed events | partial energy loss |
| tail above 2.506 MeV | up to about 2.8 MeV | the β⁻ electron (up to 318 keV) depositing energy together with both gammas |
| no deposit | 0 MeV | 1.96 % of decays; neither gamma interacts in the crystal |

### Results: Cs-137 (50,000 decays, `cs137.mac`)

![Cs-137 Edep histogram](docs/images/cs137_edep_root_histogram.png)
*Energy deposited per Cs-137 decay (ROOT histogram of `fEdep`, 1000 decays).*

| Feature | Energy | Origin |
|---|---|---|
| photopeak | 0.662 MeV | full absorption of the 661.7 keV gamma: 29.7 % of decays within ±5 keV |
| Compton continuum | up to the Compton edge at 0.477 MeV | partial energy loss |
| shoulder above the photopeak | up to about 1.1 MeV | the β⁻ electron (up to 514 keV) depositing energy together with the absorbed gamma |
| no deposit | 0 MeV | 4.6 % of decays; the gamma is not emitted or escapes |

The simulation records the *ideal* energy deposit, so the peaks are narrow lines. Energy resolution is applied afterwards in the analysis script, which reads the ntuple `Scoring` (change the name in `analysis/compare_co60.py` if yours differs).

---

## Comparison with the lab spectrometer

### The lab setup

The lab course used a **Nucleonix GR 611M gamma-ray spectrometer**: a NaI(Tl) scintillation detector with photomultiplier, a linear amplifier (output 0–8 V), and a **single-channel analyser** whose baseline (**lower-level discriminator, LLD**) runs from 0 to 10 V, with a window of 0 to 1 V in window mode. Counting with a narrow window while stepping the LLD (differential mode) gives a pulse-height spectrum. The manufacturer offers 1″×1″ to 3″×3″ NaI crystals with a Cs-137 resolution better than 8.5 % (flat) or 9 % (well type), and a reference source set (GS 290) of 25 mm disc sources of 2–5 µCi, including Co-60 and Cs-137.

Before the scan, the amplifier gain was set with the Cs-137 662 keV line on an oscilloscope (Cs-137 line set to: _fill in value_), which fixes the volts-per-MeV scale. The Co-60 scan then shows two peaks at about 7 V and 8 V, matching the two Co-60 gamma energies. Detector size used: _fill in_. Window width: _fill in_.

![Lab scan](docs/images/lab_co60_uld_scan.png)
*Original lab plot (its axis is labelled "ULD voltage"; in window mode the upper level is the LLD plus the window width). Counts are normalised to 60 s per step.*

`data/Co60_LLD_scan.csv` holds three datasets. Dataset 1 is the measurement (measured counts multiplied by 6, as in the lab sheet); Datasets 2 and 3 are labelled *simulated* in the lab sheet.

### Peak fits (Gaussian + linear background, `analysis/compare_co60.py`)

| Feature | Dataset 1 | Dataset 2 | Dataset 3 |
|---|---|---|---|
| backscatter bump (V) | 1.472 ± 0.017 | 1.450 ± 0.027 | 1.482 ± 0.034 |
| photopeak 1 (V) | 7.423 ± 0.008 | 7.426 ± 0.008 | 7.424 ± 0.008 |
| photopeak 2 (V) | 8.410 ± 0.006 | 8.412 ± 0.007 | 8.410 ± 0.011 |
| FWHM photopeak 1 / 2 (V) | 0.387 / 0.439 | 0.376 / 0.442 | 0.374 / 0.434 |

The three datasets agree within statistical scatter.

### Energy calibration and cross-checks

Using only the two Co-60 photopeaks (1.1732 and 1.3325 MeV) gives

> **V = 6.191 · E[MeV] + 0.160**

| Check | Lab | Physics |
|---|---|---|
| peak-voltage ratio V₂/V₁ | 1.1329 | E₂/E₁ = 1.1358 (zero offset; difference 0.25 %) |
| backscatter bump (not used in the calibration) | 0.212 MeV | 0.210 MeV (from the 1.173 MeV gamma) and 0.214 MeV (from the 1.333 MeV gamma) via E/(1 + 2E/mₑc²) |
| energy resolution FWHM/E | 5.3 % at 1.173 MeV and at 1.333 MeV | scaled by 1/√E this is 7.1–7.5 % at 662 keV, consistent with the manufacturer's 8.5–9 % limit for Cs-137 |
| prediction for Cs-137 on this scale | 4.26 V expected for 0.662 MeV | a Cs-137 scan with the same settings would test it |

### Geant4 vs lab

The Geant4 Co-60 spectrum is smeared with a Gaussian resolution FWHM = 0.0596·√E[MeV] (the single constant is fixed by the lab FWHM of the two photopeaks), converted to volts with the calibration above, and scaled with **one** normalisation factor (set on photopeak 1).

| Quantity | Geant4 | Lab (Dataset 1) |
|---|---|---|
| photopeak 1 centre (V) | 7.435 | 7.423 |
| photopeak 2 centre (V) | 8.426 | 8.410 |
| area ratio photopeak 2 / photopeak 1 | **0.984** | **0.970** |

The peak positions agree to about 0.015 V, and the **relative intensity of the two lines** (not an input of the calibration or the smearing) agrees within 1.4 %. The peak widths agree because the resolution constant was fitted to them.

### Why the peaks are not at exactly the gamma energies

- **The lab axis is a voltage, not an energy.** The peak sits at the voltage that the gain calibration assigns to the gamma energy, here 7.42 V for 1.173 MeV and 8.41 V for 1.333 MeV. The small offset (0.16 V) can come from the electronics baseline and the discriminator window.
- **Finite energy resolution.** The statistics of scintillation photons, light collection, photoelectrons in the photomultiplier and electronic noise turn each gamma line into a Gaussian of 5–9 % FWHM. The simulation, which stops at the energy deposited, gives sharp lines until the smearing is applied.
- **The peak centre is the *full-energy* peak only.** The Compton continuum, the backscatter bump and the sum peak sit at other energies.
- **NaI(Tl) light output is not exactly proportional to energy**, so a straight-line calibration is only accurate to a few percent over a wide range.
- **Histogram bins.** A ROOT histogram bin of about 12–15 keV (as in the Cs-137 plot above) is shown as a bar around 0.662 MeV, not at a single point.

### What does not agree, and why

- **Compton continuum.** Normalised to photopeak 1, the lab continuum plateau is about 6× higher than in the simulation. The simulated crystal surrounds the source (about 95 % of 4π) and is thick, so most scattered gammas are eventually absorbed and end up in the peaks. A real crystal is a few inches across.
- **Backscatter peak.** It appears in the lab data but is absent from the simulation. It comes from gammas scattering in material around the source and crystal (source disc, lead castle, housing), none of which is modelled.
- **Sum peak.** At 2.506 MeV the simulation has a strong sum peak (28.8 % of decays). In the lab this would appear at about 15.7 V, outside the scanned range, and is negligible for a small solid angle.
- **Resolution and light collection** are applied in post-processing; scintillation light, photomultiplier response and electronics are not simulated.

---

## Implementation notes and pitfalls

Things that cost time and are now handled in the code:

1. **Material and geometry initialisation.** `DefineMaterials()` must be called in the detector constructor. A skipped call leaves null material pointers, and Geant4 crashes with a segmentation fault in `G4Region::ScanVolumeTree` during `Initialize()`.
2. **Changing the pixel grid at run time.** `Construct()` first cleans the physical, logical and solid stores, resets its pointers to `nullptr`, then rebuilds. The grid sizes are exposed as `/detector/nCols` and `/detector/nRows` through a `G4GenericMessenger`. Command names are case-sensitive (`/detector/Cherenkov`, not `/detector/cherenkov`; `/run/reinitializeGeometry`).
3. **Viewer after reinitialization.** After `/run/reinitializeGeometry`, the geometry is only rebuilt at the next `beamOn`. If the rebuilt world lands at the same memory address as the deleted one, the vis manager may keep drawing a stale scene (physics and output stay correct). `rebuild.mac` forces `/run/initialize` first and then re-creates the scene:
   ```
   /run/reinitializeGeometry
   /run/initialize
   /vis/drawVolume
   /vis/scene/add/trajectories smooth
   /vis/scene/endOfEventAction accumulate
   ```
4. **Radioactive sources never decay by default in Geant4 ≥ 11.2.** Radioactive decay at rest is ignored for nuclides with a lifetime longer than 1 year, and Co-60 (about 7.6 years) and Cs-137 (about 43 years) are both affected. `sim.cc` therefore sets
   ```cpp
   G4HadronicParameters::Instance()->SetTimeThresholdForRadioactiveDecay(1.0e+60*year);
   ```
   and the physics list registers both `G4DecayPhysics` and `G4RadioactiveDecayPhysics`. Check the start-up log for `Threshold for very long decay time at rest`.
5. **Multithreading.** `sim.cc` uses `G4RunManagerFactory`, so `/run/numberOfThreads` and `/run/initialize` come from the macro. `action.cc` implements both `BuildForMaster()` and `Build()`, and `run.cc` enables ntuple merging so that all threads write **one** `output<run>.root`.
6. **Quantum-efficiency file.** `eff.dat` is read from the working directory. The loop reads with `while (datafile >> wlen >> queff)` and aborts with a clear error if the file is missing or empty. (Looping on `eof()` alone never terminates when the file cannot be opened.)
7. **Scoring volume.** The stepping action must add up the energy deposited **only inside the crystal**, and the scintillator must set `fScoringVolume = logicScintillator`. If the stepping action adds energy from every volume, the β⁻ electrons' energy loss in the surrounding air is added to each event and smears the spectrum: in a 1000-decay Co-60 test the 1.173 MeV peak dropped from 76 to 3 events and the sum peak from 302 to 11. Pointing `fScoringVolume` at the (non-existent) radiator gives zero energy deposit for every event.
8. **Selecting the model.** The default build has the scintillator on and the Cherenkov detector off. A macro that shoots protons without `/detector/Cherenkov true` simulates the NaI crystal and writes no photon hits.

---

## Limitations and future work

- Model the real setup: the source disc (25 mm × 5 mm), the lead castle (40 mm thick) and the housing, to reproduce the backscatter peak and the lab's continuum level.
- Use the actual crystal dimensions and source-to-crystal distance of the lab detector, instead of the idealised annulus.
- Simulate NaI(Tl) scintillation light (about 38 photons/keV) and the photomultiplier response with the existing quantum-efficiency machinery, so that the energy resolution emerges from the simulation instead of being applied afterwards.
- Add the other sources of the reference set (Co-57, Ba-133, Na-22) for a multi-point energy calibration and a check of the NaI non-proportionality.
- Study Cherenkov ring reconstruction versus pixel granularity from the `det.mac` scan.

## Reproducing the figures and numbers

```bash
cd build && ./sim co60.mac  && cp output0.root ../data/co60_geant4_50k_events.root
            ./sim cs137.mac && cp output0.root ../data/cs137_geant4_50k_events.root && cd ..
pip install numpy scipy matplotlib uproot
python analysis/compare_co60.py                    # lab fits, calibration, figure (docs/figures/co60_geant4_vs_lab.png)
python analysis/summarise_spectrum.py data/cs137_geant4_50k_events.root 0.6617
python analysis/summarise_spectrum.py data/co60_geant4_50k_events.root 1.1732 1.3325 2.5057
```

## Author

_Your name_ · _course / institution_ · _supervisor_

## References

- G. F. Knoll, *Radiation Detection and Measurement* (scintillation spectrometry, Compton scattering, NaI(Tl)).
- Nucleonix Systems, *Gamma Ray Spectrometer GR 611M, technical data* (document NSPL/DOC/DS/GR611M/01): instrument and detector specifications.
- Geant4 Collaboration, *Book for Application Developers* and release notes (radioactive decay, G4AnalysisManager, multithreading).
- Frank–Tamm formula for Cherenkov photon yield (standard textbook result).
