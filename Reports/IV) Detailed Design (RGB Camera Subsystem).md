# IV) Detailed Design: RGB Camera Subsystem

**Team 06 — Valinor Dispatch: Integrated In-Dock Drone Inspection System**  
**Subsystem Leader:** Aaron N. Thongmanivong  

**Status note:** The camera geometry, coverage, focus, still-image mode, calibration, image-quality threshold, capture timing, USB power, and mechanical fit will be reviewed and further developed throughout winter break.

---

## 1. Function of the Subsystem

The RGB camera subsystem is the main camera system used for Project D.R.A.G.O.N.N.’s visual inspection. Four cameras capture images of the docked drone, and the AI/ML software uses those images to locate required parts and assess visible conditions. The inspection system uses the camera images alongside temperature measurements from the separate thermal imager to flag possible issues. Thermal results are assessed only for regions that the thermal camera can view reliably, including the exposed upper battery housing and any supplemental motor regions with valid coverage.

The subsystem uses four cameras mounted near the dock’s upper corners. Each camera is assigned to one drone quadrant, with neighboring views overlapping near the centerlines. Each camera connects from its USB-C port to a USB-A port on the powered hub using a USB 3 data cable. The Jetson capture software communicates with the cameras through the hub and captures images one camera at a time. It sends usable images, camera IDs, capture settings, timestamps, and image-quality results to the inspection software.

The planned RGB views cover four propellers, four motors, four arms, the upper fuselage, and the exposed upper battery housing. If a required part cannot be seen or its image is unusable, the subsystem reports that check as UNVERIFIED. The inspection results support maintenance review; they do not determine whether the drone is safe to fly.

Capture begins only after the dock controller confirms that the drone is secured and authorizes the inspection.

## 2. Specifications and Constraints

These requirements describe what the RGB camera subsystem must do. Numerical targets are prototype assumptions until testing or sponsor review confirms them.

| ID | Specification or constraint | Relevance and RGB subsystem constraint |
|---|---|---|
| RGB-01 | The subsystem shall use four Arducam B0471C enclosed 16 MP Sony IMX519 USB 3.2 Gen 1 UVC cameras, mounted at the four upper enclosure corners, with one camera assigned to each aircraft quadrant and neighboring views overlapping at the centerlines [1]. | Gives each quadrant a camera view and overlap along the centerlines. The camera model, number, and corner positions define the prototype arrangement. |
| RGB-02 | The subsystem shall target at least 5 native pixels/mm in each assigned near-quadrant region through the calculated maximum effective distance of 28.77 in (730.8 mm) derived in Section 2.1. This project-defined optical estimate shall not be represented as a manufacturer guarantee or demonstrated defect-detection capability. | Sets the image-detail target and maximum estimated working distance. The installed camera views must be measured to check whether they meet this target. |
| RGB-03 | The subsystem shall capture from the four cameras sequentially and shall identify each camera through a stable device mapping rather than relying on /dev/video numbering. | Capturing one camera at a time reduces simultaneous USB traffic. Stable IDs connect each image to the correct camera and view, even if Linux device numbers change. |
| RGB-04 | The powered-hub installation shall retain at least 20% supply margin. Measured input power shall not exceed 8 W on the 10 W hub supply during peak capture. The four cameras have a published maximum draw of 1.48 W each (5.92 W total) [1]. | Keeps the measured hub input below 8 W so the 10 W supply retains the required 20% margin. |
| RGB-05 | The installed camera and cable assembly shall fit the verified dock enclosure without obstructing landing, doors, charging, ventilation, or service access, and shall not create a snag hazard within the aircraft motion envelope. | Keeps cameras and cables clear of the aircraft, moving dock parts, charging contacts, ventilation, and service areas. |
| RGB-06 | The subsystem shall limit capture to the docked aircraft inspection area and shall retain only evidence needed for maintenance and traceability under the system retention policy and access controls, consistent with ethical-value traceability practices [5]. | Limits images to the docked aircraft and retains only evidence needed for maintenance and traceability under the system’s access and retention rules. |
| RGB-07 | The team shall not claim a defect size or detection capability from pixel sampling alone. Any claimed defect class and minimum size shall be supported by representative test images that were not used to set up the inspection software, along with documented camera, focus, capture, and processing conditions. | Prevents the sampling estimate from being treated as proof of defect detection. Any detection claim needs separate test images and documented capture and processing conditions. |
| RGB-08 | The subsystem installation shall be reviewed against applicable safety practices in IEC 62368-1 for the hub supply, cabling, strain relief, and enclosure integration. The team shall not claim compliance or certification without assessing applicability and completing the required evaluation [4]. | Requires a safety review of the hub supply, cables, strain relief, and enclosure installation before the team makes any compliance claim. |
| RGB-09 | The subsystem shall use the B0471C as the prototype camera baseline with a documented camera-to-host interface. A replacement camera shall meet the coverage, focus, sampling, bandwidth, power, and host-compatibility constraints and shall be recalibrated and reverified before adoption. The existing Jetson and commercial hub architecture shall be retained where compatible; any proposed architecture substitution shall include a documented cost and compatibility comparison. | Keeps the selected prototype setup while allowing a future camera replacement through the documented interface. A replacement must pass compatibility checks, calibration, and testing before adoption. |
| RGB-10 | The subsystem shall calibrate each camera’s intrinsic parameters and lens distortion and retain the calibration data with that camera’s stable identity and configuration version. The team shall repeat calibration after a camera, lens, mount, or supported-aircraft configuration change [2]. | Associates each camera’s calibration with its identity and setup. Changes that affect the view require recalibration before use. |
| RGB-11 | The subsystem shall target completion of the sequential capture of one still image from each of the four cameras within 10 seconds of the authorized RGB capture start. The measured RGB capture duration shall be reported separately from the overall inspection duration. | Sets a measurable time target for the four-camera image capture, separate from the full system inspection time. |

