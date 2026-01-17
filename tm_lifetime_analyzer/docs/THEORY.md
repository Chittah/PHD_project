# THEORY.md - Physical Theory of Tm Lifetime in YF3:Yb,Tm Compounds

## 1. Electronic Structure of Rare Earth Ions

### Tm³⁺ Energy Levels

Thulium trivalent (Tm³⁺) configuration: [Xe]4f¹²

**Ground state:** $^3H_6$

**Relevant excited states for NIR emission:**
- $^3F_4$ → NIR emission (~2 μm) - **Primary target**
- $^3H_5$ → intermediate level
- $^3H_4$ → excitation state

**Typical transition wavelengths:**
- 780 nm: ground state absorption (Yb)
- 1470 nm: $^3H_6 \rightarrow {}^3F_4$ (pump to Tm)
- 1900 nm: $^3F_4 \rightarrow {}^3H_5$ (output)
- 2300 nm: $^3F_4 \rightarrow {}^3H_6$ (deep red emission)

### Yb³⁺ Energy Levels

Ytterbium trivalent (Yb³⁺) configuration: [Xe]4f¹³

**Ground state:** $^2F_{7/2}$
**Excited state:** $^2F_{5/2}$

**Advantages as sensitizer:**
- Large absorption cross-section at 940-980 nm
- Excellent match with Tm³⁺ $^3H_6 \rightarrow {}^3F_4$ transition
- High quantum efficiency
- Long lifetime (~1 ms)

---

## 2. Energy Transfer Mechanisms

### Förster Energy Transfer (Resonant Transfer)

**Principle:** Non-radiative energy transfer between donor (Yb) and acceptor (Tm) ions.

**Transfer rate:**
$$W_{ET} = \frac{1}{\tau_D} \left(\frac{R_0}{R}\right)^6$$

where:
- $\tau_D$ = Donor (Yb) lifetime without acceptor
- $R$ = Donor-acceptor separation distance
- $R_0$ = Critical transfer distance (Förster radius)

**Förster Radius (YF₃ system):**
$$R_0 = 0.211 \left[\frac{\Phi_D n^{-4} \kappa^2 J}{Q_A}\right]^{1/6}$$

where:
- $\Phi_D$ = Donor quantum efficiency
- $n$ = Refractive index
- $\kappa^2$ = Orientation factor (range: 0-4, assume 2/3)
- $J$ = Spectral overlap integral
- $Q_A$ = Acceptor absorption cross-section

**For YF₃:Yb,Tm:** $R_0 \approx 3.5-4.5$ nm

### Spectral Overlap Integral

$$J = \frac{\int f_D(\nu) \epsilon_A(\nu) d\nu}{\int f_D(\nu) d\nu}$$

where:
- $f_D(\nu)$ = Donor (Yb) emission spectrum
- $\epsilon_A(\nu)$ = Acceptor (Tm) molar absorptivity

### Energy Transfer Efficiency

The fraction of Yb excitations transferred to Tm:

$$\eta = 1 - \frac{\tau_{Yb,Tm}^{short}}{{\tau_{Yb,alone}}}$$

Or from Tm lifetime enhancement:

$$\eta = 1 - \frac{\tau_{Tm,alone}}{\tau_{Tm,Yb}}$$

**Typical values in YF₃:Yb,Tm:**
- 0.1 mol% Tm: η ~ 20-30%
- 1.0 mol% Tm: η ~ 50-70%
- 5.0 mol% Tm: η ~ 80-95%

---

## 3. Lifetime and Quenching Mechanisms

### Radiative Lifetime

Transition probability (Einstein A coefficient):

$$A_{rad} = \frac{64\pi^4 e^2}{3h(4\pi\epsilon_0)c^3\lambda^4} n^3 S$$

where:
- $S$ = Judd-Ofelt intensity parameter
- $\lambda$ = Transition wavelength
- $n$ = Refractive index

For Tm³⁺ $^3F_4$ in YF₃:
$$\tau_{rad} = \frac{1}{A_{rad}} \approx 15-20 \text{ ms}$$

### Non-Radiative Quenching

#### 1. Multiphonon Relaxation
Spontaneous emission to lower levels via phonon emission:

