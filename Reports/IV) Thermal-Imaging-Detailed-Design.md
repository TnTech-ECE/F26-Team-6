# Thermal imaging subsystem | Project D.R.A.G.O.N.N.

Team 6 · Michael Lamberth · Detailed Design of Thermal Imaging Subsystem · December 4, 2026

## 1. Function and coverage

After the aircraft lands, a radiometric camera measures the visible surfaces of selected components while the aircraft is stationary, charging is off and the inspection lights are off. Each target receives its own measurement record. The camera measures radiation reaching the lens from the visible surface. A battery case can reveal surface heating while leaving an internal cell fault invisible. A warm board region can locate an anomaly without identifying which electrical element caused it. [1–3]

| Target | What the camera can evaluate | Evidence needed to interpret it |
| - | - | - |
| Battery housing | Temperature pattern across the exposed casing, excluding straps, labels of different material and background. This is the existing mandatory check. | Known aircraft pose, usable surface area, time since shutdown and healthy reference for that housing. |
| Motor housings | Map each of the four named motor positions separately. Observe exposed housing surfaces inside the field of view. Record how many of the four are measurable. | Same surface finish and viewing angle across comparison runs. Record flight/load conditions and cooldown time. Shiny metal can reflect a nearby heat source. |
| Electrical components and traces | Map visible connector bodies, electronic speed controller (ESC) packages and exposed board regions. Attribute heat to an individual trace only if its width, spacing and contrast can be resolved in the installed view. | Record component/location, electrical operating state and actual target width. Hidden conductors, tightly spaced traces and surfaces behind a cover must be marked as such. |

Report coverage for each named target. For motors and electrical surfaces, record whether the surface lies inside the image, whether an obstruction covers it and whether the camera resolves it. Assign a temperature finding only when the visible surface supports one. Component-specific alarm limits for these targets require bench data.

## 2. Specifications and constraints

| Requirement | Design value or condition | How to verify it |
| - | - | - |
| Thermal image | Lepton 3.5, 160 × 120 native pixels, nominal 57° horizontal view, approximately 8.7 unique frames/s. [1] | Enumerate modes and inspect native data and frame timestamps. |
| Camera placement | 12 in (305 mm) nominal lens-to-battery distance. Other targets may be at different depths. | Measure and record distance to each target plane in mm. |
| Battery sample count | At least 16 valid, unsaturated native samples inside the verified casing mask. | Test masks with 15 and 16 valid samples. Confirm a hidden housing cannot pass. |
| Operating state | Stationary, authorized, non-charging, lights off, prior to visible capture. | Log shutdown-to-capture delay in seconds, charge and lighting states, camera state and available ambient temperature in °C. |
| Data quality | Preserve raw units, scale, gain, timestamp, unique acquisition identity and correction status. | Reject stale or duplicate confirmation frames, saturation, obstruction and shutter correction transitions. |
| Host power | 5 V USB. Planning allowance for core and board together is 1 W, equivalent to 200 mA at 5 V. | Measure voltage and current during start-up, steady acquisition and shutter correction. Record instrument sampling limits. |
| Measurement practice | Account for emissivity, reflected temperature and viewing geometry. Preserve measurement conditions and findings for each target. [3–7] | Compare with a separately measured surface and repeat after changing the surrounding thermal scene. |

## 3. Hardware and assembly

<p align="center">
  <img src="Research%20of%20Subsystems/Thermal%20Image.webp" width="500" alt="FLIR Lepton 3.5 camera core" />
</p>

<p align="center"><b>Figure 1a:</b> <i>FLIR Lepton 3.5 camera core (U1). The core seats in the PureThermal 3 socket with the lens facing the inspection target. <a href="https://groupgets.com/products/flir-lepton-3-5">Camera specifications: GroupGets</a></i></p>

| Connection | Construction detail |
| - | - |
| H1 host → W1 cable → U2 interface | Plug the data-capable cable into an available Jetson carrier host port. The priced cable assumes USB-A at the host. USB-C terminates at the PureThermal 3. The same cable supplies 5 V and returns UVC data. |
| U2 interface → U1 core | With USB disconnected, seat the Lepton 3.5 in the board’s designated Lepton socket in the vendor-documented orientation. The commercial board supplies core power and handles the sensor interface. [1,2] |