### 2.1 Sampling and working-distance derivation

The project-selected sampling target is five pixels across a 1.0 mm feature, so the required sample density is `5 px / 1.0 mm = 5 px/mm`. This is a project design target, not a value prescribed by an external standard. The B0471 datasheet lists 4656 horizontal × 3496 vertical pixels, a 65° horizontal field of view, and a 51° vertical field of view [1]. The estimates below calculate sampling along both image axes.

For this estimate, assume the target is flat and faces the camera. The field width is approximated by `W = 2d tan(θ/2)` [8]. Apply the formula to each image axis: `W_H = 2d tan(65°/2)` and `W_V = 2d tan(51°/2)`. Here, `d` is the effective distance from the lens projection point. Camera angle and target shape can change the local image scale, so treat these values as planning estimates.

**1. Maximum field dimensions at the target sample density**

`Maximum horizontal field width = horizontal pixels / required pixel density`

`W_H,max = 4656 px / 5 px/mm = 931.2 mm`

`Maximum vertical field height = vertical pixels / required pixel density`

`W_V,max = 3496 px / 5 px/mm = 699.2 mm`

**2. Maximum effective distance from the horizontal and vertical FOV**

Rearrange the field-width relation for distance on each axis:

`d_H,max = W_H,max / (2 tan(65°/2))`

`d_H,max = 931.2 mm / (2 tan(32.5°)) = 730.8 mm = 28.77 in`

`d_V,max = W_V,max / (2 tan(51°/2))`

`d_V,max = 699.2 mm / (2 tan(25.5°)) = 733.0 mm = 28.86 in`

The horizontal axis is slightly more restrictive, so the estimated maximum distance that meets 5 px/mm on both axes is `min(730.8, 733.0) = 730.8 mm = 28.77 in`. The two results are close because the camera’s pixel dimensions and horizontal/vertical fields of view are closely matched. This is an estimate for this project, not a manufacturer-rated working distance or proof of defect detection. After mounting, the team shall measure the actual working distance and image detail with a target. Lens position inside the case, camera angle, and distortion can change the measured result [8].

**3. Conservative camera-to-drone-center distance and center sampling**

For the conservative planning geometry, use the project dimensions of a 30 in × 40 in enclosure, a centered 20 in × 20 in drone envelope, and a camera projection point 4 in above the drone plane. The 4 in height is the current worst-case camera-height assumption. A corner camera has horizontal offsets of 15 in and 20 in to the drone center:

`Horizontal distance = √(15² + 20²) = 25.00 in`

`Slant distance to center = √(25.00² + 4²) = 25.32 in = 643.1 mm`

