# Detailed Design - Controlled Lighting Subsystem

The Controlled Lighting Subsystem is responsible for giving the four visible-light cameras the same illumination on every inspection of the docked drone, so that a change between two images comes from the drone and not from shadows, glare or ambient light. It sits between the dock's inspection authorization and the cameras. It switches the lights on only while an inspection is authorized and only after thermal capture is finished, and it switches them off when an inspection ends or permission is lost. The dock keeps all flight and charging authority; this subsystem never decides whether the drone is safe to inspect or fly [1].

At a high level, one inspection works as follows. The dock authorizes the inspection, and Michael's thermal camera measures the upper battery housing with the visible lights off. When thermal capture is complete, Lucas's inspection service requests GENERAL lighting. The Jetson then drives two 3.3 V control lines high, each of which switches one 12 V white LED strip through its own MOSFET driver board, and the service waits the settling interval measured on the bench. Aaron's four cameras capture fresh images one view at a time, and the lights turn off after capture or immediately on loss of permission. Lucas receives the lighting mode, timing and frame quality together with the images.

The design is deliberately simple: two strips, two driver boards, three fuses and three control wires from the Jetson. The team expects lighting permission to come through the Jetson itself rather than from a separate dock output (Aaron, team chat, December 3, 2026), so the Jetson is the controller. Each driver board already has a 10 kΩ pull-down on its input, so an unpowered, rebooting or disconnected Jetson pin reads low and leaves the strip off [7]. Directional (shallow-angle) lighting is an optional bench comparison and is added to normal inspection only if testing shows a measurable benefit [1].

This document is the first detailed revision of the subsystem, not a final design. No prototype has been built yet, so every number here is a design value or an estimate until the measurements described in the Analysis are made, and the design will continue to be refined as parts arrive and testing produces data.

## Specifications and Constraints

The Controlled Lighting Subsystem is governed by constraints that come from the thermal and camera subsystems, the dock's power and authorization interface, safety standards, and the team's budget. SYS-04 and LGT-01 to LGT-07 below are the requirement numbers from the team's integrated design document [1], and the report follows the department's Detailed Design Specifications [2]. The specifications and the rationale for each are as follows:

1.  The subsystem shall keep all visible lights off during thermal capture and between inspections (LGT-01).
- The thermal camera must read the drone before the LED strips add any heat, so thermal capture comes first with the lights cold [1].
- The lights are energized only for the few seconds of visible capture, which also limits heating of the fixtures.

2.  Each 1 m strip shall be switched by its own channel whose continuous current rating exceeds the measured load (LGT-02).
- Each Adafruit 4612 strip is rated 10 W at 12 V, which is 0.83 A [3, 4]. The Adafruit 5648 driver is rated 1.5 A continuous and 3 A peak [5, 6].
- Two strips on one board would draw 1.67 A, above the 1.5 A rating, so each strip gets its own driver.

3.  The subsystem shall accept a camera frame only after the lights have settled, and only from the current lighting mode (LGT-03).
- The cameras have no trigger pins, so a measured settling wait and discarding of buffered frames are the only way to keep a frame from a lighting transition out of the analysis [1].

4.  In the repeatability test, the brightness of a fixed gray patch shall stay within ±5% of its own 10-cycle mean, for each view and mode, across 10 independent off/on cycles (SYS-04).
- This is the team's adopted acceptance limit. It keeps exposure repeatable for the cameras and the machine-learning pipeline [1].

To always provide safe operation, the subsystem shall be designed with the following constraints:

5.  The subsystem shall turn the lights off when power, software or dock authorization fails, within 2 seconds of the last valid authorization (LGT-07).
- The team's dock contract uses a 1 Hz authorization heartbeat, and a lost heartbeat for 2 seconds aborts the inspection [1].
- Power loss, a stopped or restarted inspection service, and heartbeat loss are handled by the design below. A complete freeze of the Jetson is handled by its hardware watchdog reboot, whose timeout is an open item (see Analysis).

6.  Each LED branch shall be separately fused, and the lighting supply shall be separate from the camera USB hub.
- The team budget assumes a protected 12 V/3 A LED branch and a 5 V/2 A hub supply that must keep 20% margin, meaning hub input of at most 8 W (1.6 A at 5 V) [1].
- **Standards constraint:** IEC 62368-1 is used as a design reference for identifying energy sources and safeguards. The design uses a protected low-voltage feed, a fuse on every branch, separate logic and load wiring, strain relief and service access. This report does not claim certification [10].

7.  The LED emitters shall not be directly visible to a person servicing the dock, and the lights shall be on only during image capture.
- **Ethics and safety constraint:** IEC 62471 covers the photobiological safety of lamps and lamp systems, including LEDs [11]. In this revision the strips face inward along the dock walls, away from a person's normal line of sight at the service opening, and are lit only for seconds per inspection; a frosted diffuser cover is a planned improvement. The fixture has not yet been measured or classified under IEC 62471.

8.  The subsystem shall never contribute to a PASS when its own evidence is missing.
- **Ethics and safety constraint:** a false PASS could leave a faulty aircraft in service. The inspection result supports the remote pilot's preflight check under 14 CFR Part 107 and does not replace it [1]. If lighting is not confirmed for a view, that view is reported as not verified.