$$W_{MR} = W_0 \exp(-\alpha \Delta E)$$

where:
- $W_0$ = Pre-exponential factor
- $\alpha$ = Coupling parameter
- $\Delta E$ = Energy gap to lower level

**For YF₃ (high phonon energy ~560 cm⁻¹):**
- Efficient quenching when gap < 2000 cm⁻¹
- Negligible when gap > 3000 cm⁻¹

#### 2. Concentration Quenching
At high doping, ions cluster and interact:

$$\frac{1}{\tau} = \frac{1}{\tau_0} + K[Tm]^n$$

where:
- $\tau_0$ = Lifetime at infinite dilution
- $[Tm]$ = Tm concentration
- $n$ = Quenching order (typically 1-2)
- $K$ = Quenching coefficient

**Critical concentration:** [Tm] > 1-2 mol% leads to quenching

#### 3. Ion-Ion Interaction Quenching

**Tm-Tm interaction (cooperative upconversion):**
$$^3F_4 + {}^3F_4 \rightarrow {}^3H_4 + {}^3H_6$$

Rate: $W_{TmTm} \propto [Tm]^2$ (quadratic dependence)

**Yb-Tm interaction (energy transfer back):**
$$^3F_4(Tm) + {}^2F_{7/2}(Yb) \rightarrow {}^3H_6(Tm) + {}^2F_{5/2}(Yb)$$

Reverse transfer reduces Tm lifetime.

---

## 4. Lifetime as Function of Composition

### Effective Lifetime Model

$$\frac{1}{\tau_{eff}} = \frac{1}{\tau_{rad}} + W_{ET} + W_{MR} + W_{Q}$$

where:
- $\tau_{rad}^{-1}$ = Radiative decay rate
- $W_{ET}$ = Energy transfer rate (Yb→Tm)
- $W_{MR}$ = Multiphonon relaxation rate
- $W_{Q}$ = Concentration quenching rate

### Dependence on Yb/Tm Ratio

**Low Yb (< 0.5 mol%):**
- Limited energy transfer
- Tm lifetime determined by intrinsic radiative lifetime
- $\tau_{Tm} \approx \tau_{rad} \approx 15-20$ ms

**Optimal Yb (1-3 mol%):**
- Efficient energy transfer (η > 80%)
- Yb acts as sensitizer
- $\tau_{Tm}$ increased to 20-25 ms
- Minimal back-transfer

**High Yb (> 5 mol%):**
- Concentration quenching increases
- Back-energy transfer to ground state
- $\tau_{Tm}$ decreases again
- Saturation of energy transfer

### Concentration Dependence (Empirical)

Frequently observed trend:

$$\tau_{Tm}([Yb],[Tm]) = \tau_0 + \frac{c_1[Yb]}{1 + c_2[Tm]}$$

with corrections for:
- Cross-relaxation
- Upconversion
- Clustering effects

---

## 5. Temperature Effects

### Temperature Dependence of Radiative Lifetime

Minimal change (within 5%) between 10-300 K for rare earth ions in crystals.

### Temperature Dependence of Non-Radiative Processes

**Multiphonon relaxation:**
$$W_{MR}(T) = W_{MR}(0) \exp(\theta_D T)$$

where $\theta_D \approx 0.01-0.05$ K⁻¹ for high-phonon materials

**Concentration quenching (thermal activation):**
Slight increase with temperature due to enhanced diffusion

**Net effect:** Lifetime typically decreases with temperature

---

## 6. Mathematical Models Used

### Model 1: Bi-exponential Decay
Represents two independent populations:
- Fast component: ions at cluster sites (enhanced quenching)
- Slow component: isolated ions (minimal quenching)

$$I(t) = I_0[A e^{-t/\tau_f} + (1-A) e^{-t/\tau_s}]$$

### Model 2: Energy Transfer Model
Accounts for time-dependent population transfer:

$$\frac{dN_{Tm}^*}{dt} = -\frac{N_{Tm}^*}{\tau} + W_{ET}(t)$$

Solution gives rise-time component:
$$I(t) \propto 1 - e^{-t/\tau_{rise}}$$