At that estimated distance, the horizontal field width is `2 × 643.1 mm × tan(65°/2) ≈ 819.4 mm`, giving `4656 px / 819.4 mm ≈ 5.68 px/mm` horizontally. The vertical field height is `2 × 643.1 mm × tan(51°/2) ≈ 613.5 mm`, giving `3496 px / 613.5 mm ≈ 5.70 px/mm` vertically. The horizontal axis sets the more restrictive center estimate. The difference between this center distance and the estimated 5 px/mm limit is `28.77 − 25.32 = 3.45 in`.

These equations estimate spatial sampling only. They do not establish that a 1.0 mm crack, chip, or scratch can be detected. The installed system shall measure sampling at representative near, center, and overlap locations and evaluate effective image resolution with a suitable ISO 12233 chart method [2].

**Open dependency:** The 730.8 mm maximum-distance and 25.32 in center-distance figures above rest on the 4 in camera-height assumption and the 30 in × 40 in / 20 in × 20 in planning geometry, none of which is yet fixed in the mechanical design (Section 5). These sampling figures shall be re-derived, or confirmed unchanged, once the CAD mount positions are finalized. Until then, RGB-02 is satisfied only against the planning geometry, not the as-built geometry.

### 2.2 Focus and field-of-view constraint

**Risk — blocking:** Arducam lists programmable focus from 10 cm to infinity, but the datasheet’s default focus range is 3 m to infinity [1]. The drone will be less than 1 m from the cameras, so the team shall check the exact B0471C focus range and controls on the procured unit as a first-priority winter-break task, before finalizing camera positions or the mount drawing (Section 5). Motorized focus alone does not guarantee a sharp image. The camera assembly shall not be accepted until it can focus across its assigned regions at the installed distances. If it cannot, the team shall change the camera, lens, or camera position, which would in turn require re-deriving the Section 2.1 sampling and distance estimates.

Before finalizing the camera positions, the team shall check the listed 65° horizontal and 51° vertical fields of view on the procured B0471C. The team shall also measure the case, cable exit, and camera-to-mount connection before completing the mount drawing.

## 3. Overview of Proposed Solution

Four B0471C cameras sit near the upper corners of the enclosure and point inward and downward. Each camera covers one quadrant of the aircraft’s 20 × 20 in plan-view area. Neighboring views overlap at the centerlines so boundary areas can appear in more than one image. The team shall set the final camera positions, fixed angles, focus, and inspection areas using measurements of the dock and aircraft.

Each camera connects from its USB-C port to one of the USB-A ports on the powered USBGear USBG-BREC304 hub. The hub connects to a Jetson USB 3.2 Gen 1 port. All four hub ports are used by the RGB cameras. The PureThermal interface needs a separate Jetson USB port. If the Jetson does not have an available port, the team shall revise and document the USB layout before integration.

The capture software checks that all four cameras are connected, then requests one still image at a time through Linux V4L2. UVC means USB Video Class, the USB camera interface [12]. Before saving an image, the software checks its dimensions and sharpness and records the camera settings. A failed camera, unsupported image mode, missing view, or failed image check produces a fault or UNVERIFIED result for that view. The software shall reject old buffered images after a setting changes and flag incomplete transfers as unusable.

The B0471 datasheet lists UVC operation, YUY2 output, 4656 × 3496 image dimensions, a USB 3.2 Gen 1 interface, a USB-C connector, and a 5 V supply range of ±5%. It lists a maximum draw of 1.48 W per camera [1]. These are B0471 specifications; the team shall check the cased B0471C and the Jetson’s available still-image mode during setup.

The B0471C is the prototype baseline under RGB-09. If the winter-break focus-range check (Section 2.2) shows the B0471C cannot focus sharply at the installed sub-1 m distances, the team shall treat that as triggering RGB-09's replacement path: any substitute camera must be re-evaluated against the coverage, focus, sampling, bandwidth, power, and host-compatibility constraints in this document, and must be recalibrated and reverified under RGB-10 before adoption.

## 4. Interfaces to Other Subsystems