To interface with the other subsystems and the dock, the subsystem must follow these constraints:

9.  The LED branch shall run from a regulated 12 V source rated for at least 3 A, and the control signals shall be 3.3 V logic from the Jetson carrier with no LED load current through any GPIO pin.
- The strips are rated 12 V [3, 4]. The Adafruit 5648 accepts a logic input of roughly 2.5 to 20 V depending on which Adafruit page is read, so 3.3 V logic is sufficient [5, 6].

10.  The mounts shall allow angle adjustment, and a diffuser cover in a later revision, without covering cameras, charging hardware or the drone's motion envelope (LGT-04).
- The dock is 30 × 40 × 14 in and the drone footprint is up to 20 × 20 in, centered, leaving about 5 in on each side across the 30 in width and 10 in across the 40 in length [1].

11.  **Socio-economic constraint:** the lighting purchase shall stay within the team's lighting cost band of $111.80 to $186.80.
- This is a student-budget project and the band is part of the team budget [1]. The Bill of Materials shows where this design sits against it.

## Overview of Proposed Solution

One strip is placed on each long (40 in) wall, facing inward toward the drone. Each strip is an Adafruit 4612 cool-white COB strip, 12 V, 10 W/m, 6000–6500 K, with a datasheet CRI of 90 or higher [3, 4]. Each strip is switched by its own Adafruit 5648 MOSFET board, which connects the strip's negative side to ground when its input is driven high [5, 6]. The Jetson drives the two board inputs directly through two 3.3 V GPIO lines, CMD_A and CMD_B, with a shared ground.

A short Python module on the Jetson, `lighting_control.py`, owns those two pins using NVIDIA's Jetson.GPIO library [9]. It starts both pins low, turns the lights on only while the dock heartbeat is fresh, turns them off by itself if no validated heartbeat arrives for 1.5 seconds, and drives both pins low on every normal exit. The inspection service runs under systemd with automatic restart (`Restart=always`, `RestartSec=1`), so a crashed service is restarted and its first action is to set both pins low.

Below is the power budget for the lighting subsystem with both strips on, which is the worst case because only one lighting mode is used at a time. The strip figures are the datasheet's 10 W/m [3, 4].

**Power Budget (GENERAL Lighting, Both Strips On)**

| Input Voltage | Component | Quantity | Current (A) | Power (W) |
| --- | --- | --- | --- | --- |
| 12 | Adafruit 4612 LED strip, 1 m | 2 | 0.83 each, 1.67 total | 10 each, 20 total |
| | Adafruit 5648 MOSFET board (AO3406, 70 mΩ listed) | 2 | in series with strip | about 0.05 each |
| | Adafruit 5648 onboard power LED | 2 | about 0.001 each | about 0.01 each |
| | Littelfuse fuses F1 (3 A), F2 and F3 (2 A) | 3 | in series | negligible |
| | **Totals** | | **about 1.67** | **about 20.1** |

The 12 V/3 A branch can supply 36 W, so the lighting load uses about 56% of it, and the 3 A feed fuse F1 carries 1.67 A. The 36 W figure is capacity and not an additional load.

## System Architecture

The overall architecture of the subsystem is defined as follows.
1.  Two opposing 1 m white LED strips (L1, L2) provide GENERAL illumination from the two 40 in walls.
2.  Each strip is switched on its negative side by its own MOSFET board (U1, U2).
3.  The Jetson commands each board with a 3.3 V signal (CMD_A, CMD_B) over a three-wire harness (J2) with a common ground.
4.  A fused 12 V feed (F1) supplies both branches, and fuses F2 and F3 protect each strip branch.
5.  Lighting software on the Jetson keeps the strips off unless the dock heartbeat is fresh, and every exit path leaves both pins low.
6.  Custom adjustable brackets hold each strip on a backing bar and set its height and aiming angle.

<div align="center">
    <img width="760" alt="Product photographs of the Adafruit 4612 LED strip and Adafruit 5648 MOSFET driver board" src="../Documentation/Electrical/Schematics/Lighting/Parts.jpg" />
    <p><strong>Figure 1:</strong> Selected parts: Adafruit 4612 COB strip and Adafruit 5648 MOSFET board (manufacturer photos, Adafruit Industries) [3, 6]</p>
</div>

**LED Strips (L1, L2)**: For Team 6's functional prototype, we have chosen the Adafruit 4612 cool-white COB strip, 1 m, 12 V, 480 LEDs per meter, 6000–6500 K, rated 10 W/m and 1100 lm/m on the manufacturer's datasheet [3, 4]. A COB strip has no visible individual emitters, so it gives an even line of light, and it runs from a plain regulated 12 V supply with no constant-current driver because it carries its own current-limiting resistors. The datasheet lists a CRI of 90 or higher, while the product page text says 85 or higher; the CRI will be treated as unconfirmed until it is checked on the delivered strip. The team's cool-white baseline was kept rather than chasing a particular color temperature. The cameras' white balance and exposure are locked for every capture, so each inspection is compared against images taken under the same spectrum; what matters for repeatability is that the spectrum never changes, not its exact value. One white spectrum is therefore used for all general lights, and the warm-white Adafruit 4613 (about 3000 K) is kept only as a comparison [3, 4].

