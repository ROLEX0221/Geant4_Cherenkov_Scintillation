# Geant4 Simulation of a Cherenkov Detector and a NaI Scintillation Spectrometer (Co-60)

![Geant4](https://img.shields.io/badge/Geant4-11.x-blue)
![C++](https://img.shields.io/badge/C%2B%2B-17-orange)
![Multithreaded](https://img.shields.io/badge/run%20manager-multithreaded-green)
 
A Geant4 application containing **two detector models** that can be switched at run time:

| | Model 1: **Aerogel Cherenkov detector** | Model 2: **NaI scintillation spectrometer** |
|---|---|---|
| Source | 5 GeV pions / protons (particle gun) | Co-60 radioactive source at rest |
| Detector | aerogel radiator (n = 1.1) + pixelated photon-detector plane (configurable grid, wavelength-dependent quantum efficiency) | hollow NaI cylinder surrounding the source |
| Observable | ring of Cherenkov photons on the pixel plane | energy deposited per decay, i.e. a gamma-ray spectrum |
| Validation | photon yield and ring radius checked against optics | two photopeaks and Compton backscatter checked against a **lab gamma-ray spectrometer** |

---

## Results at a glance

- **Cherenkov model.** A 5 GeV pion produces **626 photons per event**; the Frank–Tamm formula predicts 619 (1 % difference). The photons form a ring of radius **11.9 cm** on the detector plane; Cherenkov angle plus refraction at the aerogel/air surface predicts 11.9 cm. Particles below the Cherenkov threshold (protons below about 2 GeV/c) produce no light, as expected.
- **Scintillator model.** The simulated Co-60 spectrum shows the two photopeaks at **1.173 MeV and 1.333 MeV**, their Compton continua, and a **2.506 MeV sum peak**.
- **Comparison with the lab.** The two photopeaks in the lab's discriminator-voltage scan (7.42 V and 8.41 V) give a linear energy calibration of **6.19 V/MeV**. Using only that calibration, the third lab feature (the low-energy bump at 1.47 V) falls at **0.212 MeV**, matching the **0.210–0.214 MeV** Compton-backscatter energy from kinematics. Details and honest limitations are in [Comparison with the lab spectrometer](#comparison-with-the-lab-spectrometer).

![Geant4 vs lab](docs/figures/co60_geant4_vs_lab.png)

---

## Repository layout

```
.
├── CMakeLists.txt        # builds `sim`; copies *.mac and *.dat into build/ and re-copies on change
├── sim.cc                # main(): multithreaded run manager, UI / macro handling
├── construction.cc/.hh   # geometry: world, Cherenkov setup, NaI scintillator; UI commands /detector/...
├── physics.cc/.hh        # EM + optical + decay + radioactive-decay physics
├── generator.cc/.hh      # primary generator (particle gun; Co-60 ion at rest)
├── detector.cc/.hh       # sensitive detector: photon hits, quantum efficiency (eff.dat)
├── action.cc/.hh         # user-action initialisation (master and worker threads)
├── run.cc/.hh            # run action, ROOT output
├── eff.dat               # quantum efficiency table: wavelength [nm]  QE [%]
├── *.mac                 # run.mac, run_proton.mac, det.mac, scandet.mac, vis.mac, rebuild.mac, co60.mac ...
├── analysis/compare_co60.py   # Geant4-vs-lab comparison and figure
├── data/                 # lab discriminator scan (CSV) and a 50,000-decay Geant4 output file
└── docs/                 # screenshots and figures used in this README
```

(Adjust the file list to match your repository.)

## Build and run

Requires Geant4 11.x built with multithreading (`geant4-config --has-feature multithreading` should print `yes`), CMake and a C++17 compiler.

```bash
mkdir build && cd build
cmake ..
make -j4
./sim              # interactive session with visualisation (runs vis.mac)
./sim co60.mac     # batch run, no window
```

Always start `./sim` from the `build/` folder: `eff.dat` and the macros are read from the working directory.
`CMakeLists.txt` uses `CONFIGURE_DEPENDS`, so a plain `make` also picks up new `.cc`/`.hh` files and re-copies changed macros.

UI commands (in a macro or typed in the interactive session):

| Command | Effect |
|---|---|
| `/detector/Cherenkov true` | build the aerogel radiator and pixel plane (default: off) |
| `/detector/Scintillator true` | build the NaI scintillator (default: on) |
| `/detector/nCols N`, `/detector/nRows N` | pixel grid of the Cherenkov detector plane |
| `/run/numberOfThreads N` | worker threads (must come **before** `/run/initialize`) |

Do not switch both models on at once: the radiator slab geometrically overlaps the NaI annulus (Geant4's overlap check reports `physScintillator` with `physRadiator`).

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

![Cherenkov event](docs/images/cherenkov_1_proton.png)
*One primary particle (green track) crossing the aerogel (blue) towards the pixel plane (orange wireframe).*

### Results (Geant4 11.4.3, 100 events per run, before quantum efficiency)

Threshold behaviour, with the same detector and energies:

| Beam | Hits on plane (100 events) |
|---|---|
| proton, 0.5 GeV/c | 0 (below threshold) |
| proton, 1 GeV/c | 1 (a single delta electron) |
| proton, 5 GeV/c | 51,801 |
| π⁺, 0.5 / 1 / 5 GeV/c | 39,222 / 56,230 / 63,153 |
| proton, 2.5 / 3 / 5 GeV/c | 20,383 / 34,106 / 51,524 |

Quantitative checks for a 5 GeV π⁺ (β ≈ 1):

| Quantity | Simulation | Expectation |
|---|---|---|
| photons per event | 626 | 619 (Frank–Tamm: 370 eV⁻¹cm⁻¹ · sin²θ · ΔE · L, with ΔE = 4.82 eV and L = 2 cm) |
| ring radius on the plane | 11.9 cm (mean of all hits) | 11.9 cm (Snell refraction, 0.23 m lever arm) |

The photon yield rises with momentum because β → 1 increases sin²θ.

### Detector granularity scan

`det.mac` loops the pixel grid from 10 × 10 up to 100 × 100 in steps of 10 and writes one ROOT file per grid size, rebuilding the geometry each time:

```
/detector/nCols {cols}
/detector/nRows {cols}
/run/reinitializeGeometry
/run/beamOn 100
```

When changing the geometry interactively, use `rebuild.mac` (see [Implementation notes](#implementation-notes-and-pitfalls)).

---

## Model 2: NaI scintillation spectrometer (Co-60)

### Source: Co-60 decay

```
Co-60  --β⁻ (Emax ≈ 318 keV), ν̄ₑ-->  Ni-60* (2505.7 keV)
Ni-60* (2505.7 keV) --γ 1173.2 keV--> Ni-60* (1332.5 keV)
Ni-60* (1332.5 keV) --γ 1332.5 keV--> Ni-60 (ground state)
```

Every decay therefore emits one electron, one antineutrino and **two gamma rays in cascade**. The source is a Co-60 ion placed at rest at the origin; Geant4 handles the decay with `G4RadioactiveDecay`. The viewer shows the neutral particles (gammas and the antineutrino) in green and electrons in red.

![Co-60 tracks](docs/images/scintillator_1000_events_tracks.png)
*1000 decays: neutral tracks (gammas and antineutrinos) leave the source isotropically.*

### Geometry

| Volume | Description |
|---|---|
| Source | Co-60 ion at rest at the origin |
| Crystal | NaI (3.67 g/cm³), hollow cylinder (`G4Tubs`): inner radius 10 cm, outer radius 20 cm, half-length 30 cm |

![Scintillator geometry](docs/images/scintillator_geometry_1_event.png)
*The NaI annulus (rings at both ends) inside the world volume.*

The crystal's inner hole subtends about 95 % of 4π as seen from the source. The energy deposited inside the crystal is summed per event in a stepping action and written to the ntuple `Scoring` (column `fEdep`, in MeV).

### Results (50,000 decays, `co60.mac`)

![Edep histogram](docs/images/co60_edep_root_histogram.png)
*Energy deposited per decay (ROOT histogram of `fEdep`, 1000 decays).*

| Feature | Energy | Origin |
|---|---|---|
| photopeak 1 | 1.173 MeV | full absorption of the first gamma: 8.0 % of decays within ±5 keV |
| photopeak 2 | 1.333 MeV | full absorption of the second gamma: 7.6 % of decays within ±5 keV |
| sum peak | 2.506 MeV | both gammas absorbed in the same decay: 28.8 % of decays within ±5 keV |
| Compton continua | up to the Compton edges at 0.963 and 1.118 MeV, plus scattered-and-absorbed events | partial energy loss |
| tail above 2.506 MeV | up to about 2.8 MeV | the β⁻ electron (up to 318 keV) depositing energy together with both gammas |
| no deposit | 0 MeV | 1.96 % of decays; neither gamma interacts in the crystal |

The simulation records the *ideal* energy deposit, so the peaks are narrow lines. Energy resolution is applied afterwards in the analysis script, which reads the ntuple `Scoring` (change the name in `analysis/compare_co60.py` if yours differs).

---

## Comparison with the lab spectrometer

### Lab data

The physics lab course measured a Co-60 spectrum with a gamma-ray spectrometer by scanning the **upper-level discriminator (ULD) voltage** (`data/Co60_ULD_scan.csv`, counts normalised to 60 s per step). Dataset 1 is the measurement (the measured counts multiplied by 6, as in the lab sheet); Datasets 2 and 3 (labelled *simulated* in the lab sheet) are two further datasets. Because the data show peaks rather than a step function, the scan is a differential spectrum of the detector's pulse heights.

![Lab scan](docs/images/lab_co60_uld_scan.png)

### Peak fits (Gaussian + linear background, `analysis/compare_co60.py`)

| Feature | Dataset 1 | Dataset 2 | Dataset 3 |
|---|---|---|---|
| backscatter bump (V) | 1.472 ± 0.017 | 1.450 ± 0.027 | 1.482 ± 0.034 |
| photopeak 1 (V) | 7.423 ± 0.008 | 7.426 ± 0.008 | 7.424 ± 0.008 |
| photopeak 2 (V) | 8.410 ± 0.006 | 8.412 ± 0.007 | 8.410 ± 0.011 |
| FWHM photopeak 1 / 2 (V) | 0.387 / 0.439 | 0.376 / 0.442 | 0.374 / 0.434 |

The three datasets agree within statistical scatter.

### Energy calibration and cross-checks

Calibrating with **only the two photopeaks** (1.1732 and 1.3325 MeV) gives

> **V = 6.191 · E[MeV] + 0.160**

| Check | Lab | Physics |
|---|---|---|
| peak-voltage ratio V₂/V₁ | 1.1329 | E₂/E₁ = 1.1358 (zero offset; difference 0.25 %) |
| backscatter bump (not used in the calibration) | 0.212 MeV | 0.210 MeV (from the 1.173 MeV gamma) and 0.214 MeV (from the 1.333 MeV gamma) via E/(1 + 2E/mₑc²) |
| energy resolution FWHM/E | 5.3 % at 1.173 MeV and 5.3 % at 1.333 MeV | NaI(Tl) detectors typically 6–8 % at 662 keV; ΔE/E ∝ 1/√E |

### Geant4 vs lab

To compare, the Geant4 spectrum is smeared with a Gaussian resolution FWHM = 0.0596·√E[MeV] (the single constant is fixed by the lab FWHM of the two photopeaks), converted to volts with the calibration above, and scaled with **one** normalisation factor (set on photopeak 1).

| Quantity | Geant4 | Lab (Dataset 1) |
|---|---|---|
| photopeak 1 centre (V) | 7.435 | 7.423 |
| photopeak 2 centre (V) | 8.426 | 8.410 |
| area ratio photopeak 2 / photopeak 1 | **0.984** | **0.970** |

The peak positions agree to about 0.015 V, and the **relative intensity of the two lines** (not an input of the calibration or the smearing) agrees within 1.4 %. The peak widths agree because the resolution constant was fitted to them.

### What does not agree, and why

- **Compton continuum.** Normalised to photopeak 1, the lab continuum plateau is about 6× higher than in the simulation. The simulated crystal surrounds the source (about 95 % of 4π) and is thick, so most scattered gammas are eventually absorbed and end up in the peaks.
- **Backscatter peak.** It appears in the lab data but is absent from the simulation. It comes from gammas scattering in material around the source and crystal (holder, shielding, PMT, walls), none of which is modelled.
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
4. **Co-60 never decays by default in Geant4 ≥ 11.2.** Radioactive decay at rest is ignored for nuclides with a lifetime longer than 1 year, and Co-60 lives about 7.6 years. `sim.cc` therefore sets
   ```cpp
   G4HadronicParameters::Instance()->SetTimeThresholdForRadioactiveDecay(1.0e+60*year);
   ```
   and the physics list registers both `G4DecayPhysics` and `G4RadioactiveDecayPhysics`. Check the start-up log for `Threshold for very long decay time at rest`.
5. **Multithreading.** `sim.cc` uses `G4RunManagerFactory`, so `/run/numberOfThreads` and `/run/initialize` come from the macro. `action.cc` implements both `BuildForMaster()` and `Build()`, and `run.cc` enables ntuple merging so that all threads write **one** `output<run>.root`.
6. **Quantum-efficiency file.** `eff.dat` is read from the working directory. The loop reads with `while (datafile >> wlen >> queff)` and aborts with a clear error if the file is missing or empty. (Looping on `eof()` alone never terminates when the file cannot be opened.)
7. **Scoring volume.** The scintillator must set `fScoringVolume = logicScintillator`. Pointing it at the (non-existent) radiator gives zero energy deposit for every event.

---

## Limitations and future work

- Add the material around the real setup (source holder, lead shielding, PMT housing, walls) to reproduce the backscatter peak and the lab's continuum level.
- Use the actual crystal dimensions and source-to-crystal distance of the lab spectrometer, instead of the idealised annulus.
- Simulate NaI(Tl) scintillation light (about 38 photons/keV) and the photomultiplier response with the existing quantum-efficiency machinery, so that the energy resolution emerges from the simulation instead of being applied afterwards.
- Add further calibration sources (Cs-137, Na-22) for an independent energy-calibration check.
- Study Cherenkov ring reconstruction versus pixel granularity from the `det.mac` scan.

## Reproducing the figures

```bash
cd build && ./sim co60.mac && cp output0.root ../data/co60_geant4_50k_events.root && cd ..
pip install numpy scipy matplotlib uproot
python analysis/compare_co60.py          # prints all numbers quoted above, writes docs/figures/co60_geant4_vs_lab.png
```

## Author

_Your name_ · _course / institution_ · _supervisor_

## References

- G. F. Knoll, *Radiation Detection and Measurement* (scintillation spectrometry, Compton scattering, NaI(Tl)).
- Geant4 Collaboration, *Book for Application Developers* and release notes (radioactive decay, G4AnalysisManager, multithreading).
- Frank–Tamm formula for Cherenkov photon yield (standard textbook result).
