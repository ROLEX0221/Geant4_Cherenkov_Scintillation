#!/usr/bin/env python3
"""
Compare the Geant4 NaI/Co-60 energy-deposition spectrum with the lab
gamma-ray-spectrometer discriminator-voltage scan.

  python analysis/compare_co60.py [geant4_output.root]

Needs: numpy scipy matplotlib uproot
Steps
  1. fit the three lab peaks (Gaussian + linear background)
  2. calibrate  V = a*E + b  from the two photopeaks (1.1732, 1.3325 MeV)
  3. take the Geant4 Edep, apply a Gaussian energy resolution FWHM = c*sqrt(E)
     (c fixed by the lab FWHM of the two photopeaks), convert to volts
  4. overlay on the measured spectrum with ONE normalisation factor
"""
import sys
import numpy as np
import uproot
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit

ROOT_FILE = sys.argv[1] if len(sys.argv) > 1 else "data/co60_geant4_50k_events.root"
E1, E2 = 1.1732, 1.3325          # Co-60 gamma energies [MeV]
ME = 0.51099895                  # electron mass [MeV]

# ---------------------------------------------------------------- lab data
lab = np.genfromtxt("data/Co60_ULD_scan.csv", delimiter=",", skip_header=1)
V, y1, y2, y3 = lab[:, 0], lab[:, 1], lab[:, 2], lab[:, 3]

def gauss(x, A, mu, s, c0, c1):
    return A * np.exp(-0.5 * ((x - mu) / s) ** 2) + c0 + c1 * x

def fit_peak(x, y, lo, hi, mu0, s0=0.2):
    m = (x >= lo) & (x <= hi)
    p0 = [y[m].max() - y[m].min(), mu0, s0, y[m].min(), 0.0]
    p, cov = curve_fit(gauss, x[m], y[m], p0=p0,
                       sigma=np.sqrt(np.maximum(y[m], 1)), maxfev=20000)
    return p, np.sqrt(np.diag(cov))

windows = {"backscatter": (0.9, 2.0, 1.4), "photopeak 1": (6.9, 8.0, 7.4), "photopeak 2": (7.9, 9.0, 8.4)}
print("=== lab peak fits (Gaussian + linear background) ===")
fits = {}
for name, y in (("Dataset 1 (measured x6)", y1), ("Dataset 2", y2), ("Dataset 3", y3)):
    fits[name] = {}
    for w, (lo, hi, mu0) in windows.items():
        p, e = fit_peak(V, y, lo, hi, mu0)
        fits[name][w] = (p, e)
        print(f"{name:24s} {w:12s} centre {p[1]:.3f}+-{e[1]:.3f} V  FWHM {abs(p[2])*2.3548:.3f} V"
              f"  area {abs(p[0]*p[2])*np.sqrt(2*np.pi)/0.1:8.0f} counts")

p1, p2, pb = (fits["Dataset 1 (measured x6)"][k][0] for k in ("photopeak 1", "photopeak 2", "backscatter"))
a = (p2[1] - p1[1]) / (E2 - E1)
b = p1[1] - a * E1
print(f"\ncalibration (two photopeaks only):  V = {a:.3f} * E[MeV] + {b:.3f}")
print(f"backscatter peak -> {(pb[1]-b)/a:.3f} MeV   (physics: {E1/(1+2*E1/ME):.3f} - {E2/(1+2*E2/ME):.3f} MeV)")
print(f"peak ratio  V2/V1 = {p2[1]/p1[1]:.4f}   vs  E2/E1 = {E2/E1:.4f}")
fw1, fw2 = abs(p1[2]) * 2.3548 / a, abs(p2[2]) * 2.3548 / a          # FWHM in MeV
c_res = 0.5 * (fw1 / np.sqrt(E1) + fw2 / np.sqrt(E2))
print(f"resolution: FWHM/E = {100*fw1/E1:.1f}% at {E1} MeV, {100*fw2/E2:.1f}% at {E2} MeV  -> FWHM = {c_res:.4f}*sqrt(E)")

# ---------------------------------------------------------------- Geant4
edep = uproot.open(ROOT_FILE)["Scoring"].arrays(library="np")["fEdep"]
n_ev = len(edep)
print(f"\n=== Geant4: {n_ev} Co-60 decays, {int((edep==0).sum())} with no energy deposit "
      f"({100*(edep==0).mean():.2f} %) ===")