**MOSFET Boards (U1, U2)**: Each strip is switched by an Adafruit 5648 MOSFET driver board, rated 1.5 A continuous and 3 A peak, with a JST connector rated 2 A continuous [5, 6]. According to the board's published design files, the input drives the gate of an AO3406 N-channel MOSFET directly, a 10 kΩ resistor pulls the input to ground, a diode across the output protects against inductive kickback, and a red indicator LED on the input can be disconnected by cutting solder jumper SJ2 [7]. The built-in pull-down is what keeps a strip off when the Jetson pin is not driving, so no external resistors are needed on the control lines. One strip draws 0.83 A, leaving 0.67 A of nameplate margin on each board.

**Fuses and Wiring (F1–F3, W1)**: F1 (3 A) protects the feed and F2 and F3 (2 A) protect each strip branch. All three are Littelfuse automotive blade fuses; F1 is rated 32 V DC on its distributor listing, and F2 and F3 are the 2 A part from the same series [8]. Wiring is proposed as 18 AWG for the feed, 20 AWG for each LED pair and 24 AWG for the three control wires, with each positive and return pair routed together and 12 V kept apart from the logic wires.

**Strip Mounting and Diffusion**: In this revision each strip is fixed to a straight backing bar from shop stock, and the bar is held by the adjustable brackets described below. The aluminum channel and frosted lens kit planned earlier was removed because its supplier is not on the department's approved vendor list. A diffuser cover is still a planned improvement, and one will be added from an approved vendor once fit and glare data are available from the bench.

**Electronics Mounting**: The two driver boards, the three fuse holders and the terminal blocks for J1 and J2 mount on insulated standoffs inside one small electronics cover, with cable relief where the strip pairs and control wires leave. No loose components are soldered into the harness.

## Interface with Other Subsystems

The following table defines what passes between the lighting subsystem and each teammate's subsystem, the method of communication, and who accepts the result.

| Teammate and subsystem | What passes between us | Method and data | Acceptance |
| --- | --- | --- | --- |
| Michael: thermal | The lights are physically off before thermal capture; the thermal step reports completion. | Software state in Lucas's inspection service; there is no electrical link. | Together we compare a cold lights-off thermal reference with one taken after repeated lighting cycles. |
| Aaron: cameras and dock coordination | Camera positions, locked test settings, fresh-frame timing, dock clearance and the shared electrical interface. | Camera frames only. The cameras have no trigger pins, so timing is by software and a measured settling wait. | Together we check each view and fit the fixtures without blocking cameras, drone or charger. |
| Lucas: inspection software | The dock adapter supplies the safe state and a valid heartbeat. The inspection service calls `feed()` for each validated heartbeat and `general()` / `off()` for lighting. | Python calls into `lighting_control.py`, which drives two Jetson GPIO pins (CMD_A, CMD_B) at 3.3 V. Lucas's software logs the lighting mode, run ID, time, camera ID and rejected frames. | We agree the two header pins and confirm their levels on the actual carrier. |
| Samuel: lighting | Strips, drivers, fuses, harness, mounts, lighting software and measurements. | Supplies the schematic, software, test evidence and updated power and cost values. | The lighting subsystem does not grant dock authorization. |

J2 is the local harness numbering, not Jetson header pins. The two header pins will be chosen from the carrier board's documentation, using pins that rest low or as inputs at boot, and not from the Orin NX module name. Each driver input draws about 0.5 mA from its Jetson pin (0.33 mA through the 10 kΩ pull-down and a little more through the indicator LED). If the carrier uses auto-direction level shifters such as the TXB0108, SJ2 will be cut on both boards and, if the carrier still cannot drive the input cleanly, add a 3.3 V logic buffer between J2 and the boards.

## 3D Model of Custom Mechanical Components

The strips are held by adjustable brackets designed for this subsystem. Two identical cheeks form one adjustable joint. The upright ears bolt face to face on an M4 pivot with the feet pointing away from the joint; one foot attaches to the mock wall and the other carries the strip's backing bar. Each strip uses two joints, four joints in total, with all pivot axes parallel to the strips.

<div align="center">
    <img width="760" alt="Two solid-model views of one proposed bracket cheek" src="../Documentation/3D%20Models/Lighting/M1_Bracket.png" />
    <p><strong>Figure 2:</strong> Bracket cheek M1, two views of the same model, dimensions in millimeters. The OpenSCAD source is <a href="../Documentation/3D%20Models/Lighting/Bracket_Cheek.scad">Bracket_Cheek.scad</a> and the print file is <a href="../Documentation/3D%20Models/Lighting/Bracket_Cheek.stl">Bracket_Cheek.stl</a></p>
</div>

