# **ML Pipeline Subsystem Detailed Design**

*Project D.R.A.G.O.N.N. — F26 Team 6 | Valinor Dispatch | Lucas Taylor | December 3, 2026*

## **Function of the Subsystem**

The function of the Machine Learning (ML) Pipeline Subsystem is to process the visible and thermal data collected inside Valinor's drone docking station and convert the data into a component-level inspection report. The subsystem shall identify required drone components, determine whether the necessary inspection regions can be evaluated, and combine visible-camera findings with thermal measurements to identify conditions requiring maintenance review. The existing NVIDIA Jetson Orin NX 16 GB shall perform the inspection locally, without requiring a continuous internet connection.

The ML pipeline acts as the connection between the camera, controlled illumination, thermal imaging, and existing dock-control subsystems. It receives captured images and measurement records, performs image preprocessing, runs the trained object detector, evaluates component-specific rules, and generates a versioned JSON result. The dock controller retains responsibility for charging, mechanical interlocks, and flight operations. A successful inspection indicates only that the implemented checks passed; it does not certify the aircraft as safe for flight.

The design follows the November 20, 2026 conceptual design baseline [1] and the updated ML condensed research [2]. Where earlier subsystem research differs from that baseline, the later integrated conceptual design governs. The core implementation is component localization, validated presence/absence checks, battery surface-temperature assessment, and decision-level fusion. Learned crack, chip, scratch, and other fine-damage detection remains a stretch goal until suitable datasets and verification evidence are available.

## **Specifications and Constraints**

The following specifications apply to the ML Pipeline Subsystem. System requirement identifiers refer to the integrated conceptual design [1]. Additional software implementation settings introduced in this document are initial engineering selections, not measured performance or sponsor-approved limits. They shall be maintained in version-controlled configuration files.

| ID | Specification or constraint | Origin / rationale |
| --- | --- | --- |
| ML-01 | The subsystem shall operate locally on the existing Jetson Orin NX 16 GB, using the JetPack 6.1 / DeepStream 7.1 design environment and compatible CUDA and TensorRT versions. | SYS-05; existing compute and cost constraints [1][2][7] |
| ML-02 | The subsystem shall accept four sequential native-resolution RGB views (`4656 × 3496` target) and processed radiometric thermal records from the Lepton 3.5 / PureThermal 3. | SYS-02, SYS-03; camera and thermal interfaces [1][3][5] |
| ML-03 | Each accepted image shall be associated with its inspection ID, camera ID, timestamp, lighting mode and calibration version; stale, incomplete, blurred, obstructed or improperly exposed images shall be rejected. | SYS-04, SYS-08; VIS-01; measurement repeatability |
| ML-04 | The subsystem shall locate five component classes corresponding to 14 mandatory RGB positions. The detector shall achieve a target recall of at least 90% for each required class on held-out capture sessions. | SYS-12; VIS-03 through VIS-07 [1] |
| ML-05 | The subsystem shall preserve original-frame coordinates and native-resolution evidence. It shall not claim reliable 1.0 mm defect detection solely from the camera sampling target of 5 pixels/mm. | SYS-14, SYS-20; optical and model-resolution constraints |
| ML-06 | The detector shall use full YOLOv4 as its baseline, with TensorRT FP16 inference and an initial confidence cutoff of 0.50. YOLOv4-tiny shall be considered only if benchmarking justifies a revision. | VIS-03, FUS-05; runtime and licensing tradeoffs [1][2][8][9] |
| ML-07 | The thermal check shall require a calibrated upper-battery-housing ROI with at least 16 valid non-saturated samples. The prototype shall use +8 °C WARN and +12 °C confirmed FAIL on two independent valid readings relative to a matched healthy reference. | SYS-03; THM-05, THM-07; FUS-05 [1][5] |
| ML-08 | The subsystem shall return `PASS`, `WARN`, `FAIL` or `UNVERIFIED` at component and overall levels. Invalid or missing mandatory evidence shall prevent `PASS`; a confirmed critical failure shall retain precedence. | SYS-06, SYS-07; FUS-01 through FUS-06 |
| ML-09 | The subsystem shall acknowledge a valid inspection request within 3 seconds and target delivery of the completed report within 300 seconds. | SYS-11, SYS-15; DAT-09 |
| ML-10 | The subsystem shall require a 1 Hz dock-authorization heartbeat, abort after 2 seconds without valid authorization, and reject requests more than 10 seconds old. | SYS-01, SYS-10; DAT-08 through DAT-10 |
| ML-11 | The subsystem shall preserve JSON schema version 1.0 across compatible model and camera substitutions. It shall report software faults independently of drone conditions. | SYS-08, SYS-15; DAT-01 through DAT-06 |
| ML-12 | The subsystem shall retain inspection evidence for 30 days in a 64 GB writable allocation, with an estimated 25 MB per inspection and 20 inspections per day. Failed storage or delivery shall not be treated as successful inspection completion. | SYS-09; DAT-11, DAT-12 |
| ML-13 | The subsystem shall pass a 60-minute operation test without crashing or interfering with dock control. Under concurrent workloads, there shall be zero missed dock-control deadlines and no more than a 10% increase in controller p95 response latency. | SYS-13; INT-06; shared compute constraint |
| ML-14 | The subsystem shall be designed for the assumed 4 GB available inspection-service memory headroom; actual shared RAM, GPU utilization, power and temperature shall be measured before deployment. | Conceptual design §2.5; existing controller resource allocation |
| ML-15 | The subsystem shall demonstrate zero false `PASS` outcomes in at least 59 independent held-out seeded-fault inspections and report precision, recall, mAP, false negatives, timing and sample counts. | SYS-18, SYS-19; TST-07, TST-08 |
| ML-16 | The subsystem shall validate and authenticate incoming requests, restrict access to inspection data, and document software, model-weight and dataset licenses before sponsor handoff. NDA-protected data shall not be included in public repositories. | SYS-17; IEC 62443-4-1 secure-development guidance and professional obligations [1][14] |
| ML-17 | The subsystem shall not command motors, charging, dock movement or aircraft release. Non-PASS reports shall request maintenance review through the dock interface. | SYS-10; safety and remote-pilot accountability [1] |
| ML-18 | The baseline shall reuse the existing compute module, local storage and development resources, with no incremental mandatory hardware or software purchase allocated directly to the ML subsystem. | Socio-economic and project budget constraints [1] |

The subsystem shall use IEC 62443-4-1:2018 as guidance for secure software development, change tracking and fault handling. ISO/IEC/IEEE 29148:2018 and IEEE 1012-2024 shall guide requirements traceability and verification planning [14–16]. These are design process references; the prototype does not claim formal standards certification.

## **Overview of Proposed Solution**