for name, E in (("photopeak 1.1732", E1), ("photopeak 1.3325", E2), ("sum peak 2.5057", E1 + E2)):
    n = int(((edep > E - 0.005) & (edep < E + 0.005)).sum())
    print(f"  within +-5 keV of {name:17s}: {n:6d}  ({100*n/n_ev:.2f} % of decays)")

rng = np.random.default_rng(12345)
e = edep[edep > 0]
sig = c_res * np.sqrt(e) / 2.3548
e_smeared = e + rng.normal(0.0, sig)
v_sim = a * e_smeared + b
edges = np.concatenate([V - 0.05, [V[-1] + 0.05]])
h_sim, _ = np.histogram(v_sim, bins=edges)

# one normalisation factor: match the fitted area of photopeak 1
ps, _ = fit_peak(V, h_sim.astype(float), 6.9, 8.0, 7.4)
area_sim1 = abs(ps[0] * ps[2])
area_lab1 = abs(p1[0] * p1[2])
scale = area_lab1 / area_sim1
ps2, _ = fit_peak(V, h_sim.astype(float), 7.9, 9.0, 8.4)
r_sim = abs(ps2[0] * ps2[2]) / area_sim1
r_lab = abs(p2[0] * p2[2]) / area_lab1
print(f"\narea ratio photopeak2/photopeak1:  Geant4 {r_sim:.3f}   lab {r_lab:.3f}")
print(f"Geant4 peak FWHM after smearing: {abs(ps[2])*2.3548:.3f} V / {abs(ps2[2])*2.3548:.3f} V"
      f"   lab: {abs(p1[2])*2.3548:.3f} V / {abs(p2[2])*2.3548:.3f} V")

# ---------------------------------------------------------------- figure
fig, ax = plt.subplots(2, 1, figsize=(11, 9.5))
bins = np.linspace(0, 2.9, 291)
ax[0].hist(edep[edep > 0], bins=bins, histtype="stepfilled", color="#4c72b0", alpha=0.85)
ax[0].set_yscale("log")
ax[0].set_xlabel("Energy deposited in NaI per decay [MeV]")
ax[0].set_ylabel("events / 10 keV")
ax[0].set_title(f"Geant4: Co-60 source inside NaI annulus ({n_ev:,} decays, no resolution applied)")
for x, t in ((E1, "1.173"), (E2, "1.333"), (E1 + E2, "2.506 (sum)")):
    ax[0].axvline(x, color="k", ls=":", lw=0.8)
    ax[0].text(x, ax[0].get_ylim()[1] * 0.55, t, rotation=90, va="top", ha="right", fontsize=9)
for x in (0.9634, 1.1181):
    ax[0].axvline(x, color="gray", ls="--", lw=0.8)
ax[0].text(0.95, 1.6, "Compton edges\n(0.963, 1.118 MeV)", ha="right", fontsize=8, color="dimgray")

ax[1].plot(V, y1, "o-", ms=3, lw=1.3, color="#1f77b4", label="Lab: measured x 6 (Dataset 1)")
ax[1].plot(V, h_sim * scale, "-", lw=2, color="#d62728",
           label="Geant4, smeared + calibrated (1 normalisation factor)")
ax[1].set_xlim(0, 9.2)
ax[1].set_xlabel("ULD voltage [V]")
ax[1].set_ylabel("counts per 60 s")
ax[1].set_title("Lab gamma-ray spectrometer vs Geant4")
ax[1].grid(alpha=0.3)
ax[1].set_ylim(0, 16500)
ax[1].legend(loc="upper center")
sec = ax[1].secondary_xaxis("top", functions=(lambda v: (v - b) / a, lambda en: a * en + b))
sec.set_xlabel("energy [MeV]  (calibration from the two photopeaks)")
ax[1].annotate("Compton backscatter peak\n(absent in simulation: no material\naround the source/crystal)", xy=(1.47, 9150),
               xytext=(1.9, 10300), arrowprops=dict(arrowstyle="->"), fontsize=9)
plt.tight_layout()
plt.savefig("docs/figures/co60_geant4_vs_lab.png", dpi=150)
print("\nwrote docs/figures/co60_geant4_vs_lab.png")