The foot is 32 × 24 × 3 and the upright is 24 high × 24 wide × 3. The pivot hole is Ø4.5, 12 from each side and 15 above the foot underside. A 3.6-wide slot joins centers at x = 20, y = 7 and 17, so an M3 fastener can slide for alignment. The pivot uses washers and a locking nut, all bolts stay clear of the drone envelope, and screw lengths will be set from the actual wall, washer, bar and nut stack. This is original bench geometry and not sponsor enclosure CAD. Fit will be checked with a printed model first, and metal prototype cheeks will be checked for fit, heat and vibration before they are installed in the dock.

<div align="center">
    <img width="760" alt="Dock plan and fixture side view" src="../Documentation/Electrical/Schematics/Lighting/Fig_01_Dock_Layout.png" />
    <p><strong>Figure 3:</strong> Proposed fixture placement in the 30 × 40 × 14 in dock with the drone footprint centered (up to 20 × 20 in). Camera symbols show locations and not full camera bodies or clearances. Height, aiming angle and lead exits will be set on a mock-up [1]</p>
</div>

A 40 in wall is 1,016 mm long. A straight 1,000 mm strip leaves 16 mm in total, or 8 mm per end if centered, before end caps, camera bodies or cable bends. If trimming is necessary, the strip is cut only at its marked cut positions, the leads are capped and secured, and power is recalculated from the retained active length [3].

## Buildable Schematic

The lighting circuit is built entirely from purchased modules, so there is no custom circuit board. Figure 4 is the complete schematic on one sheet. Every part carries its reference designator and value, every wire run carries its gauge, and net labels with the same name are one connection.

<div align="center">
    <img width="900" alt="Complete lighting schematic: fused 12 V feed, two fused MOSFET driver branches and LED strips, and the three-wire control harness from the Jetson" src="../Documentation/Electrical/Schematics/Lighting/Lighting_Schematic.png" />
    <p><strong>Figure 4:</strong> Complete controlled lighting schematic. Terminal names follow the board silkscreen</p>
</div>

| From | To | Wiring note |
| --- | --- | --- |
| J1.1, regulated +12 V | F1 (3 A), then F2 (2 A) to U1 V+ and F3 (2 A) to U2 V+ | Bring-up uses a current-limited lab supply. |
| U1 and U2 output | + to the matching strip +; − (Out) to the matching strip − | Strip − returns through its driver and is never wired directly to supply return, because that would bypass the switch. |
| J1.2, 0 V | U1 GND, U2 GND and J2.1 | One common return. The dock supply return and the Jetson ground are confirmed compatible before they are joined. |
| J2.2, CMD_A | U1 IN | 24 AWG. The board's 10 kΩ pull-down holds the line low when the Jetson is not driving it. |
| J2.3, CMD_B | U2 IN | 24 AWG. Same as CMD_A. |

| Component | Schematic Symbol | Datasheet Link |
| --- | --- | --- |
| Adafruit 4612 12 V COB LED strip | L1, L2 | https://cdn-shop.adafruit.com/product-files/4612/C15482-001__6500K_.pdf |
| Adafruit 5648 MOSFET driver | U1, U2 | https://learn.adafruit.com/adafruit-mosfet-driver/pinouts |
| AO3406 N-channel MOSFET (on U1, U2) | Q1 on each board | https://cdn-shop.adafruit.com/product-files/5648/5648_ds_AO3406.pdf |
| Littelfuse 0287003.PXCN 3 A blade fuse | F1 | https://www.digikey.com/en/products/detail/littelfuse-inc/0287003-PXCN/3102553 |
| Littelfuse 0287002.PXCN 2 A blade fuse | F2, F3 | https://www.digikey.com/en/products/detail/littelfuse-inc/0287002-PXCN/3102552 |

## Printed Circuit Board Layout

No custom printed circuit board is proposed for this subsystem. The circuit is two purchased driver boards, three fuses and terminal blocks inside a small electronics cover, so a PCB layout does not apply. If the team later combines the drivers, fuses and connectors on one custom board, its fabrication layout would be added to this document before release.

## Flowchart

The lighting software and the inspection service together follow the flow in Figure 5. Loss of the heartbeat or of permission aborts capture from any active stage and drives both control lines low. A safe recapture is limited to one retry of the affected view. The editable Graphviz source is [S1_Operation.dot](../Documentation/Electrical/Schematics/Lighting/S1_Operation.dot).

<div align="center">
    <img width="760" alt="Lighting state flow and paths to lights-off on heartbeat or permission loss" src="../Documentation/Electrical/Schematics/Lighting/S1_Operation.png" />
    <p><strong>Figure 5:</strong> Lighting state flow, including the paths to lights-off on heartbeat or permission loss</p>
</div>

| State | Outputs and evidence |
| --- | --- |
| Boot, idle, thermal, abort | CMD_A = CMD_B = low. A fresh thermal measurement comes before normal RGB lighting. |
| GENERAL | CMD_A = CMD_B = high, only after thermal capture and only while the heartbeat is fresh. The settling timer starts when the pins go high. |
| Stable / RGB | The service waits the measured worst-case settling time, discards buffered frames and accepts only new C1–C4 frames whose run, mode and timestamp match. A timer alone does not prove light reached the target. |
| Completion or failure | CMD_A and CMD_B go low. PASS is suppressed if mandatory evidence is missing, and failure and coverage are reported in the result. Lights do not come back on automatically after a heartbeat timeout. |