```mermaid
flowchart TD
    H["H1 · available Jetson host port"] -->|"5 V and ground via W1"| U["U2 · PureThermal 3 USB-C"]
    U -->|"Board socket supplies power and control"| C["U1 · Lepton 3.5"]
    C -->|"Thermal samples via socket"| U
    U -->|"UVC numeric frames via W1"| H
```

The Lepton 3.5 senses infrared radiation. The PureThermal 3 serves as its USB interface board, and the Jetson performs the component-level analysis. On the Jetson, identify the board and its available capture formats. Select a numeric stream such as 16-bit Y16, then verify the radiometric mode and temperature scale against a reference target. A visible preview confirms image delivery. The reference check establishes whether the pixel values support a temperature reading. Record the firmware version and settings alongside the first verified frame. The commercial interface board supplies the required circuitry. [2,3,8]

<p align="center">
  <img src="Research%20of%20Subsystems/purethermal-3.jpg" width="500" alt="PureThermal 3 interface board" />
</p>

<p align="center"><b>Figure 1b:</b> <i>PureThermal 3 USB interface board (U2). The board receives thermal frames from the seated core over SPI and delivers them to the host through its USB-C connector. <a href="https://groupgets.com/products/purethermal-3">Photo source: GroupGets</a></i></p>

Valinor Dispatch will define the board’s final mounting location and attachment method during dock integration. The team will install the board according to the sponsor’s specifications and verify thermal coverage at the installed position.

## 4. Thermal interfaces

| Input or output | Data used by the subsystem |
| - | - |
| Inspection manager → thermal adapter | Inspection identity, authorization, aircraft identity, stationary and charge state, shutdown/landing timestamp, lights-off state and capture request. Abort acquisition when authorization is lost. |
| Camera → thermal adapter | Native frame, dimensions, format, timestamp, gain, radiometric configuration and available sensor/correction status. Preserve the original numeric image independently of its color preview. |
| Target map and reference → adapter | Component and position, native-coordinate mask, valid poses, surface and reference configuration, healthy operating conditions. |
| Thermal adapter → inspection service | Per-target identity, timestamp, valid pixel count, median and maximum surface temperature in °C when available, applicable reference and delta, validity/reason, raw-evidence handle. Preserve unavailable measurements as missing values. |

<p align="center">
  <img src="Research%20of%20Subsystems/Jetson_Orin_NX.jpg" width="500" alt="NVIDIA Jetson Orin NX module" />
</p>

<p align="center"><b>Figure 2:</b> <i>NVIDIA Jetson Orin NX 16 GB module. The thermal interface cable connects to a USB host port on the carrier board. Image source: NVIDIA.</i></p>

## 5. Capture and decision flow

```mermaid
flowchart TD
    A{"Authorized, stationary, lights off and charging off?"} -->|No| B["Block thermal capture"]
    A -->|Yes| C["Acquire fresh numeric frame"]
    C --> D{"Valid radiometry and usable target mask?"}
    D -->|No| E["Record target and invalidity reason"]
    D -->|Yes| F["Record surface measurements for this target"]
    F --> G{"Qualified reference and decision rule?"}
    G -->|No| H["Reporting ends at measurement or coverage finding"]
    G -->|Yes| J["Evaluate component-specific delta"]
    J --> K{"Battery delta at least +12 °C above reference?"}
    K -->|Yes| L["Request independent confirmation while authorized"]
    K -->|No| M["Record result under applicable rule"]
    L --> N["Retain both acquisitions and confirmation status"]
```

Apply the target check to each mapped region. The battery rule is specified in §7. A failed quality check permits one authorized recapture. Retain a valid first high reading if confirmation fails, flag the missing evidence, and withhold a confirmed FAIL. The thermal adapter sends component evidence to the inspection service.

## 6. Bill of materials and delivered cost

US retail listings checked December 4, 2026. The estimate covers one camera core, one USB interface board and one data cable. The cable selection assumes an available USB-A host port on the sponsor’s Jetson carrier.