The proposed solution consists of a modular Python/C++ inspection service running on the Jetson Orin NX. OpenCV shall perform camera calibration and image-quality checks, GStreamer and NVIDIA DeepStream shall manage the detector's frame and metadata pipeline, and TensorRT shall accelerate inference on the Jetson GPU. YOLOv4 shall be trained using the AlexeyAB/Darknet model workflow and deployed through a compatible DeepStream custom model builder and output parser [6–10]. A separate rule-based software stage shall combine RGB and thermal findings rather than attempting to train a single network to interpret both sensors.

```mermaid
flowchart TD
    Dock[Existing dock controller / adapter] -->|Authorization and inspection request| M[Inspection manager]
    M -->|OFF / GENERAL / capture requests| L[Lighting and acquisition coordination]
    L --> T[Lepton 3.5 / PureThermal 3]
    L --> R[Four sequential B0471C RGB views]
    R --> Q[OpenCV quality checks and calibration]
    Q --> D[DeepStream / TensorRT FP16 / YOLOv4]
    D --> P[Named component mapping and presence rules]
    T --> H[Calibrated thermal ROI adapter]
    H --> F[Decision-level fusion]
    P --> F
    F --> J[JSON report builder]
    J --> S[(Local evidence and SQLite manifest)]
    S -->|Committed inspection record| O[Local HTTP result endpoint]
    O --> Dock
    M -. Authorization watchdog .-> L
```

<p align="center"><b>Figure 1:</b> <i>ML pipeline architecture and subsystem data flow.</i></p>

### **Processing Hardware and Software Environment**

The Jetson Orin NX 16 GB was selected because the dock already contains this module and it supports accelerated neural-network inference [2][6]. The module has an eight-core Arm CPU, 1,024 CUDA cores, 32 Tensor Cores and 16 GB of shared system/GPU memory. The inspection service shall run independently of Valinor's existing control software. The team shall not modify or reflash the sponsor's installed operating system without authorization.

<p align="center">
  <img src="Research%20of%20Subsystems/Jetson_Orin_NX.jpg" width="500" alt="NVIDIA Jetson Orin NX module" />
</p>

<p align="center"><b>Figure 2:</b> <i>NVIDIA Jetson Orin NX 16 GB module. Source: NVIDIA [6].</i></p>

| Software / tool | Selected purpose | Deployment location |
| --- | --- | --- |
| JetPack 6.1 | Linux, CUDA and TensorRT-compatible platform baseline | Existing Jetson; actual versions to be inventoried |
| DeepStream 7.1 / GStreamer | Frame transport, GPU inference pipeline and detection metadata | Jetson |
| TensorRT | FP16 engine generation and inference | Jetson |
| AlexeyAB/Darknet / YOLOv4 | Component detector configuration and training | Development computer; exported model deployed on Jetson |
| DeepStream-Yolo | Candidate custom engine builder and YOLO output parser | Jetson; compatible commit pinned after testing |
| OpenCV / NumPy | Calibration, quality gates, coordinate mapping and array operations | Jetson and development computer |
| CVAT | Bounding-box annotation and YOLO dataset export | Authorized development environment |
| Python standard library / SQLite | Orchestration, local HTTP/JSON adapter, evidence manifest and logs | Jetson |

<p align="center"><b>Table 1:</b> <i>Selected software components.</i></p>

NVIDIA documents DeepStream 7.1 installation with JetPack 6.1 [7]. The DeepStream-Yolo repository documents YOLOv4 Darknet configuration/weight integration and support for DeepStream 7.1 [10]. This does not establish that the client's installed environment is identical or that the custom parser has already been tested. Exact package versions, parser revision, engine checksum and calibration version shall be recorded in the release manifest. A mismatch shall block inspection until a compatible environment is approved.

### **RGB Image Acquisition and Preprocessing**

The four Arducam B0471C cameras shall connect through the selected powered USBGear hub. The camera subsystem owns the UVC/V4L2 device configuration, focus and native image capture. The ML subsystem consumes one accepted image from each assigned quadrant, rather than opening competing streams or continuously processing video while idle [1][3].

The acquisition sequence shall begin only when the drone is stationary and dock authorization is valid. Thermal capture occurs with visible lighting off. The lighting subsystem then enters its `GENERAL` mode, confirms stabilization, and allows sequential RGB acquisition [4][5]. Stale buffered frames shall be discarded after any illumination or exposure change. The lights shall be switched off after capture and on all cancellation/fault paths.

Each RGB frame shall pass the following checks before being used by the detector:

1. Confirm the frame belongs to the current inspection, correct camera, stable lighting mode and expected native dimensions.
2. Reject incomplete buffers, stale timestamps, disconnected devices or invalid camera/calibration configurations.
3. Evaluate sharpness, exposure, saturation and visibility of the relevant inspection region. The camera subsystem's calibrated settings and reference regions shall be used rather than assuming every frame with a detected edge is acceptable.
4. Apply the documented lens-distortion correction using the camera's intrinsic parameters and distortion coefficients. Preserve the original image and the transformation required to map detections to original pixels [11].
5. Pass the corrected image to model-specific preprocessing. If the frame-quality check fails, permit one authorized recapture of that camera; a second failure marks affected regions unverified unless another validated view supplies the mandatory evidence.

Blur detection shall use the Variance of the Laplacian, calculated on grayscale inspection regions:

$$
Q_{\mathrm{blur}}=\frac{1}{N}\sum_{i=1}^{N}(L_i-\overline{L})^2
$$

where $L_i$ is the Laplacian response of pixel $i$ and $N$ is the number of pixels in the evaluated region. A low response can indicate loss of sharpness. The acceptance threshold shall be established separately for each camera/region using focused and deliberately defocused calibration captures, not an arbitrary universal threshold. Similarly, brightness and clipping limits shall be fitted to the validated lighting and camera settings. A configuration without validated quality thresholds shall not produce an operational `PASS`.

### **Object Detection and Component Identification**

YOLOv4 is a one-stage object detector that predicts classes, bounding boxes and confidence scores from an input image [8]. Its output shall be used to locate drone components rather than to assume that a detected component is undamaged. Figure 3 illustrates the YOLOv4 backbone, neck and detection heads. The input dimensions in the published illustration are illustrative; the project-specific input dimensions are specified below.

<p align="center">
  <img src="Research%20of%20Subsystems/YOLOv4_Architecture.png" width="850" alt="YOLOv4 network architecture" />
</p>

<p align="center"><b>Figure 3:</b> <i>Published YOLOv4 network architecture. Source: Zhang et al. [20], Fig. 1; illustrative architecture, not the project-specific network configuration.</i></p>

The initial model shall use five classes, with the following stable class index order for training and deployment:

| Class ID | Class name | Required positions | Mandatory modalities | Critical absence |
| --- | --- | --- | --- | --- |
| 0 | `propeller` | `front_left_propeller`, `front_right_propeller`, `rear_left_propeller`, `rear_right_propeller` | RGB | Yes |
| 1 | `motor` | `front_left_motor`, `front_right_motor`, `rear_left_motor`, `rear_right_motor` | RGB | Yes |
| 2 | `arm` | `front_left_arm`, `front_right_arm`, `rear_left_arm`, `rear_right_arm` | RGB | Yes |
| 3 | `upper_fuselage` | `upper_fuselage` | RGB | Not classified critical by baseline |
| 4 | `battery_housing` | `upper_battery_housing` | RGB and thermal | Thermal critical rule applies |

<p align="center"><b>Table 2:</b> <i>Mandatory detection classes and component mapping.</i></p>

The initial network input shall be `608 × 608 × 3` RGB with aspect-ratio-preserving letterboxing, batch size 1, FP16 precision, an initial confidence threshold of 0.50 and class-wise non-maximum suppression (NMS) IoU threshold of 0.45. Input size and NMS threshold are proposed implementation settings introduced here and shall be tuned using validation sessions before the configuration is frozen. The input normalization shall be applied once, in the model input stage, according to the trained model configuration (initially pixel values scaled by `1/255`). No additional normalization shall be performed if the inference plugin already applies it.

For the five-class YOLOv4 configuration, each of the three detection heads shall use `classes=5` and, for the standard three anchors per head, the preceding convolutional layer shall use:

$$
\mathrm{filters}=3(5+5)=30
$$

The model shall be trained using the matching class list and anchor configuration. A compatible DeepStream custom parser shall decode the detector outputs and perform the configured suppression exactly once. The initial processing chain shall be implemented using the following logical GStreamer pipeline, with configuration-dependent caps and memory conversion tested on the Jetson:

```text
appsrc (one accepted, calibrated RGB frame)
  -> queue (bounded)
  -> nvvideoconvert / negotiated NVMM video caps
  -> nvstreammux (batch-size=1; frame identity retained)
  -> nvinfer (YOLOv4 TensorRT FP16; custom parser)
  -> metadata pad probe
  -> fakesink (headless)
```

This is the build architecture, not a tested shell command. Camera acquisition remains separate from inference so recorded images can also be injected for regression testing. The application shall keep at most one active inference job, use bounded buffers, and retain a mapping between frame IDs, calibration records and detection metadata. The engine shall be generated on the compatible target runtime, verified against reference Darknet outputs, and loaded before accepting inspection requests. TensorRT engine generation shall not occur during an inspection [7][10].

### **Model Resolution and Coordinate Transformation**

For a corrected image with dimensions $W$ and $H$, a square letterboxed model input of side $S$ uses the following nominal scale and padding:

$$
s=\min\left(\frac{S}{W},\frac{S}{H}\right),\qquad p_x=\frac{S-sW}{2},\qquad p_y=\frac{S-sH}{2}
$$

The coordinates of a model-space point $(u,v)$ map back to corrected-frame coordinates as follows:

$$
x=\frac{u-p_x}{s},\qquad y=\frac{v-p_y}{s}
$$

The implementation shall use the actual integer resize dimensions and padding offsets, clip valid boxes to the source image, and account for any plugin output already transformed into frame coordinates. The inverse calibration map shall then identify the corresponding region in the original image. Coordinate transformations shall be verified using known test boxes, including edge and corner locations. Since distortion correction can produce curved boundaries, original-image regions shall use mapped boundaries or enclosing boxes rather than assuming the transform is globally linear.

At a native frame width of 4656 pixels and a model width of 608 pixels, the full-frame scale is approximately 0.131. The conceptual design's five native pixels across a 1.0 mm feature would become approximately 0.65 model-input pixels. Therefore, the full-frame component detector is not sufficient by itself for a fine-defect claim. The original frame and native-resolution crops shall remain available for review and any future validated anomaly-detection stage.

### **Component Position Mapping and Visible Condition Rules**

Each of the 14 required component IDs shall have a camera coverage map containing expected component regions, permitted docking-position tolerance and applicable backup views. These regions shall be populated from the actual airframe and calibrated mounting arrangement rather than guessed from detector classes. The front/rear and left/right labels shall be defined relative to the aircraft orientation. Each camera shall have a stable identifier tied to its physical quadrant.

For each frame, a detection shall be matched only to a candidate position of the correct class. Matching shall use the bounding-box overlap or center location relative to the calibrated region and a one-to-one assignment within the view. Overlapping camera views shall be combined by named component ID, not counted as extra components. The position tolerance, expected size range and matching threshold shall be recorded from healthy reference captures and validated with landing offsets. Ambiguous matches shall be marked unverified rather than assigned arbitrarily.

A missing detection is not sufficient evidence of a missing part. The expected region must be within the calibrated field of view, adequately exposed and in focus, free from obstruction, and within the validated docking-position envelope. A validated absence rule shall then determine whether the region provides affirmative evidence of a missing part, using a reference or additional view where available. If the evidence cannot distinguish detector failure from physical absence, the result shall be `UNVERIFIED`. Confirmed absence of a propeller, motor or arm shall return `FAIL`; a suspicious unconfirmed condition with otherwise valid mandatory checks shall return `WARN`. Confirmed noncritical abnormalities shall be reported according to the validated warning rules.

Figure 4 illustrates bounding-box annotations around visibly damaged propeller regions in an external inspection example. It is included to demonstrate the representation of localized visual defects, not to imply that the project detector has been trained or validated to detect cracks or chips. Fine-damage detection remains a stretch goal.

<p align="center">
  <img src="Research%20of%20Subsystems/Drone_Component_Detection.png" width="720" alt="Annotated damaged propeller regions" />
</p>

<p align="center"><b>Figure 4:</b> <i>External example of bounding-box annotations on damaged propellers. Supplied image; attributed to the Roboflow DRONE INSPECTION dataset [21], subject to confirmation of the original image source. Not a Project D.R.A.G.O.N.N. inference result.</i></p>

## **Interface with Other Subsystems**

The ML subsystem shall use documented software adapters to isolate device-specific acquisition from the detector and fusion modules. The hardware wiring, mounting and power distribution remain part of their respective subsystem designs.