The module is [lighting_control.py](../Software/Lighting%20Control/lighting_control.py). Its test, [test_lighting_control.py](../Software/Lighting%20Control/test_lighting_control.py), runs on any computer with a stand-in for the Jetson GPIO library and passes (checked December 3, 2026): the pins start low, lights are refused without a heartbeat, stay on while heartbeats arrive, and go off 1.52 seconds after the last heartbeat. The test checks the logic only, not the Jetson's pins or the strips.

## Bill Of Materials

Below is a comprehensive list of all components that are part of this subsystem. All components are listed with their reference, manufacturer, part number, distributor, quantity, price and purchasing URL. Prices are quantity-one or project estimates in US dollars, before tax and freight. An asterisk marks a shop allowance and not a quotation. Where a part is bought direct, the manufacturer's and distributor's part numbers are the same. Supplier pages were reread on December 3, 2026 for the Adafruit 4612 and 5648 and the Littelfuse 0287003.PXCN; the remaining prices are planning values to be rechecked before ordering.

**BOM: Material Specifications**

| Ref. | Component | Total Cost (US$) | Quantity | Manufacturer | Part No. | Distributor | Distributor Part No. | URL |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| L1, L2 | Cool-white 1 m COB LED strip, 12 V | 23.90 | 2 | Adafruit (iPixel strip) | 4612 | Adafruit | 4612 | https://www.adafruit.com/product/4612 |
| U1, U2 | MOSFET driver board | 7.90 | 2 | Adafruit | 5648 | Adafruit | 5648 | https://www.adafruit.com/product/5648 |
| F1 | 3 A blade fuse | 0.44 | 1 | Littelfuse | 0287003.PXCN | DigiKey | F4193-ND | https://www.digikey.com/en/products/detail/littelfuse-inc/0287003-PXCN/3102553 |
| F2, F3 | 2 A blade fuse | 0.92 | 2 | Littelfuse | 0287002.PXCN | DigiKey | F4192-ND | https://www.digikey.com/en/products/detail/littelfuse-inc/0287002-PXCN/3102552 |
| F1–F3 | Fuse holders (3 at 6.00*) | 18.00 | 3 | Littelfuse | 0FHA0001ZXJ | DigiKey | F3347-ND | https://www.digikey.com/en/products/detail/littelfuse-commercial-vehicle-products/0FHA0001ZXJ/2004051 |
| B1 | Custom metal bracket cheeks, drawing M1 (8 at 3.00*) | 24.00 | 8 | Shop-made | per M1 | Shop | N/A | N/A |
| W1 | Stranded wire: 18 AWG feed, 20 AWG LED pairs, 24 AWG logic (lot, 12.00*) | 12.00 | 1 lot | Shop stock | N/A | Shop | N/A | N/A |
| J1, J2 | Terminal blocks and insulated terminations (lot, 9.00*) | 9.00 | 1 lot | Shop stock | N/A | Shop | N/A | N/A |
| B1 | M3/M4 fasteners, washers, locking nuts (lot, 10.00*) | 10.00 | 1 lot | Shop stock | N/A | Shop | N/A | N/A |
| N/A | Electronics cover, strip backing bars, insulated standoffs, cable relief, labels (lot, 8.00*) | 8.00 | 1 lot | Shop stock | N/A | Shop | N/A | N/A |
| | **Bench prototype planning total (pre-tax)** | **114.16** | | | | | | |

The allocated lighting budget in the team's integrated design is $111.80 to $186.80 [1]. The bench total of $114.16 assumes an existing regulated 12 V source and sits $72.64 under the top of that band. If a dedicated 12 V supply or converter is bought at the team's $25 to $45 allowance, the total becomes $139.16 to $159.16, still inside the band, which also leaves room for the planned diffuser cover. Every purchased part comes from Adafruit or DigiKey, both on the department's approved vendor list. Sales tax is not included in any figure.

## Analysis of Solution

**LED Strips**: Two opposed strips were chosen as the general lighting arrangement for the following reasons.
1.  A large three-dimensional drone is lit from both long sides, which reduces the chance that one arm shadows a required component, and the two strips cost $23.90 for the pair.
2.  A COB strip has no visible individual emitters, so it gives an even line of light without separate hot spots.
3.  A plain 12 V strip needs no constant-current driver, so a MOSFET switch is enough.
4.  Each strip runs from the same regulated 12 V source as the rest of the lighting.

A ring light on each camera sits on the viewing axis and can reflect glare straight back off glossy propellers, and a dome or indirect enclosure needs space the dock does not have and could block camera views or the landing path. Both stay as fallbacks if the strips, with a diffuser added, cannot control glare. A shallow-angle directional mode is not automatically dark-field lighting: dark-field geometry needs the light close to the part, and Edmund Optics' ring-light example places it about 50 mm away, while a wall strip in this dock is much farther [12]. The second mode is therefore called directional lighting and is kept only if images of real defect samples show a benefit (LGT-06). Color temperature alone does not determine which light reveals damage, so warm white is retained as a comparison at matched image brightness and fixed camera settings.