### Model 3: Effective Medium Approximation
For dilute doping:

$$\tau_{eff} = \tau_0 \left[1 + \frac{C}{C_0}\right]^{-1}$$

where:
- $\tau_0$ = Isolated ion lifetime
- $C$ = Ion concentration
- $C_0$ = Critical concentration

---

## 7. Spectroscopic Selection Rules

### Transition Strength (Judd-Ofelt)

Electric dipole transition strength:

$$S_{ED} = \sum_t \Omega_t |\langle J||U^{(t)}||J'\rangle|^2$$

where:
- $\Omega_t$ = Intensity parameters (t = 2, 4, 6)
- $U^{(t)}$ = Reduced matrix elements

### Parity Selection Rules

- $\Delta S = 0$ (spin-allowed)
- $\Delta L \leq 6$ (recommended)
- $\Delta J \leq 6$ (recommended)

**Tm³⁺ $^3H_6 \rightarrow {}^3F_4$ is f-f transition:** Electric dipole forbidden, but:
- Parity mixing via crystal field
- Vibronic coupling allowed
- Transition strength: $10^{-20} - 10^{-22}$ cm²

---

## 8. Crystal Field Effects

### YF₃ Crystal Structure
- Space group: P₂₁/c (monoclinic)
- 4 formula units per unit cell
- Two crystallographic sites (not equivalent)

### Crystal Field Splitting of Tm³⁺ $^3H_6$ (8 Kramers doublets)
Energy spacings: 0, 40, 110, 170, 230, 300, 370, 450 cm⁻¹

**Effect on lifetime:**
- Splits radiative transition (fine structure)
- Creates multiple decay channels
- Contributes to bi-exponential behavior

### Stark Effect on $^3F_4$ Level
Splitting determines absorption bandwidth and oscillator strength.

---

## 9. Quantum Efficiency

Overall quantum efficiency:

$$\Phi = \eta_{pump} \times \eta_{ET} \times \Phi_{rad}$$

where:
- $\eta_{pump}$ = Pump photon absorption efficiency
- $\eta_{ET}$ = Energy transfer efficiency (Yb→Tm)
- $\Phi_{rad}$ = Radiative quantum efficiency of Tm

For well-designed YF₃:Yb,Tm:
$$\Phi \approx 0.8 \times 0.85 \times 0.90 \approx 61\%$$

---

## 10. Key Physical Parameters for YF₃:Yb,Tm

| Parameter | Value | Unit |
|-----------|-------|------|
| Refractive index (n) | 1.50 | - |
| Phonon energy (ν_max) | 560 | cm⁻¹ |
| Tm radiative lifetime | 15-20 | ms |
| Yb radiative lifetime | 1.0-1.2 | ms |
| Förster radius (R₀) | 3.5-4.5 | nm |
| Critical Tm concentration | 1-2 | mol% |
| Optimal Yb concentration | 2-5 | mol% |
| Energy gap (³F₄ to ³H₅) | 2000 | cm⁻¹ |
| Absorption cross-section (Yb) | 20-25 | 10⁻²⁰ cm² |
| Absorption cross-section (Tm) | 1-3 | 10⁻²⁰ cm² |

---

## References

1. **Judd, B.R.** (1962). "Optical absorption intensities of rare-earth ions." *Physical Review*, 127(3), 750.

2. **Macalik, L.** et al. (2006). "Yb³⁺→Tm³⁺ energy transfer in YF₃ crystals." *Journal of Physics: Condensed Matter*, 18(22).

3. **Carnall, W.T.** et al. (1989). "Electronic energy levels of the trivalent lanthanides." *Argonne National Laboratory Report*, ANL-88-8.

4. **Förster, Th.** (1948). "Intermolecular energy migration and fluorescence." *Annalen der Physik*, 2(55), 55-75.

5. **Dexter, D.L.** (1953). "A theory of sensitized luminescence in solids." *Journal of Chemical Physics*, 21(5), 836-850.

6. **Kaminskii, A.A.** (1996). *Crystalline Lasers: Physical Properties and Operating Schemes*. CRC Press.

---

**Document Version:** 1.0  
**Last Updated:** 2024-01-17