| Interface | Direction | Signal or data | Design detail |
|---|---|---|---|
| Dock safety/controller interface | Into inspection service | Capture authorization and secured aircraft state | Capture starts only after the dock authorizes inspection. If the safe state is lost, capture stops and the subsystem reports a fault. The RGB subsystem cannot authorize flight. |
| USB power subsystem | Into cameras and hub | Regulated 5 V camera supply and hub power | The powered hub supplies the four cameras. The team shall measure hub input power and keep the 20% margin. The dock supply, connector, polarity, and protection must be checked before installation. |
| Jetson host USB | Bidirectional | USB data between the hub and Jetson | The four RGB cameras share the hub and capture one at a time. The thermal adapter uses a separate Jetson port. |
| Jetson V4L2 capture service | Bidirectional | Device list, capture settings, still images, and device errors | Identify cameras consistently and record the image format, dimensions, and settings used. Do not rely on device-node order alone. |
| AI/ML component inspection | Outgoing from RGB subsystem | Accepted images, camera ID, view ID, capture time, settings, calibration/configuration version, and quality flags | The receiving software matches each image to its planned inspection area. An unusable image cannot support an overall PASS. |
| Evidence/result service | Outgoing from RGB subsystem | Image references and per-view status/reason codes | Keep timestamps and software/configuration versions with the evidence under the system’s retention and access rules. |

### 4.1 USB connection map

| Jetson / hub connection | Connected item | Purpose |
|---|---|---|
| Jetson host USB 3.2 Gen 1 port A | USBGear hub upstream port | Host data connection for four RGB cameras |
| Hub downstream port 1 | Camera RGB-1, upper-left quadrant | USB 3 data and camera power |
| Hub downstream port 2 | Camera RGB-2, upper-right quadrant | USB 3 data and camera power |
| Hub downstream port 3 | Camera RGB-3, lower-left quadrant | USB 3 data and camera power |
| Hub downstream port 4 | Camera RGB-4, lower-right quadrant | USB 3 data and camera power |
| Jetson host USB port B | PureThermal 3 interface | Separate thermal camera data connection; port availability must be confirmed |
| Approved isolated 5 V source or included adapter | USBGear hub power input | Supplies the powered hub; use the included adapter only where an approved AC source is available |

Use USB 3 data cables with USB-C plugs for the cameras and USB-A plugs for the hub. After positioning the cameras and hub, record cable lengths and check routing, strain relief, and bend radius. Charging-only cables do not carry the required data connection.

### 4.2 Software integration

The software connects dock authorization to camera capture, image checks, component inspection, and the final result. Each handoff carries enough information to identify the image and report whether it can be used.

| Software handoff | Data and behavior |
|---|---|
| Dock controller to inspection service | The dock sends capture authorization after it confirms that the aircraft is secured. If authorization is lost, the service stops capture and reports a fault. |
| RGB capture service to cameras | The capture service selects cameras by stable ID, applies the approved settings, and requests one still image from each camera in sequence through V4L2. |
| Capture service image check | The service checks image dimensions, transfer completion, stale-frame status, and image quality. It marks an unusable view UNVERIFIED with a reason. |
| Capture service to component inspection | The service sends accepted images with camera ID, view ID, capture time, settings, calibration/configuration version, and quality flags. The inspection software matches each image to its planned area. |
| Inspection service to evidence and result service | The service sends image references and per-view results. A missing or unusable required view remains UNVERIFIED in the inspection result. |

The camera and inspection software provide evidence and findings only. The dock controller keeps authority over flight and safety interlocks.

## 5. Mechanical Layout and 3D Model

**Status note:** The 3D integration model and zone-coverage views for this section will be developed throughout winter break and completed by the Capstone II deadlines. This section is the critical-path item for the subsystem: the Section 2.1 sampling and maximum-distance estimates and the RGB-02 specification are currently based on a planning geometry, not a finalized mount design, and the close-focus risk noted in Section 2.2 must be resolved before camera positions can be locked in. Mount finalization shall therefore wait on the B0471C focus-range check, and the Section 2.1 figures shall be re-derived once mount positions are set.

Four cameras will sit near the upper corners and point toward the centered aircraft. Their views will overlap near the centerlines. The current conservative height assumption is 4 in above the drone plane. The team will select a fixed angle for each camera and make sure its mount holds that angle. The CAD model shall check camera position and coverage before the mounts are finalized. Cameras and cables shall stay clear of the aircraft, dock doors, charging contacts, ventilation, and service access.

## 6. Buildable Electrical and Data Schematic

**Status note (December 2026):** The diagram below is a preliminary text-based wiring map, not a drawn or scaled schematic. A drawn, scaled schematic for the complete docking-station electrical integration will be developed during winter break and completed before final submission.