| Interface | Direction | Communication method | Data transferred |
| --- | --- | --- | --- |
| RGB acquisition | Camera subsystem → ML | In-process frame adapter / OpenCV image array; underlying USB UVC/V4L2 | `inspection_id`, `camera_id`, `frame_id`, capture timestamp, dimensions, BGR/RGB pixels, lighting mode, quality flags, calibration version |
| Controlled lighting | ML inspection manager ↔ lighting adapter | Local software commands; lighting subsystem controls compatible switching hardware | `OFF`, `GENERAL`, ready/stable, error status; shutdown request |
| Thermal measurement | Thermal subsystem → ML | In-process typed measurement record; underlying PureThermal USB adapter | Component/ROI ID, capture timestamp, median/max °C, reference-relative delta °C, reference ID, valid sample count, radiometric validity, reason codes, evidence handle |
| Dock controller | Dock adapter ↔ ML | Authenticated HTTP/JSON on `127.0.0.1:8765` | Request ID, drone ID, authorization, heartbeat, result/status, schema version |
| Storage | ML → local filesystem / SQLite | Restricted local filesystem and SQLite transactions | JSON results, native-resolution compressed images, thermal records, versioned metadata, timing and fault logs |
| Existing compute / power | Platform → ML | Installed Linux runtime and platform telemetry | CPU/GPU utilization, RAM, temperature, power mode and resource fault status |

<p align="center"><b>Table 3:</b> <i>ML subsystem interfaces and transferred data.</i></p>

### **RGB and Thermal Fusion**

The FLIR Lepton 3.5 thermal sensor provides lower-resolution imagery (`160 × 120`) than the visible cameras. Early or intermediate fusion would require a validated cross-sensor spatial registration and a trained multimodal model. The selected late-fusion architecture instead associates calibrated measurements with named physical components, avoiding the need for equal pixel dimensions [1][2][5]. It still requires geometric verification that the thermal ROI belongs to the battery housing and that both modalities describe the same inspection and operating condition.

The thermal adapter shall preserve the raw measurement record, convert temperature units only after radiometric calibration, and supply the median and maximum temperature of the mandatory upper-battery ROI. The initial decision statistic proposed in this detailed design is the median ROI temperature minus the matched healthy-reference median; maximum temperature is retained as diagnostic evidence. A validated alternative statistic requires a rule revision. The reference shall correspond to a comparable non-charging, post-flight condition and elapsed time since landing/motor shutdown. The ML layer shall reject absent, stale, uncalibrated, obstructed or saturated mandatory records and any ROI with fewer than 16 valid samples.

| Thermal finding | Decision |
| --- | --- |
| Valid calibrated measurement below +8 °C relative to reference | `PASS` for the thermal check only |
| Valid delta at least +8 °C but below +12 °C | `WARN` |
| Valid delta at least +12 °C on first reading | `WARN` pending confirmation; request one additional independent valid reading within the authorized thermal phase |
| Two independent valid readings each at least +12 °C | Confirmed `FAIL` |
| Missing/invalid mandatory reading, invalid required confirmation or no matched reference | `UNVERIFIED`; preserve any previously observed warning evidence |

<p align="center"><b>Table 4:</b> <i>Prototype thermal decision rules (not manufacturer safety limits).</i></p>

If the second valid reading does not confirm the +12 °C threshold, the original abnormal reading shall be retained and the thermal result shall remain `WARN` for review. The thermal subsystem shall define and verify the separation and independence of confirmation samples. The baseline does not infer internal battery-cell temperature or use visible lighting during these thermal measurements.

### **Decision Logic**

The fusion module shall evaluate each component using its mandatory-modality checklist. Optional thermal observations of motors or other components shall not substitute for the required battery-housing record. The same precedence shall be applied to aggregate component statuses for the overall result.

| Priority | Condition | Output | Example reason / action |
| --- | --- | --- | --- |
| 1 | Confirmed critical condition | `FAIL` | `MISSING_REQUIRED_COMPONENT` or `THERMAL_REFERENCE_DELTA`; maintenance review |
| 2 | Mandatory evidence missing, invalid or ambiguous; no confirmed critical failure | `UNVERIFIED` | `NOT_INSPECTED`, `INVALID_FRAME`, `THERMAL_INVALID`; rescan or review |
| 3 | All mandatory checks valid; suspicious but unconfirmed or noncritical abnormality | `WARN` | `THERMAL_REFERENCE_DELTA`, `VISUAL_ABNORMALITY`; maintenance review |
| 4 | All mandatory checks valid and no warning/failure rule triggered | `PASS` | No flagged condition within implemented checks |

<p align="center"><b>Table 5:</b> <i>Component and overall status precedence.</i></p>

```python
# Reference decision logic; the evidence adapters determine whether
# findings satisfy the validated rules before this function is called.
def fuse_component(critical_failure, mandatory_valid, warning):
    if critical_failure:
        return "FAIL"
    if not mandatory_valid:
        return "UNVERIFIED"
    if warning:
        return "WARN"
    return "PASS"


def overall_status(statuses, expected_count=14):
    if "FAIL" in statuses:
        return "FAIL"
    if len(statuses) != expected_count or "UNVERIFIED" in statuses:
        return "UNVERIFIED"
    if any(s not in {"PASS", "WARN"} for s in statuses):
        return "UNVERIFIED"
    return "WARN" if "WARN" in statuses else "PASS"
```

The implemented aggregator shall additionally enforce the exact 14 unique component IDs and preserve all reason and quality flags, even where `FAIL` takes priority. Dock authorization or storage faults shall prevent a completed `PASS`; an already established critical failure shall not be erased. The inspection manager shall separately record whether the report was interrupted, saved and delivered. Confidence scores represent model output, not the probability that a drone is safe.

### **Dock Communication and Reporting**

The inspection service shall provide the conceptual design's three local endpoints [1]. The sponsor-side caller is an integration assumption and shall be exercised using a team-owned mock dock adapter until Valinor supplies an approved interface implementation. No proprietary dock source code or design files are required to develop the ML service.

| Method / endpoint | Function | Behavior |
| --- | --- | --- |
| `POST /v1/inspections` | Start inspection | Validate schema `1.0`, unique `request_id`, `drone_id`, timestamp, mandatory check set and `safe_to_inspect`; acknowledge within 3 s |
| `POST /v1/inspection-authorization` | Maintain current permission | Accept authenticated heartbeat at 1 Hz with request ID, current dock state, authorization and monotonic sequence; abort at 2 s loss or immediate withdrawal |
| `GET /v1/inspections/{request_id}` | Retrieve phase or final result | Caller polls at 1 Hz; return the existing record for the same request; complete result within 300 s |

The server shall bind only to the loopback address. As an initial authentication implementation, a locally provisioned bearer credential shall be stored in a restricted configuration file outside the source repository; both the service and mock adapter shall use the approved credential. Request timestamps shall use UTC, while watchdog and elapsed-time calculations shall use a monotonic clock. Malformed, unauthenticated, stale or conflicting duplicate requests shall be rejected. Exact duplicate requests shall return the existing inspection ID without repeating the inspection. Only one inspection shall run at a time; another distinct valid request while busy shall receive a bounded busy response. Response codes and request/status envelopes are adapter implementation selections to be regression-tested with the dock interface owner.