**Steady Light and No Dimming**: The lights run at full brightness as steady DC, with no PWM dimming. The cameras are rolling-shutter USB cameras, and PWM can produce bands across an image. Brightness is set by strip length and aiming, and any dimming added later would be checked for banding at the actual exposure settings. For comparison, Basler's industrial light bar dims by PWM at 100 kHz, so even industrial lights are checked rather than assumed to be flicker-free [13].

**Light Level and Uniformity**: The two strips are rated 1100 lm/m each on the datasheet, so together they emit 2,200 lm [4]. Spread over the 30 × 40 in (0.774 m²) floor, that is an upper bound of 2,200 / 0.774 ≈ 2,840 lux if every lumen reached the drone plane. Real losses are large, so it is assumed that 40% to 60% of the light reaches the drone plane rather than the walls and ceiling:

E ≈ (2,200 lm × 0.4 to 0.6) / 0.774 m² ≈ 1,140 to 1,710 lux

The utilization fraction is an assumption, not a measurement, and a diffuser cover added later would lower the level by its transmission loss, expected to be about 25%. Two points make the exact level less critical than it looks. First, the dock is closed, so the strips are the dominant light source and stray ambient light changes little between inspections. Second, the drone is stationary during capture, so motion blur does not limit exposure time; if the measured level is lower than estimated, the cameras can use a longer exposure at the same gain, and image noise is checked under the real lighting as the team's ISO 15739 plan requires [1]. If images are still too dark, strip length is the adjustment.

For uniformity, each strip is treated as a long line source, whose illuminance falls roughly as 1/d with distance d. The long walls are 30 in apart and the drone footprint spans 5 to 25 in from one wall. With one strip, the relative level falls from 1/5 = 0.20 at the near edge to 1/25 = 0.04 at the far edge, a minimum-to-maximum ratio of 0.20. With two opposed strips, the level is 1/d + 1/(30 − d): 0.24 at either edge and 0.133 at the center, a ratio of 0.56. Opposing strips therefore improve the worst-to-best ratio across the footprint by about 2.8 times. This is a simplified two-dimensional model that ignores mounting height, the finite 1 m strip length and the strip's beam pattern, so the real uniformity is measured with the gray target on the mock dock.

**Switching and Protection**: Each Adafruit 5648 carries 0.83 A against a 1.5 A continuous rating, leaving 0.67 A of margin, and its connector is rated 2 A continuous [5, 6]. Using the listed 70 mΩ on-resistance, the MOSFET dissipates about 0.83² × 0.07 ≈ 0.05 W per board [6]; the actual resistance at a 3.3 V gate drive may be higher, so LGT-02 is confirmed by measuring the board's temperature under load. Fuses F2 and F3 (2 A) sit above the 0.83 A branch load and below the driver's 3 A peak rating, and F1 (3 A) carries 1.67 A. The datasheet lists no strip current, so the 10 W/m figure is a datasheet value to be confirmed by measurement on the first strip [4].

**Lights-Off Behavior (LGT-07)**: The table below shows how each failure turns the lights off and how long it takes. The 1.5 second heartbeat limit and 0.1 second check period are software settings, and the systemd restart delay is a configuration value; none has been measured yet.

| Failure | How the lights go off | Time to dark |
| --- | --- | --- |
| 12 V supply lost | The strips have no power. | Immediate |
| Jetson powered off | The pins stop driving and each board's 10 kΩ pull-down turns its MOSFET off. | Immediate |
| Dock heartbeat lost or permission revoked | The module's watchdog thread drives both pins low. | At most 1.5 s + 0.1 s ≈ 1.6 s, under the 2 s limit |
| Inspection service stops normally or is told to stop | The exit and signal handlers drive both pins low. | Immediate |
| Inspection service crashes without running its handlers | systemd restarts the service, and its first action sets both pins low. | The restart delay, set to 1 s in the service configuration |
| Jetson freezes completely | The Jetson's hardware watchdog reboots it; during reset the pins stop driving and the pull-downs hold the strips off. | The watchdog timeout, not yet confirmed on the dock |

Every case except a complete freeze meets the 2 second limit by design. For a freeze, the time depends on how the dock's Jetson watchdog is configured, which is an open item. The consequence of that case is 20 W of 12 V lighting left on until the reboot, which wastes power and warms the drone before the next thermal capture but is not a hazard to people. If the sponsor needs a hardware guarantee for this case, an independent supervisor board and normally-open relay can be added in series with the 12 V feed. That option was evaluated and set aside for the prototype because it adds about $37.60 (Feather RP2040, relay FeatherWing, headers, 12 V to 5 V converter, cable and eight resistors), a second program and more wiring, to cover only the frozen-Jetson case.