The RGB subsystem uses commercial cameras and a powered hub, so it does not need a custom PCB. The diagram shows the proposed USB and power connections for these parts.

```text
                  Approved 5 V supply, 2 A
                           |
                           v
Jetson host USB 3 --> USBGear USBG-BREC304 powered hub
                         |        |        |        |
                         |        |        |        +-- USB-A to USB-C data cable --> RGB-4 B0471C
                         |        |        +----------- USB-A to USB-C data cable --> RGB-3 B0471C
                         |        +-------------------- USB-A to USB-C data cable --> RGB-2 B0471C
                         +----------------------------- USB-A to USB-C data cable --> RGB-1 B0471C

Jetson separate host USB port (availability to verify) --> PureThermal 3 (thermal subsystem)

Hub input: 5 V DC, included 5 V / 2 A adapter or approved protected regulated 5 V source.
Camera input: USB 5 V via hub; B0471 datasheet states 5 V ±5%.
Ground and data return: through USB connections; do not add an independent signal-ground path.
```

## 7. Manufacturer Models

### Arducam B0471C RGB Camera [1]

![Arducam B0471C enclosed USB camera](https://raw.githubusercontent.com/TnTech-ECE/F26-Team-6/conceptual-design-draft/Reports/Research%20of%20Subsystems/B0471.png)

*Image source: [B0471.png](https://github.com/TnTech-ECE/F26-Team-6/blob/conceptual-design-draft/Reports/Research%20of%20Subsystems/B0471.png).*

### USBGear USBG-BREC304 USB Hub [6]

![USBGear USBG-BREC304 four-port hub](https://raw.githubusercontent.com/TnTech-ECE/F26-Team-6/conceptual-design-draft/Reports/Research%20of%20Subsystems/USBgearHUB.png)

*Image source: [USBgearHUB.png](https://github.com/TnTech-ECE/F26-Team-6/blob/conceptual-design-draft/Reports/Research%20of%20Subsystems/USBgearHUB.png).*

## 8. Flowchart

**Status note:** This flowchart shows the current proposed capture sequence. It will be reviewed and refined during winter break as the software integration and subsystem interfaces are completed.

```mermaid
flowchart TD
    A[Receive inspection request] --> B{Dock confirms aircraft is secured and authorizes capture?}
    B -- No --> C[Do not capture; return blocked or canceled status]
    B -- Yes --> D[Wait for the RGB capture trigger]
    D --> E[Check for the four expected cameras]
    E --> F{Are all four cameras connected?}
    F -- No --> G[Mark affected views UNVERIFIED and log the camera fault]
    F -- Yes --> H[Select the next camera by its stable ID]
    H --> I[Apply or check the approved image settings]
    I --> J[Capture one still image]
    J --> K{Are the image size and quality acceptable?}
    K -- No --> L{Can the image be retried?}
    L -- Yes --> J
    L -- No --> U[Mark the view UNVERIFIED and log the image fault]
    K -- Yes --> M[Save the image, capture time, camera ID, settings, calibration version, and quality flags]
    U --> N{More cameras?}
    M --> N
    N -- Yes --> H
    N -- No --> O[Match accepted images to planned inspection areas]
    G --> O
    O --> P[Send evidence and validity results to inspection pipeline]
    P --> Q[Inspection pipeline applies conservative PASS/WARN/FAIL/UNVERIFIED policy]
```

The team shall set the retry limit and sharpness threshold from bench captures and store both values in the software configuration.

## 9. Bill of Materials

The component prices below are placeholder estimates for the planned purchases. Distributor quotes are pending, and shipping and tax are not included.

| Ref. | Manufacturer | Part / description | Distributor | Distributor part number / URL | Qty. | Unit price | Extended price |
|---|---|---|---|---|---:|---:|---:|
| CAM-1 to CAM-4 | Arducam | B0471C enclosed 16 MP IMX519 USB 3.2 Gen 1 UVC camera | Amazon | ASIN B0CXTBXS1L; [Amazon price source](https://www.amazon.com/dp/B0CXTBXS1L) | 4 | $125.99 [1] | $503.96 |
| HUB-1 | USBGear | USBG-BREC304 four-port powered USB 3.2 Gen 1 hub, 5 V / 2 A supply [6] | Amazon | ASIN B012DZ4NJ8; [Amazon price source](https://www.amazon.com/dp/B012DZ4NJ8) | 1 | $32.99 [6] | $32.99 |
| CAB-1 to CAB-2 | UGREEN | USB 3.0 USB-A-to-USB-C data cables, 5 Gbps, 6.6 ft each (two-pack) | Amazon | ASIN B0GZ9176H4; [Amazon price source](https://www.amazon.com/dp/B0GZ9176H4) | 1 two-pack (2 cables) | $27.98 [9] | $27.98 |

**Subsystem estimated total:** $564.93 for the four cameras, USB hub, and two-pack of USB cables.

**Status note:** Component prices will be finalized during winter break. This BOM may also be updated to include relevant mounting hardware after the camera mounts and attachment requirements are defined. Mounting hardware and its cost are not included in the current total.

## 10. Design Analysis and Verification Plan

### 10.1 Coverage and sampling

The four corner cameras are intended to show the upper aircraft without using an extra-wide lens. The 5 px/mm estimate in Section 2.1 assumes a flat target facing the camera. The team shall check actual image detail with a measured grid or resolution chart placed near the parts being inspected. Measurements shall include the nearest and farthest areas in each view, the centerline overlap, and any areas hidden by propellers, landing gear, or the dock.

The planned inspection areas are the four propellers, four motors, four arms, upper fuselage, and exposed upper battery housing. The team shall compare the camera views with the actual docked aircraft before treating this coverage as complete. If an area cannot be seen or its image is unusable, mark that check UNVERIFIED and record why. Pixel sampling alone does not show that the cameras can detect cracks, chips, or other small damage; any such claim needs held-out test images.

### 10.2 Focus and image quality

The cameras must focus at short distances, which is a key design risk. For each camera, the team shall test focus at its installed working distances using a calibrated target. The team shall set and record the motorized focus if the camera and driver support it. Test the center and edges of each image because a sharp center does not guarantee sharp edges. Record the focus command, exposure, gain, white balance, image format and dimensions, sharpness result, test distance, and calibration/configuration version.

The capture software shall reject a missing, incorrectly sized, obstructed, too dark, saturated, or blurry image. Variance of the Laplacian is one candidate way to measure sharpness: the software applies the Laplacian operator to a grayscale image and calculates the variance of its output [11]. The team shall set the threshold using repeatable bench captures. This check can flag a blurry image, but it does not prove that an image is free of defects. If an image fails the quality check, the software shall retry it a limited number of times and then report a fault or UNVERIFIED. The system shall keep each accepted still image at its selected output dimensions. Any resizing or compression used for analysis shall be recorded and tested before the team makes a minimum-feature or defect-detection claim.

### 10.3 USB and power

The four cameras can draw up to 4 × 1.48 W = 5.92 W [1]. The hub supply is rated for 5 V × 2 A = 10 W [6]. Keeping the measured hub input at or below 8 W leaves the required 20% margin. This allows 2.08 W for the hub and power-conversion losses above the camera load. The team shall measure the hub input during capture; 8 W is the project’s limit, not a hub rating.

Capturing one camera at a time reduces simultaneous USB traffic, but it does not prove that the connection has enough bandwidth or that the full inspection will finish within five minutes. The team shall time the four-camera still-image sequence against the 10-second RGB target and report it separately from the full inspection time. Repeated capture cycles shall be checked for old images, USB resets, incomplete or corrupted images, and overheating. The team shall also confirm that the Jetson has a separate USB port for the PureThermal interface.

### 10.4 Verification table

The team shall use suitable ISO 12233 methods to measure image resolution and spatial-frequency response, and ISO 15739 methods to measure image noise and dynamic range under recorded test conditions [2][3]. The standards guide these tests; this work does not claim formal compliance or certification.

IEEE 1012-2024 guides how the team plans tests and records evidence for the cameras and their connections [7]. The project does not claim conformity to the standard.

| Test | Method | Pass condition |
|---|---|---|
| Camera identification | Restart and reconnect each camera. Match the camera’s physical label to its software ID. | The software identifies all four cameras consistently and reports a fault if one is missing. |
| Camera calibration storage | Calibrate each camera’s lens geometry and distortion. Save and reload the calibration by camera ID and configuration version. Repeat after changing a camera, lens, mount, or supported aircraft setup. | The system loads the correct calibration for each camera and requires a new calibration after a change that affects its view. |
| Still-image capture | Capture one still image from each camera using the selected V4L2 format and dimensions. | Each camera produces a readable still image with the selected settings, or the approved alternate is recorded. |
| Close-focus check | Place a resolution target at the nearest and farthest working distances for each camera. Adjust focus and capture images. | The required areas meet the documented sharpness threshold and 5 px/mm target where the geometry allows. |
| View coverage | Capture the aircraft in its normal docked position and compare the images with the coverage map. | Each inspection area has an assigned camera view. Mark any area that cannot be checked UNVERIFIED and record the reason. |
| Sequential USB capture | Repeatedly capture one still image from each camera in sequence. Time from capture authorization to the last accepted image. | No unexplained disconnections, stale images, or corrupted files; the four-image sequence finishes within 10 seconds. If it does not, record that the preliminary target was missed and assess the effect on full inspection time. |
| Hub power margin | Measure voltage and current at the hub input during startup and peak capture. | Measured input power stays at or below 8 W at 5 V, preserving the 20% margin on the 10 W supply. |
| Mount clearance | Check the CAD model and fit the cameras with the dock secured and not operating. Open the doors and check service access. | Cameras, mounts, and cables do not interfere with the aircraft, landing, dock movement, charging, ventilation, or service access. |

## 11. References

[1] Arducam, [*B0471 16 MP IMX519 USB 3.0 Camera Module Datasheet*](https://www.arducam.com/downloads/datasheet/B0471_16MP_IMX519_USB3.0_Camera_Datasheet.pdf), and [*B0471/B0471C product information*](https://www.arducam.com/blog/product/arducam-16mp-imx519-motorized-focus-usb-3-0-camera-module/) (identifies B0471C as the cased variant); Amazon, [B0471C listing, ASIN B0CXTBXS1L](https://www.amazon.com/dp/B0CXTBXS1L), used as the camera price source for the BOM estimate.

[2] ISO, [*ISO 12233:2024, Digital cameras — Resolution and spatial frequency responses*](https://www.iso.org/standard/88626.html); OpenCV, [*Camera Calibration and 3D Reconstruction*](https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html).

[3] ISO, [*ISO 15739:2023, Photography — Electronic still-picture imaging — Noise measurements*](https://www.iso.org/standard/82233.html).

[4] IEC, [*IEC 62368-1:2023, Audio/video, information and communication technology equipment — Safety requirements*](https://webstore.iec.ch/en/publication/69308).

[5] IEEE Standards Association, [*IEEE Std 7000-2021, Model Process for Addressing Ethical Concerns during System Design*](https://standards.ieee.org/ieee/7000/6781/).

[6] USBGear, [*4-Port USB 3.2 Gen 1 Mountable Charging and Data Hub, USBG-BREC304*](https://www.usbgear.com/usbg-brec304.html) (four USB-A downstream ports, 5 Gbps, 5 V/2 A adapter, up to 900 mA per port); Amazon, [listing, ASIN B012DZ4NJ8](https://www.amazon.com/dp/B012DZ4NJ8), used as the hub price source for the BOM estimate.

[7] IEEE Standards Association, [*IEEE Std 1012-2024, Standard for System, Software, and Hardware Verification and Validation*](https://standards.ieee.org/ieee/1012/7324/).

[8] Edmund Optics, [*Understanding Focal Length and Field of View*](https://www.edmundoptics.com/knowledge-center/application-notes/imaging/understanding-focal-length-and-field-of-view/) (first-order field-width / working-distance relationship and its limitations).

[9] UGREEN, [USB-A-to-USB-C USB 3.0 cable listing, ASIN B0GZ9176H4](https://www.amazon.com/dp/B0GZ9176H4) (two-pack; 6.6 ft per cable; USB 3.0, up to 5 Gbps); used as the cable price source for the BOM estimate.

[10] OpenAI, *Codex* (GPT-6), conversation with the author, December 4, 2026. Assistance provided for language revision and Markdown formatting of user-provided images.

[11] OpenCV, [*Laplace Operator*](https://docs.opencv.org/4.x/d5/db5/tutorial_laplace_operator.html) (OpenCV `Laplacian()` operator documentation).

[12] USB Implementers Forum, [*Video Class v1.5 Document Set*](https://www.usb.org/document-library/video-class-v15-document-set).