A supervisor separate from blocking inference and capture operations shall monitor authorization and the inspection deadline. A cancellation shall stop new acquisition, request lighting shutdown, invalidate pending results, and record `DOCK_STATE_LOST` or the applicable fault. The lighting subsystem's independent fail-off mechanism remains necessary if the software process fails.

The completed result shall follow the field names, types and units in conceptual design §3.5. The following table describes the same external schema without redefining it; the full 14-component JSON example in that document is the reference fixture for regression tests.

| Field | Type / meaning |
| --- | --- |
| `schema_version` | String, `1.0` |
| `request_id`, `inspection_id`, `drone_id` | Strings identifying request, run and asset |
| `timestamp_utc` | UTC timestamp string |
| `overall_status` | String: `PASS`, `WARN`, `FAIL`, `UNVERIFIED` |
| `components` | Array of 14 component records with `component_id`, `status`, `modalities_checked`, `reasons`; `thermal_reference_delta_c` for the applicable valid thermal finding as defined by the contract |
| `quality` | Object with `rgb`, `thermal`, `dock_authorization` |
| `performance` | Object containing `total_inspection_ms` |
| `versions` | Object containing `detector`, `calibration`, `rules` |
| `evidence` | Array of relative evidence handles |

Detailed inference times, native boxes, confidence scores, sensor timestamps, sample counts and diagnostic faults shall be recorded in the internal evidence manifest so the external schema need not change. Non-PASS reports shall request maintenance review through the adapter. Changes to the required external fields shall follow the major-version rule in SYS-15 rather than being silently introduced.

### **Data Storage and Model Management**

The service shall store evidence in an inspection-specific directory, with a restricted SQLite manifest that associates the inspection ID with images, thermal records, model and rule versions, component findings and system faults. A proposed directory layout is shown below.

```text
inspection_service/
  config/           # Camera/ROI mapping, quality and decision settings
  models/           # Versioned cfg, weights, labels, engine and manifest
  src/              # Adapters, preprocessing, inference, fusion, service
  tests/            # Unit tests, mock-dock and replay regression fixtures
  evidence/         # Runtime-only, restricted, excluded from Git
    manifest.sqlite
    inspection-00042/
      result.json
      rgb_4_quadrants.zip
      thermal_battery.bin
      diagnostics.json
```

Evidence shall be written to temporary files, checked for successful completion and moved into their final locations before the manifest transaction is committed. The JSON result becomes eligible for successful delivery only after evidence storage succeeds and the final state is rechecked. Storage failure shall produce `STORAGE_UNAVAILABLE`, not an unqualified `PASS`. The service shall retain an explicit error response where possible even if the local disk is unavailable. A lost delivery acknowledgment shall be logged separately, and the same report shall remain retrievable using the original request ID. The dock must not treat a missing result as permission to launch.

The 30-day retention policy shall apply to operational evidence, while engineering datasets and test records shall be kept separately under the agreed access and retention policy. The system shall not automatically upload sponsor images to external services. A release manifest shall record model weights and engine hashes, parser and software revisions, class order, calibration and rules versions, and the associated evaluation report. A replacement model shall be staged and verified before activation; the last validated release shall be retained for rollback.

## **Flowchart**

The main inspection function shall remain idle until an authenticated and authorized request is received. The following flowchart shows the operational decision-making sequence. A separate watchdog monitors permission and timeout during every active step.

```mermaid
flowchart TD
    A[Initialize and self-test] --> B{Runtime and configuration valid?}
    B -- No --> X[Report unavailable / no PASS]
    B -- Yes --> C[Idle: await dock request]
    C --> D{Request valid and safe state?}
    D -- No --> E[Reject request]
    E --> C
    D -- Yes --> F[Acknowledge and start deadline / watchdog]
    F --> G[Lights OFF: capture thermal ROI]
    G --> H[Validate thermal data and confirm high reading if needed]
    H --> I[GENERAL lighting: wait for stable mode]
    I --> J[Acquire next RGB camera]
    J --> K{Frame quality valid?}
    K -- No --> L{One recapture available?}
    L -- Yes --> J
    L -- No --> M[Mark affected view invalid]
    K -- Yes --> N[Retain accepted frame]
    M --> O{All four views attempted?}
    N --> O
    O -- No --> J
    O -- Yes --> P[Lights OFF; preprocess and run YOLOv4]
    P --> Q[Map detections to required component IDs]
    Q --> R[Apply visual rules and fuse thermal findings]
    R --> S{Confirmed critical failure?}
    S -- Yes --> T[FAIL]
    S -- No --> U{All mandatory checks valid?}
    U -- No --> V[UNVERIFIED]
    U -- Yes --> W{Warning rule triggered?}
    W -- Yes --> Y[WARN]
    W -- No --> Z[PASS for tested checks]
    T --> AA[Save evidence and versioned JSON]
    V --> AA
    Y --> AA
    Z --> AA
    AA --> AB{Storage and final state valid?}
    AB -- No --> AC[Report fault; suppress completed PASS]
    AB -- Yes --> AD[Publish result for dock polling]
    AC --> C
    AD --> C
    F -. Authorization lost or deadline exceeded at any active stage .-> AE[Cancel acquisition; lights OFF; record fault]
    AE --> AC
```

<p align="center"><b>Figure 5:</b> <i>Operational flowchart of the ML pipeline.</i></p>

No custom mechanical component, PCB or electrical schematic is required specifically for the ML software subsystem. Camera/thermal mounting and electrical connections shall be documented in the corresponding hardware subsystem designs.

## **Bill of Materials**

The ML subsystem primarily consists of software running on equipment already included in the overall project BOM. The following table accounts for its direct requirements without counting the camera, lighting, hub or thermal equipment a second time. Costs follow the adopted conceptual budget, rather than new vendor quotations [1].