**Power and Wiring**: Each strip is 10 W at 12 V, so I = 10 / 12 = 0.83 A, and two strips draw 1.67 A and 20 W, which is 56% of the 36 W a 12 V/3 A branch can supply. For an 18 AWG feed (0.02095 Ω/m), 3 m one way at 1.67 A gives R = 2 × 3 × 0.02095 = 0.126 Ω and a drop of 0.21 V, or 1.7% of 12 V. For a 20 AWG LED pair, 1.2 m one way at 0.83 A drops about 0.07 V. Both are small against the strips' 9 to 12 V operating range [3]. The lengths are assumptions and the real values come from the mock dock. The instructor asked for the full inspection load and at least 20% margin on the USB hub, so the table below places the lighting inside the whole inspection budget. These values are estimates and not simultaneous measurements [1].

| Inspection load | Low (W) | High (W) | Basis |
| --- | --- | --- | --- |
| Existing Jetson Orin NX 16 GB module | 10 | 25 | Assumed power modes; installed configuration to be confirmed |
| Four RGB cameras | 3.08 | 5.92 | 0.77–1.48 W per camera in the team budget |
| Lepton + PureThermal | 1 | 1 | Provisional combined allowance |
| Both LED strips | 20 | 20 | 2 × 1 m × 10 W/m at 12 V [3] |
| USB hub electronics and spare ports | 1 | 2 | Electronics only; all ports occupied |
| Carrier, fan and controls | 2 | 4 | Provisional |
| **Total at devices** | **37.08** | **57.92** | Excludes charging, dock actuators and other existing loads |
| **Across both dock supplies** | **43.6** | **68.1** | Device total ÷ 0.85, the efficiency assumption in the team budget |

For the USB hub, the high input is 5.92 + 2 = 7.92 W. The selected 5 V/2 A supply is rated 10 W, so keeping 20% of its rating means measured input must stay at or below 8.00 W (1.60 A at 5 V). The estimate has only 0.08 W of slack, so startup and peak capture will be measured, and the hub supply or architecture changes if it fails. The lighting draws nothing from the hub. On the assumed 12 V/5 A auxiliary feed, the strips plus the hub draw 20 + 7.92 / 0.85 = 29.32 W, or 2.44 A, leaving about 30.7 W of the 60 W before other loads and transients.

**Mounting and Fixture Fit**: The adjustable brackets allow height and aiming angle to be changed on a mock fixture without committing to a fixed enclosure design. Four joints per pair of strips, mounted outside the landing path and camera sightlines, satisfy the clearance constraint on paper, and the real clearances are measured on the mock dock. The backing bars leave room on the brackets to add a diffuser cover in a later revision if hot spots or glare appear.

**Verification Plan**: The acceptance tests follow the team's SYS-04 method [1]. A blank log for ten cycles in four views is [Exposure_Log.csv](../Documentation/Electrical/Lighting/Exposure_Log.csv).

1.  **Settling time first.** The change to GENERAL is timestamped, and a photodiode or a timestamped frame stream measures the delay until patch brightness enters and stays in the stable band; the last buffered frame is identified separately. The production wait comes from the slowest usable view plus scheduling margin, and the milliseconds, exposure and frame rate are recorded. An arbitrary programmed wait is not treated as a measured one.
2.  **Exposure repeatability.** With target, camera pose and ambient light fixed and exposure, gain and white balance locked, the lights are cycled off and on ten independent times for each view and mode; after the settled interval, one fresh frame is saved and the mean of a fixed matte gray patch is computed with the same luminance method each time. With M the average of the ten means, the test passes only if every mean lies between 0.95 M and 1.05 M. The worst deviation is reported and every reading is kept. A missing, clipped or unreadable patch invalidates the trial. This measures repeatability only, not spatial uniformity or defect detection.
3.  **Coverage.** Together with Aaron, we photograph the same near and far targets and representative surface finishes in all four views and note saturation, shadows and bands. The team's optical target is a 1.0 mm feature sampled across 5 pixels, and lighting alone does not establish defect detection [1].
4.  **Thermal interaction.** Together with Michael, we compare a cold lights-off battery-reference thermal image with one taken after repeated lighting cycles, and document any heating that changes the thermal decision.
5.  **Electrical.** On a current-limited regulated supply, each branch and then both together are verified, recording supply voltage, strip-terminal voltage and current, return continuity, driver temperature and connector heating at the maximum planned duty. A current-limited source may not trip a fuse under every fault, so fuse, conductor and connector ratings are selected against the real source's available fault current and temperature before deployment.
6.  **Lights-off.** With both strips on, the heartbeat is stopped, permission is revoked, the service is stopped, the service is killed without its handlers, and Jetson power is removed, each as a separate case, and the time from the last valid heartbeat to optical extinction is recorded for each. No unintended re-enable or PASS may occur, and each case except a frozen Jetson must be at most 2.0 seconds.

The harness stays on the bench until the team confirms the dock and carrier interfaces. Before installation, the carrier pin map and electrical levels, the ground reference, and the connector and protection ratings are also recorded, and every power row is updated with real peaks.

