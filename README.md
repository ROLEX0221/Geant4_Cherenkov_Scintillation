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
- **Comparison with the lab.** The spectrometer's gain was set with the Cs-137 662 keV line on an oscilloscope. In the lab's lower-level-discriminator (LLD) scan, the two Co-60 photopeaks appear at **7.42 V and 8.41 V**. These two peaks alone give a linear calibration of **6.19 V/MeV**. With only that calibration, the third lab feature (the bump at 1.47 V) falls at **0.212 MeV**, matching the **0.210–0.214 MeV** Compton-backscatter energy from kinematics. This is a check on the *lab* data: the Geant4 model has no lead shield or other surrounding material, so it does not produce a backscatter peak. See [Comparison with the lab spectrometer](#comparison-with-the-lab-spectrometer), which also lists what does *not* agree.
<img width="1650" height="1425" alt="co60_geant4_vs_lab" src="https://github.com/user-attachments/assets/3862fc1b-d9a5-4843-ad46-996f24e35a25" />



---

## Repository layout

```
.
├── CMakeLists.txt        # builds `sim`; copies *.mac and *.dat into build/ and re-copies on change
├── sim.cc                # main(): multithreaded run manager, UI / macro handling, radioactive-decay time threshold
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

- `Photons`: every particle that reaches the plane (event, x, y, z, wavelength). With the optical-photon filter in `detector.cc` switched off, this also contains the primary charged particle, which shows up at a wavelength of about 0
- `Hits`: only photons that survive the **wavelength-dependent quantum efficiency** read from `eff.dat` (event, pixel x, y, z)

`eff.dat` holds the photon-detector quantum efficiency from 202 to 850 nm in 2 nm steps (peak 20.4 % at 388 nm, 0.41 % at 850 nm). A photon is kept with probability QE(λ).

<img width="1004" height="497" alt="cherenkov_1proton" src="https://github.com/user-attachments/assets/1aa0bfc4-707d-44c2-9639-a51be2264aca" />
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

Threshold behaviour, with the same detector (100 events per run, optical-photon filter on, using `/gun/particle` and `/gun/momentumAmp`):

| Beam | Hits on plane |
|---|---|
| proton, 0.5 GeV/c | 0 (below threshold) |
| proton, 1 GeV/c | 1 (a single delta electron) |
| proton, 2.5 / 3 / 5 GeV/c | 20,383 / 34,106 / 51,524 |
| π⁺, 0.5 / 1 / 5 GeV/c | 39,222 / 56,230 / 63,153 |

The photon yield rises with momentum because β → 1 increases sin²θ.

### Photon wavelength spectrum: the 1/λ² law

The Frank–Tamm formula gives the number of Cherenkov photons per unit path length and per unit wavelength:

```
d²N / (dx dλ)  =  (2π α z² / λ²) · (1 − 1/(β² n²))
```

so the spectrum falls as **1/λ²**: short wavelengths dominate, which is why Cherenkov light is blue/UV. The simulated photon wavelengths (ntuple `Photons`, before quantum efficiency) follow this law:

<img width="1029" height="505" alt="wavelengthinverse" src="https://github.com/user-attachments/assets/6e0d8215-197c-4eba-8887-7d71f31f1ed1" />

*Wavelength of every entry reaching the pixel plane (625,110 entries).*

| 200–900 nm | histogram above (all entries) | independent run, photons only (602,267) | 1/λ² prediction |
|---|---|---|---|
| mean wavelength | 385.9 nm | 386.77 nm | 386.76 nm |
| standard deviation | 175 nm | 174.30 nm | 174.40 nm |
| log-log slope of dN/dλ | — | −2.003 ± 0.004 | −2 |

(The histogram's mean is 0.9 nm lower because its entries include the non-photon bar at 0 nm, described below.)

Notes on the plot:

- The sharp edges at 200 nm and 900 nm are the limits of the refractive-index table in the code (photon energies 1.38–6.2 eV); no Cherenkov photons are produced outside it.
- The `Hits` ntuple is this spectrum multiplied by the quantum efficiency in `eff.dat` (peak at 388 nm), so it looks different.
- The small bar at 0 nm is not photons: it is the primary charged particle and its delta electrons reaching the plane (about 1.2 entries per event). Enable the optical-photon filter in `detector.cc` to remove it.
- Not modelled: absorption and Rayleigh scattering inside the aerogel (real aerogel absorbs in the UV and scatters as λ⁻⁴), which would reduce the short-wavelength end.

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

<img width="1108" height="501" alt="Scintillation_100beam" src="https://github.com/user-attachments/assets/c0df3a1b-cbb1-4432-ba7f-960cc29796e7" />
*1000 Co-60 decays: neutral tracks (gammas and antineutrinos) leave the source isotropically.*

### Geometry

| Volume | Description |
|---|---|
| Source | radioactive ion at rest at the origin |
| Crystal | NaI (3.67 g/cm³), hollow cylinder (`G4Tubs`): inner radius 10 cm, outer radius 20 cm, half-length 30 cm |

<img width="999" height="501" alt="Scintillation_1beam" src="https://github.com/user-attachments/assets/1ece903b-06e4-4f40-91de-5c4894b8f1fe" />
*The NaI annulus (rings at both ends) inside the world volume.*

The crystal's inner hole subtends about 95 % of 4π as seen from the source. The stepping action adds up the energy deposited **inside the crystal** per event, and the event action writes it to the ntuple `Scoring` (column `fEdep`, in MeV).

### Results: Co-60 (`co60.mac`)

<img width="999" height="506" alt="Co60spectroscopy" src="https://github.com/user-attachments/assets/0132596c-1307-4f5b-9ef2-29b30d9af03c" />
*Energy deposited per decay (ROOT histogram of `fEdep`, 1000 decays).*

The plot shows 1000 decays; the percentages in the table come from a 50,000-decay run (Geant4 11.4.3).

| Feature | Energy | Origin |
|---|---|---|
| photopeak 1 | 1.173 MeV | full absorption of the first gamma: 8.0 % of decays within ±5 keV |
| photopeak 2 | 1.333 MeV | full absorption of the second gamma: 7.6 % of decays within ±5 keV |
| sum peak | 2.506 MeV | both gammas absorbed in the same decay: 28.8 % of decays within ±5 keV |
| Compton continua | up to the Compton edges at 0.963 and 1.118 MeV, plus scattered-and-absorbed events | partial energy loss |
| tail above 2.506 MeV | up to about 2.8 MeV | the β⁻ electron (up to 318 keV) depositing energy together with both gammas |
| no deposit | 0 MeV | 1.96 % of decays; neither gamma interacts in the crystal |

### Results: Cs-137 (`cs137.mac`)

<img width="1014" height="493" alt="Cs137" src="https://github.com/user-attachments/assets/cb08edf4-bb0d-45f4-baa8-738366af1480" />
*Energy deposited per Cs-137 decay (ROOT histogram of `fEdep`, 1000 decays).*

The plot shows 1000 decays; the percentages in the table come from a 50,000-decay run (Geant4 11.4.3).

| Feature | Energy | Origin |
|---|---|---|
| photopeak | 0.662 MeV | full absorption of the 661.7 keV gamma: 29.7 % of decays within ±5 keV |
| Compton continuum | up to the Compton edge at 0.477 MeV | partial energy loss |
| shoulder above the photopeak | up to about 1.1 MeV | the β⁻ electron (up to 514 keV) depositing energy together with the absorbed gamma |
| no deposit | 0 MeV | 4.6 % of decays; the gamma is not emitted or escapes |

**Peak versus mean.** ROOT's statistics box prints the *mean* of all entries, including the continuum and the zero-deposit events: 0.627 MeV in the plot above and 0.625 MeV for the 50,000-decay run. The photopeak is the tallest bar, in the 0.660–0.672 MeV bin, which contains the 0.6617 MeV gamma line. To read the peak, fit it (or use the position of the maximum bin) instead of the mean.

The simulation records the *ideal* energy deposit, so the peaks are narrow lines. Energy resolution is applied afterwards in the analysis script, which reads the ntuple `Scoring` (change the name in `analysis/compare_co60.py` if yours differs).

---

## Comparison with the lab spectrometer

### The lab setup

The lab course used a **Nucleonix GR 611M gamma-ray spectrometer**: a NaI(Tl) scintillation detector with photomultiplier, a linear amplifier (output 0–8 V), and a **single-channel analyser** whose baseline (**lower-level discriminator, LLD**) runs from 0 to 10 V, with a window of 0 to 1 V in window mode. Counting with a narrow window while stepping the LLD (differential mode) gives a pulse-height spectrum. The manufacturer offers 1″×1″ to 3″×3″ NaI crystals with a Cs-137 resolution better than 8.5 % (flat) or 9 % (well type), and a reference source set (GS 290) of 25 mm disc sources of 2–5 µCi, including Co-60 and Cs-137.

<p align="center"><img src="docs/images/gr611m_spectrometer.png" alt="Nucleonix GR 611M gamma-ray spectrometer with scintillation detector" width="440"></p>

*The Nucleonix GR 611M spectrometer: counting-unit modules (left) and the NaI(Tl) scintillation detector (right). Image: manufacturer's datasheet.*

Before the scan, the amplifier gain was set with the Cs-137 662 keV line on an oscilloscope, which fixes the volts-per-MeV scale. The Co-60 scan then shows two peaks at about 7 V and 8 V, matching the two Co-60 gamma energies.

<img width="1408" height="735" alt="CO60spectrocpyogLLD" src="https://github.com/user-attachments/assets/4d075d70-1067-4caf-a5b4-a7c6cad3a75c" />
*Lab scan: photocount per 60 s versus discriminator voltage. In window mode the upper level equals the LLD plus the window width.*

`data/Co60_LLD_scan.csv` holds three datasets. Dataset 1 is the measurement (measured counts multiplied by 6, as in the lab sheet); Datasets 2 and 3 are labelled *simulated* in the lab plot.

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

Prediction (not a measurement): on this scale the Cs-137 line at 0.662 MeV should appear near 6.191 × 0.662 + 0.160 = 4.26 V, so a Cs-137 scan with the same settings would test the calibration.

### Geant4 vs lab

The model is deliberately simple (a bare source in air and an idealised NaI annulus), while a real scintillation spectrometer has more components (sealed source, crystal housing, photomultiplier, lead castle, electronics). So the two spectra are not compared on raw numbers: the lab voltages are first converted to energy with the calibration above, and then only the features set by the physics are compared (peak positions and the relative intensity of the lines).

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
- **Histogram bins and the statistics box.** A ROOT bin of about 12–15 keV (as in the Cs-137 plot above) is a bar around 0.662 MeV, not a single point, and the box's *Mean* (0.627 MeV) is the average over all events, not the peak position.
- **The source is sealed in plastic in the lab.** The gamma energy is unchanged by the casing, so the full-energy peak stays at 0.662 MeV; the casing mainly absorbs the β⁻ electrons and adds some scattering (see below).

### What does not agree, and why

- **Compton continuum.** Normalised to photopeak 1, the lab continuum plateau is about 6× higher than in the simulation. The simulated crystal surrounds the source (about 95 % of 4π) and is thick, so most scattered gammas are eventually absorbed and end up in the peaks. A real crystal is a few inches across.
- **Backscatter peak.** It appears in the lab data but not in the simulation: the model has **no lead shield** (and no other material around the source and crystal), so there is nothing for the gammas to scatter back from. In the lab it comes from scattering in the lead castle, the source disc and the housing.
- **Sealed source versus bare source.** The lab source is sealed in a plastic disc (25 mm × 5 mm), which largely absorbs the β⁻ electrons. The simulated source is a bare ion in air, so its β⁻ electrons reach the crystal and create the shoulder above the Cs-137 photopeak (up to about 1.1 MeV) and the tail above the Co-60 sum peak. These features would be strongly reduced in the lab.
- **Sum peak.** At 2.506 MeV the simulation has a strong sum peak (28.8 % of decays). In the lab this would appear at about 15.7 V, outside the scanned range, and is negligible for a small solid angle.
- **Resolution and light collection** are applied in post-processing; scintillation light, photomultiplier response and electronics are not simulated.

---

## Implementation notes and pitfalls

Things that cost time and are now handled in the code:

1. **Material and geometry initialisation.** `DefineMaterials()` must be called in the detector constructor. A skipped call leaves null material pointers, and Geant4 crashes with a segmentation fault in `G4Region::ScanVolumeTree` during `Initialize()`.
2. **Changing the pixel grid at run time.** `Construct()` first cleans the physical, logical and solid stores, resets its pointers to `nullptr`, then rebuilds. The grid sizes are exposed as `/detector/nCols` and `/detector/nRows` through a `G4GenericMessenger`. Command names are case-sensitive (`/detector/Cherenkov`, not `/detector/cherenkov`; `/run/reinitializeGeometry`).
3. **Viewer after reinitialization.** After `/run/reinitializeGeometry`, the geometry is only rebuilt at the next `beamOn`. In some reinitialisations (seen when the same settings are rebuilt a second time) the vis manager does not notice that the world was replaced and keeps drawing a stale scene; physics and output stay correct. `rebuild.mac` forces `/run/initialize` first and then re-creates the scene:
   ```
   /run/reinitializeGeometry
   /run/initialize
   /vis/drawVolume
   /vis/scene/add/trajectories smooth
   /vis/scene/endOfEventAction accumulate
   ```
4. **Long-lived radioactive sources do not decay by default.** In recent Geant4 releases (checked with 11.4.3) radioactive decay at rest is ignored for nuclides with a lifetime longer than 1 year, and Co-60 (about 7.6 years) and Cs-137 (about 43 years) are both affected. `sim.cc` therefore sets
   ```cpp
   G4HadronicParameters::Instance()->SetTimeThresholdForRadioactiveDecay(1.0e+60*year);
   ```
   and the physics list registers both `G4DecayPhysics` and `G4RadioactiveDecayPhysics`. Check the start-up log for `Threshold for very long decay time at rest`.
5. **Multithreading.** `sim.cc` uses `G4RunManagerFactory`, so `/run/numberOfThreads` and `/run/initialize` come from the macro. `action.cc` implements both `BuildForMaster()` and `Build()`, and `run.cc` enables ntuple merging so that all threads write **one** `output<run>.root`.
6. **Quantum-efficiency file.** `eff.dat` is read from the working directory. The loop reads with `while (datafile >> wlen >> queff)` and aborts with a clear error if the file is missing or empty. (Looping on `eof()` alone never terminates when the file cannot be opened.)
7. **Scoring volume.** The stepping action must add up the energy deposited **only inside the crystal**, and the scintillator must set `fScoringVolume = logicScintillator`. If the stepping action adds energy from every volume, the β⁻ electrons' energy loss in the surrounding air is added to each event and smears the spectrum: in a 1000-decay Co-60 test the 1.173 MeV peak dropped from 76 to 3 events and the sum peak from 302 to 11. Pointing `fScoringVolume` at the (non-existent) radiator gives zero energy deposit for every event.
8. **Selecting the model.** The default build has the scintillator on and the Cherenkov detector off. A macro that shoots protons without `/detector/Cherenkov true` simulates the NaI crystal and writes no photon hits.

---

## Making the model more realistic

The model is simple on purpose; each row below is a real component that is missing and what to add (in a suggested order):

| # | Component | Real spectrometer | This model | Effect on the spectrum, and what to add |
|---|---|---|---|---|
| 1 | Crystal | 1″×1″ to 3″×3″ NaI(Tl) cylinder in a protective housing | hollow annulus, 10–20 cm, around the source (about 95 % of 4π) | efficiency, peak-to-continuum ratio and the sum peak: use a cylinder of the lab crystal size at the lab source distance |
| 2 | Source | sealed in a 25 mm × 5 mm plastic disc | bare ion in air | β⁻ shoulder/tail and gamma scattering: add a plastic disc around the source ion |
| 3 | Shielding | 40 mm lead castle, bench and walls | none | backscatter peak near 0.2 MeV, lead X-rays and the continuum level: add lead rings |
| 4 | Light and photomultiplier | about 38 photons/keV, light collection, photocathode quantum efficiency, 7–9 % resolution at 662 keV | ideal energy deposit, Gaussian smearing added afterwards | resolution from the physics: simulate NaI(Tl) scintillation with the existing quantum-efficiency machinery |
| 5 | Electronics | amplifier, single-channel window, LLD scan, noise | none | window broadening and the 0.16 V offset: count in an LLD window of the lab width |
| 6 | Background | room background | none | flat plateau: add or subtract a measured background |
| 7 | Crystal response | slightly non-proportional light output | proportional | few-percent peak shifts: use a calibration curve |

Further ideas:

- Add the other sources of the reference set (Co-57, Ba-133, Na-22) for a multi-point energy calibration.
- Include absorption and Rayleigh scattering in the aerogel for a realistic Cherenkov photon spectrum.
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

Md Anas Rahman

## References

- G. F. Knoll, *Radiation Detection and Measurement* (scintillation spectrometry, Compton scattering, NaI(Tl)).
- Nucleonix Systems, *Gamma Ray Spectrometer GR 611M, technical data* (document NSPL/DOC/DS/GR611M/01): instrument and detector specifications.
- Geant4 Collaboration, *Book for Application Developers* and release notes (radioactive decay, G4AnalysisManager, multithreading).
- Frank–Tamm formula for Cherenkov photon yield (standard textbook result).