| Component | Manufacturer / maintainer | Part number / version | Distributor / source ID | Qty | Unit price | Line total | Source |
| --- | --- | --- | --- | ---: | ---: | ---: | --- |
| Donated Jetson Orin NX 16 GB | NVIDIA | Orin NX 16 GB; installed module SKU to inventory | Sponsor-provided asset | 1 | $0 incremental | $0 | [NVIDIA](https://www.nvidia.com/en-us/autonomous-machines/embedded-systems/) |
| Existing local evidence allocation | Valinor / installed storage vendor | 64 GB writable allocation; actual drive SKU to inventory | Sponsor-provided storage | 1 | $0 incremental | $0 | Existing asset [1] |
| Development/training computer | Existing team equipment | Existing GPU-capable computer | Team-provided | 1 | $0 incremental | $0 | Existing asset [1] |
| JetPack / DeepStream / TensorRT | NVIDIA | JetPack 6.1 / DeepStream 7.1 / compatible TensorRT | NVIDIA SDK | 1 stack | $0 new purchase | $0 | [NVIDIA](https://docs.nvidia.com/metropolis/deepstream/7.1/text/DS_Installation.html) |
| YOLOv4 / Darknet | AlexeyAB and contributors | YOLOv4; validated commit | GitHub `AlexeyAB/darknet` | 1 | $0 | $0 | [Repository](https://github.com/AlexeyAB/darknet) |
| DeepStream-Yolo integration | marcoslucianops and contributors | Compatible revision | GitHub `marcoslucianops/DeepStream-Yolo` | 1 | $0 | $0 | [Repository](https://github.com/marcoslucianops/DeepStream-Yolo) |
| OpenCV, GStreamer, NumPy, Python and SQLite | Respective maintainers | Runtime-compatible versions | Project repositories / installed packages | 1 set | $0 | $0 | [OpenCV](https://opencv.org/), [GStreamer](https://gstreamer.freedesktop.org/), [NumPy](https://numpy.org/), [Python](https://www.python.org/), [SQLite](https://www.sqlite.org/) |
| CVAT annotation software | CVAT maintainers | Self-hosted/local authorized deployment | CVAT project | 1 | $0 new purchase | $0 | [CVAT](https://github.com/cvat-ai/cvat) |
| **Mandatory incremental total** | | | | | | **$0** | |

<p align="center"><b>Table 6:</b> <i>ML subsystem bill of materials.</i></p>

The conceptual design allows $25–$60 for optional storage expansion if the existing 64 GB allocation is unavailable. No particular storage device is selected because the actual Jetson carrier and available storage interface must first be inventoried. Cloud GPU rental, paid annotation services and a dedicated compute board are not included in the baseline. A failed resource or storage verification shall trigger a revised BOM and team approval. Software availability at no purchase cost does not remove the requirement to review licensing and redistribution terms.

## **Analysis**

### **Selection of the ML Architecture**

The selected architecture is intended to provide a practical first implementation while keeping changes to the existing dock small. The following comparison summarizes the relevant alternatives from the conceptual design and research [1][2].

| Design choice | Advantage | Limitation | Decision |
| --- | --- | --- | --- |
| Full YOLOv4 + DeepStream/TensorRT | Established component detector; accelerated local inference; separate model and capture interfaces | Requires custom engine/parser validation and actual resource benchmarking | Selected baseline |
| YOLOv4-tiny | Potentially lower inference time and memory usage | Potential reduction in small-component recall | Conditional fallback only |
| OpenCV-only processing | Simple camera integration and image-quality testing | Greater application work for accelerated inference and metadata management | Used for preprocessing, not primary inference runtime |
| Pixel/feature-level RGB-T fusion | May learn relationships between modalities | Registration and labeled multimodal dataset requirements | Not selected for initial design |
| Decision-level RGB-T fusion | Independent modality validation and explainable reason codes | Relies on valid physical component mapping and reference measurements | Selected |
| PatchCore/PaDiM anomaly detection | May identify deviations from healthy component appearances | Requires representative healthy data, native-resolution crops, calibration and separate validation | Stretch goal only [17] |

The full YOLOv4 model shall be evaluated first. The team shall compare FP16 outputs against the reference model, then measure actual inference and system timings. Neither advertised Jetson throughput nor published YOLO benchmark accuracy demonstrates performance on the project airframe. An alternate detector or precision shall be adopted only after demonstrating compatibility and meeting the same held-out acceptance requirements.

### **Processing Time and Memory Analysis**

The overall conceptual design requires the full inspection to complete within 300 seconds. The following is an initial allocation of the deadline, introduced for detailed-design scheduling. It is not a measured latency breakdown.

| Stage | Proposed maximum allocation |
| --- | ---: |
| Request validation and acknowledgment | 3 s |
| Thermal acquisition, validity and any required confirmation | 40 s |
| Lighting stabilization and four sequential RGB acquisitions, including permitted recaptures | 60 s |
| RGB quality processing, calibration and detector inference | 70 s |
| Component mapping, fusion and report assembly | 20 s |
| Evidence storage and result availability / delivery | 30 s |
| **Allocated time** | **223 s** |
| **Remaining integration and timing margin** | **77 s** |
| **Total deadline** | **300 s** |

<p align="center"><b>Table 7:</b> <i>Proposed end-to-end timing allocation.</i></p>

The 77-second margin is not permission to exceed the authorization-loss timeout. The watchdog shall remain active throughout all stages. Actual dock-to-result timing shall be measured using the monotonic clock, with independent stage times, maxima and percentiles recorded. The application shall stop work early enough to publish a bounded timeout/fault response rather than running indefinitely.

A single native YUY2 image requires approximately:

$$
4656\times3496\times2=32{,}554{,}752\ \mathrm{bytes}\approx32.6\ \mathrm{MB}
$$

A decoded three-channel 8-bit RGB image requires approximately 48.8 MB. Retaining four decoded images would require approximately 195.3 MB, before corrected image copies, model buffers and framework allocations. A `608 × 608 × 3` FP16 model tensor occupies approximately 2.22 MB (not including activation or engine memory). These calculations show why bounded buffers and one-at-a-time processing are preferable to unbounded parallel acquisition, but do not prove the entire application fits within its assumed 4 GB memory headroom. The team shall measure actual peak shared RAM, GPU memory allocations and process usage with `tegrastats` and Linux process metrics [18], including the existing dock workload. The device's 16 GB of memory is shared, not 16 GB of dedicated GPU VRAM.

### **Storage Analysis**

The conceptual design allocates 64 GB to inspection evidence. At the baseline 20 inspections per day, 25 MB of retained evidence per inspection and 30 days of retention:

$$
S=20\times25\times30=15{,}000\ \mathrm{MB}=15\ \mathrm{GB}
$$

The planning allocation leaves 49 GB beyond the nominal retained evidence. The uncompressed YUY2 frames alone would exceed the 25 MB per-run budget, so the service shall save compressed full-resolution RGB evidence and selected native-resolution crops, along with the thermal record, JSON and metadata. The image encoding settings must preserve enough evidence for review; compression artifacts shall be evaluated before fine-defect research uses these images. Actual file sizes, write latency, capacity margin and retention behavior shall be measured. The nominal 15 GB estimate does not include model files and unrelated dock data outside the reserved allocation.

### **Dataset Development and Training Procedure**

Valinor has not supplied a labeled inspection dataset. The team shall collect its own dock-specific imagery and maintain a versioned dataset manifest. Generic anomaly datasets such as MVTec AD can support research, but shall not substitute for the actual drone and docking conditions [2][19]. Dataset access shall remain consistent with sponsor NDA and data-handling restrictions.

1. Establish the required component coverage map, camera IDs and calibration configuration using the prototype airframe.
2. Collect healthy dock sessions across realistic landing offsets, allowed lighting variation, camera viewpoints and operating conditions. Collect safe, controlled missing-component examples on a non-operating test fixture or aircraft and separately label unobservable/occluded regions. Do not damage or operate an unsafe aircraft to obtain samples.
3. Annotate the five visible classes in CVAT; associate each annotation or expected region with the named component ID through the dataset manifest. Export YOLO-format class IDs and normalized box coordinates [12]. Missing components are not annotated as present; explicit absence and occlusion ground truth shall be recorded separately for rule evaluation.
4. Split data by capture session before augmentation. The initial development allocation shall be 70% training, 15% validation and 15% test by session where practical, with additional independent test sessions collected to meet the conceptual minimum sample counts. Adjacent frames and augmented versions of the same image shall never be split across groups.
5. Train full YOLOv4 on a development computer using the five-class configuration. Use only appropriately licensed pretrained weights. Apply realistic augmentation to training data only; preserve held-out data and the aircraft orientation metadata. Tune input size, confidence, NMS and absence-rule thresholds using validation data.
6. Export the trained configuration, weights and class list. Build the compatible TensorRT FP16 engine on the Jetson, verify decoded detections against the reference implementation, and freeze the model and rule settings before final test evaluation.
7. Evaluate the frozen model on the independent test sessions. Record class precision, recall, mAP, false negatives, inspection-level false-PASS rate and resource measurements. Any tuning after final testing requires a new independent final evaluation set.

Initial class labels, input size, confidence and NMS settings shall be recorded in the model configuration. Training hyperparameters, random seeds, dataset version, software revision and final weights shall be retained with each candidate release. The baseline detector is not trained to classify cracks, chips or other damage until separate labeled evidence is available.

### **Detection Accuracy and False-PASS Analysis**

The component detector shall be evaluated using class-correct, one-to-one matches against labeled ground truth, with IoU of at least 0.50 as the initial evaluation match threshold. Intersection over Union is defined as:

$$
IoU=\frac{\mathrm{Area}(B_{pred}\cap B_{true})}{\mathrm{Area}(B_{pred}\cup B_{true})}
$$

For each class, precision and recall are calculated as:

$$
\mathrm{Precision}=\frac{TP}{TP+FP},\qquad \mathrm{Recall}=\frac{TP}{TP+FN}
$$

The team shall report per-class precision, recall, AP at IoU 0.50 and mAP@0.50 over the five classes. The required recall target is at least 90% for each class, not merely a pooled average. Per-position presence/absence rules shall also be evaluated separately from detection boxes. The adopted conceptual evaluation plan requires at least 139 independent held-out positive instances per required class, based on an approximate 95% interval of ±5 percentage points at 90% recall [1]. Session dependence and sparse conditions shall be documented; confidence intervals and additional sampling shall be used where appropriate.

For seeded-fault inspections, the false-PASS rate is:

$$
R_{FPASS}=\frac{N_{\mathrm{seeded\ fault\ inspections\ reported\ PASS}}}{N_{\mathrm{seeded\ fault\ inspections}}}
$$

For zero false-PASS outcomes in 59 independent trials, the exact one-sided 95% binomial upper bound is:

$$
p_{upper}=1-0.05^{1/59}\approx0.0495=4.95\%
$$

The baseline acceptance criterion is zero false PASS results in at least 59 independent held-out seeded-fault trials. The aggregate confidence bound does not establish a below-5% false-PASS rate for every fault category. Trials shall include mandatory-check faults such as validated missing components and controlled thermal abnormalities, and results shall be reported by category. Fault injection for disconnected cameras, stale authorization and storage errors shall be evaluated separately as reliability tests. Healthy-run PASS rate, WARN/UNVERIFIED frequency and false alarms shall also be reported to avoid accepting a system that simply refuses every inspection.

### **Construction and Integration Procedure**

The following procedure provides the proposed order for constructing the software subsystem. The team shall develop the inspection logic with recorded data and the mock dock before attaching it to the client's live control environment.

| Step | Implementation task | Required output before proceeding |
| ---: | --- | --- |
| 1 | Inventory Jetson module, carrier, installed JetPack/L4T, DeepStream, CUDA, TensorRT, storage and available resources. | Version and hardware inventory; no unauthorized OS changes |
| 2 | Create the version-controlled service structure, mock dock caller, configuration schemas and representative replay fixtures. | Local request/heartbeat/result tests using simulated inputs |
| 3 | Implement camera and thermal adapters with subsystem owners; define stable IDs and quality metadata. | Recorded native frames and calibrated thermal records available for replay |
| 4 | Implement OpenCV calibration/quality gates and the component ROI map. | Repeatable valid-frame and rejected-frame test cases |
| 5 | Annotate and train the five-class YOLOv4 model, then build the FP16 engine and parser. | Frozen labels/configuration and reference-vs-engine comparison |
| 6 | Implement position matching, absence rules and thermal fusion. | Unit tests for all decision paths and reason precedence |
| 7 | Implement JSON serialization, evidence storage, watchdog cancellation and release rollback. | Schema regression, full-disk, duplicate request and heartbeat-loss tests |
| 8 | Test on the installed Jetson alongside representative dock-control workload, then perform the held-out evaluation. | Timing, memory, temperature, controller interference and accuracy reports |
| 9 | Review results with the team and sponsor; integrate only through the approved adapter. | Signed-off integration evidence or controlled design revision |

### **Design Verification Matrix**

The following tests shall be performed before the subsystem is considered complete. Results are not yet available; the matrix defines the planned acceptance evidence.

| Test ID | Requirement | Procedure | Acceptance criterion |
| --- | --- | --- | --- |
| V-01 | ML-01, ML-06 | Inventory target runtime; build and compare FP16 model/parser outputs against reference detections. | Compatible pinned stack; no unsupported parser/engine behavior; final detection targets met |
| V-02 | ML-02, ML-03 | Replay four valid views, blurred/dark/obstructed images, stale buffers and disconnected-camera faults. | Correct IDs and metadata; invalid required evidence never produces PASS; at most one recapture per camera |
| V-03 | ML-04, ML-05 | Test ground-truth boxes, coordinate transforms, calibrated coverage and held-out sessions. | ≥90% recall per class; ≥139 independent positive instances per class; native-coordinate evidence; 5 px/mm verified by camera owner |
| V-04 | ML-07 | Inject calibrated healthy, +8 °C and +12 °C cases, independent confirmations and invalid ROI records. | Correct status at boundaries; ≥16 valid samples; two valid high readings required for confirmed thermal FAIL |
| V-05 | ML-08 | Exhaustively test fusion precedence, missing modalities, duplicate component IDs and contradictory findings. | Confirmed FAIL retained; missing mandatory evidence cannot produce PASS; 14 unique component IDs required |
| V-06 | ML-09, ML-10, ML-17 | Mock-dock timing, authorization withdrawal, missing/replayed heartbeat, stale/duplicate requests and timeout. | Ack ≤3 s; report ≤300 s; abort on authorization withdrawal or ≥2 s heartbeat loss; lights fail off; no release commands |
| V-07 | ML-11 | Compare results against conceptual JSON 1.0 fixture before and after a compatible model substitution. | Same required fields, types and units; version updates recorded |
| V-08 | ML-12 | Measure evidence sizes, simulate full disk, interrupted writes, retention and lost delivery acknowledgment. | Traceable committed result or explicit fault; 30-day retention within allocation; no false completed PASS |
| V-09 | ML-13, ML-14 | Run repeated inspections over ≥60 minutes with representative dock workload; measure CPU/GPU, RAM and temperature. | No crash or missed dock deadline; p95 controller-latency increase ≤10%; fits verified resource budget |
| V-10 | ML-15 | Conduct ≥59 independent held-out seeded-fault inspections and evaluate healthy runs. | Zero false PASS in minimum 59-trial acceptance set; confidence bound and category results reported |
| V-11 | ML-16 | Review access controls, malformed/unauthorized requests, dependency/dataset/weight licenses and public Git content. | Unauthorized requests rejected; protected data excluded; licensing register completed before handoff |
| V-12 | ML-18 | Confirm existing Jetson, development equipment and 64 GB writable allocation. | No mandatory additional ML purchase, or documented revised BOM if baseline fails |

<p align="center"><b>Table 8:</b> <i>Subsystem requirements and verification plan.</i></p>

### **Conclusion of Analysis**

The proposed ML pipeline satisfies the conceptual design at the architecture level by separating acquisition, quality assessment, component detection, calibrated thermal analysis, fusion and reporting. Reusing the Jetson minimizes hardware cost and decision-level fusion reduces the complexity of combining sensors with different resolutions. The selected model can be replaced without redesigning camera acquisition or the external result schema.

The major remaining implementation risks are the actual Jetson runtime compatibility and shared resource availability, the availability of representative labeled drone data, the calibrated component coverage and thermal reference, and the sponsor-side dock adapter. The design does not assume these items have been verified. The quantitative targets in the verification matrix must be demonstrated before the team can claim that the implemented subsystem meets its intended performance or reliability requirements.

## **References**

[1] F26 Team 6, *III) Midterm Design Doc — Conceptual Design: Integrated In-Dock Drone Inspection System*, November 20, 2026, particularly §§1.1–1.3, 2.4–2.5, 3.4–3.5, 4.5–4.8 and 6.1–6.4. Internal project document.

[2] L. Taylor, *Valinor Dispatch — Condensed Research and Priority Design Choices*, updated November 18, 2026. Internal project document.

[3] F26 Team 6, *Concise Camera Research — UVC Camera Integration*, 2026. Internal project document; final camera selection and sampling targets superseded by [1].

[4] F26 Team 6, *Controlled Lighting Integration*, 2026. Internal project document.

[5] F26 Team 6, *Thermal Subsystem Condensed Research*, October 22, 2026. Internal project document; final compute and mandatory thermal scope follow [1].

[6] NVIDIA, "Boost Edge AI Performance with the New NVIDIA Jetson Orin NX 16GB." [Online]. Available: https://developer.nvidia.com/blog/boost-edge-ai-performance-with-the-new-nvidia-jetson-orin-nx-16gb/

[7] NVIDIA, *DeepStream SDK 7.1 Documentation — Installation and Gst-nvinfer*. [Online]. Available: https://docs.nvidia.com/metropolis/deepstream/7.1/text/DS_Installation.html and https://docs.nvidia.com/metropolis/deepstream/7.1/text/DS_plugin_gst-nvinfer.html

[8] A. Bochkovskiy, C.-Y. Wang, and H.-Y. M. Liao, "YOLOv4: Optimal Speed and Accuracy of Object Detection," arXiv:2004.10934, 2020. [Online]. Available: https://arxiv.org/abs/2004.10934

[9] AlexeyAB and contributors, *Darknet YOLOv4 repository and license*. [Online]. Available: https://github.com/AlexeyAB/darknet and https://github.com/AlexeyAB/darknet/blob/master/LICENSE

[10] marcoslucianops and contributors, *DeepStream-Yolo — YOLO integration and custom model configuration*. [Online]. Available: https://github.com/marcoslucianops/DeepStream-Yolo and https://github.com/marcoslucianops/DeepStream-Yolo/blob/master/docs/customModels.md

[11] OpenCV, *Camera Calibration and 3D Reconstruction (calib3d)*. [Online]. Available: https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html

[12] CVAT, *YOLO Annotation Format*. [Online]. Available: https://docs.cvat.ai/docs/dataset_management/formats/format-yolo/

[13] Teledyne FLIR OEM, *Radiometry with Lepton*. [Online]. Available: https://oem.flir.com/learn/thermal-integration-made-easy/radiometry-with-lepton/

[14] International Electrotechnical Commission, *IEC 62443-4-1:2018 — Security for industrial automation and control systems — Part 4-1: Secure product development lifecycle requirements*. [Online]. Available: https://webstore.iec.ch/

[15] ISO/IEC/IEEE, *29148:2018 — Systems and software engineering — Life cycle processes — Requirements engineering*. [Online]. Available: https://www.iso.org/standard/72089.html

[16] IEEE, *IEEE 1012-2024 — Standard for System, Software, and Hardware Verification and Validation*. [Online]. Available: https://standards.ieee.org/ieee/1012/7324/

[17] K. Roth et al., "Towards Total Recall in Industrial Anomaly Detection," CVPR, 2022. [Online]. Available: https://arxiv.org/abs/2106.08265

[18] NVIDIA, *Jetson Linux Developer Guide — Tegrastats Utility*. [Online]. Available: https://docs.nvidia.com/jetson/archives/r36.4/DeveloperGuide/AT/JetsonLinuxDevelopmentTools/TegrastatsUtility.html

[19] MVTec, *MVTec Anomaly Detection Dataset*. [Online]. Available: https://www.mvtec.com/research-teaching/datasets/mvtec-ad

[20] Z. Zhang, S. Xia, Y. Cai, C. Yang, and S. Zeng, "A Soft-YoloV4 for High-Performance Head Detection and Counting," *Mathematics*, vol. 9, no. 23, art. 3096, 2021, Fig. 1. [Online]. Available: https://doi.org/10.3390/math9233096

[21] Waleed, *DRONE INSPECTION Dataset*, Roboflow Universe, July 2025. Dataset listed under CC BY 4.0. [Online]. Available: https://universe.roboflow.com/waleed-wauv0/drone-inspection-wnitp

[22] OpenAI, *ChatGPT (GPT-6)*, assisted in organizing the supplied research, drafting the detailed-design text, proposing software implementation settings, and constructing the flowcharts and verification matrix, December 3, 2026.