**Open Items**: These items are unresolved and will be closed as the parts arrive.
1.  The strip datasheet lists no current, so it will be measured on the first strip [4].
2.  Aaron, Lucas and Samuel still need to choose the two header pins, confirm they rest low or as inputs at boot, and check whether the carrier uses auto-direction level shifters.
3.  The Jetson's hardware watchdog configuration and timeout on the dock are not yet confirmed; they set the lights-off time for a complete freeze.
4.  A diffuser cover will be selected from an approved vendor, sized to the 10 mm strip, after bench tests show how much glare and hot-spotting the bare strips produce.
5.  Team 6 will ask Valinor whether the dock has a spare relay contact or enable line that could cut the lighting independently of the Jetson.

**High Level Solution**: At the system level, the lighting subsystem meets its functional, safety and interface requirements on paper with a simple, buildable design. Two opposed 12 V strips, each on its own 1.5 A-rated driver, draw 20 W against a 36 W branch. A simple estimate puts the light on the drone plane at roughly 1,140 to 1,710 lux, and opposing the strips improves uniformity across the footprint by about 2.8 times over a single strip. The Jetson controls the strips through two 3.3 V lines, the driver boards' built-in pull-downs keep the strips off whenever the Jetson is not driving, and the lighting software turns the strips off within about 1.6 seconds of heartbeat loss. The lights stay off for thermal capture and between inspections, frames are accepted only after a measured settling interval, and a missing lighting check cannot produce a PASS. The design uses purchased modules, fuses each branch, separates logic from load wiring, and costs $114.16 before a supply, inside the team's lighting budget, using only approved vendors. The measurements listed above, not the calculations, will show whether it also meets the requirements in practice, and the design will be revised with what they show.

## Acknowledgment

Anthropic's Claude, a generative AI assistant, was used during this design to help with technical writing, research, and the preparation of images, flowcharts and block diagrams [14].

## References

[1]  Team 6, "III) Midterm Design Doc," F26-Team-6 repository, commit 348ed76, 2026. [Online]. Available: https://github.com/TnTech-ECE/F26-Team-6/blob/348ed7636611308d5381183edbd71cb4879b2803/Reports/III%29%20Midterm%20Design%20Doc.md. Accessed: Dec. 3, 2026.

[2]  Tennessee Tech ECE, "Detailed Design Specifications," F26-Team-6 repository, 2026. [Online]. Available: https://github.com/TnTech-ECE/F26-Team-6/blob/conceptual-design-draft/Reports/Detailed%20Design%20Specifications.md. Accessed: Dec. 3, 2026.

[3]  Adafruit Industries, "Ultra Flexible White LED Strip, 480 LED/m, 1m (Cool White 6000K–6500K), Product ID 4612." [Online]. Available: https://www.adafruit.com/product/4612. Accessed: Dec. 3, 2026.

[4]  iPixel, "12 V COB LED strip datasheet (C15482-001, 6500K)." [Online]. Available: https://cdn-shop.adafruit.com/product-files/4612/C15482-001__6500K_.pdf. Accessed: Dec. 3, 2026.

[5]  Adafruit Industries, "Adafruit MOSFET Driver: Pinouts." [Online]. Available: https://learn.adafruit.com/adafruit-mosfet-driver/pinouts. Accessed: Dec. 3, 2026.

[6]  Adafruit Industries, "Adafruit MOSFET Driver for Motors, Solenoids, LEDs, etc, Product ID 5648." [Online]. Available: https://www.adafruit.com/product/5648. Accessed: Dec. 3, 2026.

[7]  Adafruit Industries, "Adafruit MOSFET Driver STEMMA PCB," EagleCAD design files. [Online]. Available: https://github.com/adafruit/Adafruit-MOSFET-Driver-STEMMA-PCB. Accessed: Dec. 3, 2026.


[8]  Littelfuse, "0287003.PXCN 3 A automotive blade fuse," DigiKey listing F4193-ND. [Online]. Available: https://www.digikey.com/en/products/detail/littelfuse-inc/0287003-PXCN/3102553. Accessed: Dec. 3, 2026.

[9]  NVIDIA, "Jetson.GPIO: Linux for Tegra GPIO library," GitHub repository. [Online]. Available: https://github.com/NVIDIA/jetson-gpio. Accessed: Dec. 3, 2026.

[10]  IEC, "IEC 62368-1:2023, Audio/video, information and communication technology equipment: Safety requirements." [Online]. Available: https://webstore.iec.ch/en/publication/69308. Accessed: Dec. 3, 2026.

[11]  IEC, "IEC 62471:2006, Photobiological safety of lamps and lamp systems." [Online]. Available: https://webstore.iec.ch/en/publication/7076. Accessed: Dec. 3, 2026.

[12]  Edmund Optics, "Darkfield Illumination with Ring Lights for Machine Vision." [Online]. Available: https://www.edmundoptics.com/knowledge-center/application-notes/illumination/darkfield-illumination-with-ring-lights-for-machine-vision/. Accessed: Dec. 3, 2026.

[13]  Basler AG, "Basler Camera Light Bar-100x15x." [Online]. Available: https://docs.baslerweb.com/basler-camera-light-bar-100x15x. Accessed: Dec. 3, 2026.

[14]  Anthropic's Claude, a generative AI assistant, was used during this design to help with technical writing, research, and the preparation of images, flowcharts and block diagrams.