| Ref. | Item and purchase quantity | Manufacturer / model | Distributor / order ID | Price |
| - | - | - | - | -: |
| U1 | Radiometric camera, 1 | Teledyne FLIR 500-0771-01 | [GroupGets 500-0771-01](https://groupgets.com/products/flir-lepton-3-5) | $172.00 |
| U2 | USB interface, 1 | GroupGets PureThermal 3 | [GroupGets PURETHERMAL-3](https://groupgets.com/products/purethermal-3) | $119.99 |
| W1 | USB-A to USB-C data cable, approximately 1 m, 1 | Adafruit 4474 | [Adafruit 4474](https://www.adafruit.com/product/4474) | $4.95 |
| H1 | Installed host | Sponsor-furnished Jetson carrier and dock | Reuse, no purchase | $0.00 |
| | **Installed parts subtotal** | | | **$296.94** |

| Installed merchandise | Shipping allowance | Estimated tax | Estimated delivered cost |
| -: | -: | -: | -: |
| $296.94 | $20.00 | $30.90 | **$347.84** |

The estimate allows $10 each for GroupGets and Adafruit shipping. Estimated sales tax is 9.75% of merchandise plus seller-billed freight.

## 7. Engineering analysis and decision margin

### Coverage and smallest meaningful target

At perpendicular distance D, horizontal scene width is approximately 2D × tan(57°/2). At 305 mm this gives about 331 mm wide × 248 mm high, assuming square pixels and the native 4:3 image. Average sample spacing is 2.07 mm/pixel. A 4 × 4 patch spans about 8.3 × 8.3 mm at the battery plane. Sixteen scattered pixels along an edge have a different evidentiary value from sixteen interior pixels within one surface. Count only samples assigned to the correct material. [1,3]

| Illustrative width at the 305 mm plane | Native pixels across | Interpretation |
| - | -: | - |
| 20 mm exposed motor surface | 9.7 | Potentially enough interior samples if in view. Measure the actual exposed area. |
| 10 mm controller package | 4.8 | Package-level heating may be measurable. Verify that edge pixels and nearby parts do not dominate. |
| 2 mm conductor | 0.97 | A sample mixes the conductor and its surroundings. Individual-conductor temperature is unsupported. |
| 0.5 mm trace | 0.24 | Report only a resolvable board-region anomaly. |

These are example dimensions. For a 20 in (508 mm) aircraft envelope, the single centered view covers about 65% of the envelope width at that plane. Mapping the four motor positions is essential because a centered battery image may miss peripheral motors entirely. Scaling a displayed image cannot recover missing optical detail.

### Battery decision thresholds and the 4 °C margin

The values are battery prototype action thresholds above a matched healthy reference. They do not define allowable battery temperature, sensor tolerance, internal-cell temperature or motor/trace limits. The available design evidence establishes the intended actions but supplies no measured healthy distribution, component-maker limit or optimization study deriving the exact numbers. ISO and ASTM guidance informs how to make and interpret measurements. It does not establish these project thresholds. The team will evaluate these thresholds during bench testing. [4–7]

| Example with healthy reference at 32 °C | Delta | Battery finding under the existing rule |
| - | -: | - |
| 39.9 °C, valid reading | +7.9 °C | Below warning threshold for this thermal check |
| 40.0 °C, valid reading | +8.0 °C | WARN |
| 43.9 °C, valid reading | +11.9 °C | WARN |
| 44.0 °C, first valid reading | +12.0 °C | WARN pending confirmation |
| Independent valid reading also at or above 44.0 °C, same reference | ≥+12.0 °C twice | Confirmed prototype FAIL |

**Why use two levels?** At +8 °C, the prototype flags a battery reading for maintenance review. At +12 °C, it requests a second valid reading before escalating. This gives the operator an early warning and a higher bar for a confirmed finding. The exact cutoffs still require tests on the installed system. Motor housings and electrical components have different loads, materials and cooling rates, so each needs its own healthy reference and validation.

**Why the 4 °C gap matters.** At a measured delta of +10 °C there are only 2 °C to either boundary. Illustratively, if installed testing establishes a delta uncertainty of ±3 °C, that result spans +7 to +13 °C and crosses both boundaries. Even ±1 °C can change the classification of a reading at +11.5 °C. These examples explain the consequence of uncertainty; they introduce no new alarm limits.

**What camera accuracy contributes.** The Lepton listing gives typical high-gain accuracy as the greater of ±5 °C or 5%, and wider typical low-gain errors. Under an illustrative ±5 °C error on each reading, a current reading 5 °C high and a healthy reference 5 °C low inflate the delta by 10 °C. If both readings are 5 °C high, the common error cancels. The installed camera can fall between these examples. They are arithmetic illustrations, not a statistical confidence interval. The quoted sensitivity of less than 0.05 °C describes small thermal contrast under specified conditions. It cannot justify ±0.05 °C absolute accuracy or a 4 °C decision margin. [1,3]

**Why repeat the high reading?** A new acquisition can catch a transient, a buffered image or a short-lived obstruction. At 8.7 unique images/s, successive unique frames are roughly 0.115 s apart. A shiny motor reflecting the same warm object can give nearly the same wrong result twice. A duplicate image, a shared reflection or a bad reference defeats the intended confirmation. Verification must distinguish a fresh acquisition from an independent observation.

**How to determine whether these values work.** First, compare the installed camera with an independently measured surface over the intended temperature range. Next, collect healthy post-flight measurements by component, shutdown delay, ambient condition and relevant operating load. Hold separate sessions back from reference construction. For each session, record the measured delta, reference uncertainty and whether it crossed either threshold. Use a separate controlled coupon to produce known differences around +8 and +12 °C. Report the error in °C, spread across sessions, false alarms among healthy cases and missed anomalies among challenge cases. Report counts and denominators. Evaluate motor and electrical data separately. Actual threshold performance remains unverified until those measurements exist.

### Verification record

| Check | Record | Interpretation |
| - | - | - |
| Conversion | Numeric frame, mode, gain, scale, reference instrument and measured temperature | Only a verified T-linear encoding permits °C = counts × K/count − 273.15. Example: 30000 at 0.01 K/count = 26.85 °C. [3] |
| Camera power and timing | USB volts, amps, watts and unique frames/s; shutdown-to-capture delay and confirmation separation in seconds | Compare with 1 W allowance and nominal cadence. Verify light-off capture and shutter correction handling. |
| Coverage | Distance, pose, valid pixel count for each target, motors measured out of four and labeled native frames | Each numerical finding must identify its physical surface. Missing mandatory battery coverage yields UNVERIFIED. |
| Reference and interference | Repeated independent surface readings with the fixtures cold/warm and before/after shutter correction | Report changes in °C, emissivity assumptions, reflected background, elapsed time and limitations. |
| Decision boundaries and failures | Replay valid deltas immediately below, at and above each boundary. Exercise missing reference, disconnection, stale data and invalid second capture. | Confirm exact boundary behavior in §7, valid-sample gate and retention of original evidence. |

## References

1. Teledyne FLIR / GroupGets. Lepton 3.5, part 500-0771-01. [Specifications](https://groupgets.com/products/flir-lepton-3-5)

2. GroupGets. PureThermal 3, board datasheet and mechanical STEP file. [Product resources](https://groupgets.com/products/purethermal-3)

3. Teledyne FLIR. Radiometry with Lepton, measurement modes and environmental influences. [Technical guidance](https://oem.flir.com/learn/thermal-integration-made-easy/radiometry-with-lepton/)

4. ISO 18434-1:2008. Machinery thermography, general procedures. Used for recording conditions and considering reflected temperature and emissivity. [ISO](https://www.iso.org/standard/41648.html)

5. ISO 18434-2:2019. Thermographic image interpretation and diagnostics. Used for the distinction between a measured anomaly and a component diagnosis. [ISO](https://www.iso.org/standard/67617.html)

6. ASTM E1933-14(2022). Measuring and compensating for emissivity using infrared imaging radiometers. Used for surface-specific reference checks. [ASTM](https://store.astm.org/standards/e1933)

7. ASTM E1934-99a(2024). Examining electrical and mechanical equipment with infrared thermography. Used for documenting visible exceptions and inspection scope. [ASTM](https://store.astm.org/e1934-99ar24.html)

8. GroupGets. PureThermal UVC capture examples. [Software reference](https://github.com/groupgets/PureThermal-UVC-Capture)

9. OpenAI, ChatGPT (GPT-6), assisted with locating sources, comparing component prices, checking budget calculations, drafting the thermal subsystem design report, and formatting figures, December 4, 2026.