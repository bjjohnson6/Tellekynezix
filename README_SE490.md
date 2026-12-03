# SE 490 – Group 2: DJI Drone Aerial Avatar System

## Project Overview

This repository contains software development completed by Group 2 during the Fall 2026 semester for SE 490 at St. Cloud State University.

The project initially focused on extending the existing Tellekynezix application to support both the Tello and DJI Mini 2 drones. Following a change in project direction, development shifted toward GitHub ticket-based implementation.

The primary focus during Sprints 3–6 was Ticket #72: Standalone PC-to-Drone USB Bypass & Direct Telemetry Interface.

## Sprint Development Summary

| Sprint | Development |
| --- | --- |
| Sprint 1 | Development environment setup and drone selection interface. |
| Sprint 2 | Indoor/outdoor backend routing and DJI Mini 2 placeholder controls. |
| Sprint 3 | Transition to Ticket #72, subsystem setup, and USB communication investigation. |
| Sprint 4 | Asynchronous telemetry framing, CRC validation, and automated testing. |
| Sprint 5 | Physical USB device detection and endpoint enumeration. |
| Sprint 6 | USB read testing, diagnostic utility development, and automated testing. |

## Developed and Modified Files

| File | Description |
| --- | --- |
| ManualDroneControl.qml | Drone selection and manual control interface modifications. |
| GUI5.py | Backend routing for indoor and outdoor drone selection and placeholder commands. |
| drone_interface.py | Common drone interface and indoor/outdoor drone classes. |
| djimini2/dji_usb_telemetry.py | Asynchronous DUML frame buffering and validation. |
| djimini2/test_telemetry_framing.py | Automated telemetry framing and validation tests. |
| djimini2/check_usb_endpoints.py | USB device and endpoint enumeration utility. |
| djimini2/safe_bulk_in_test.py | Read-only USB Bulk IN testing utility. |

## Environment Setup

The project uses Python and a virtual environment.

Additional packages used during development include:

- PyUSB
- PySerial
- PySerial-Asyncio
- libusb-package
- Pytest

Refer to the original repository documentation for the main application dependencies and installation requirements.

## Running the Application

From the repository root, with the virtual environment activated and the required dependencies installed, run:

```bash
python GUI5.py
```

The manual drone control interface includes options for selecting the Tello or DJI Mini 2.

The DJI Mini 2 controls use placeholder routing and do not provide physical flight control.

## Automated Testing

From the repository root, run:

```bash
python -m pytest djimini2/test_telemetry_framing.py -v
```

### Test Results

All eight telemetry framing tests passed during final software verification on December 2, 2026.

The tests cover:

- CRC8 consistency.
- CRC16 consistency.
- CRC8 corruption rejection.
- CRC16 corruption rejection.
- Sliding buffer noise recovery.
- Frame fragmentation across chunks.
- Back-to-back frame processing.
- False magic byte recovery.

These automated tests do not require a physical drone.

Three additional USB diagnostic tests were successfully executed in the related dji-firmware-tools repository.

Combined automated test results: 11 out of 11 passed.

## Current Development Status

Completed software components include:

- Indoor and outdoor drone selection.
- Backend drone selection routing.
- DJI Mini 2 placeholder commands.
- Asynchronous telemetry framing.
- CRC validation and corrupted frame rejection.
- USB device detection and endpoint enumeration.
- USB diagnostic utilities and automated tests.

## Known Limitations

- Direct DJI Mini 2 telemetry communication has not been established.
- Physical DJI Mini 2 flight control is not implemented.
- Physical USB testing identified a mass-storage interface.
- An attempted Bulk IN read encountered a platform-related USB error.
- Additional physical testing is required.
- Ticket #72 remains in progress.

## Future Development – SE 491

- Complete physical USB interface diagnostics.
- Investigate compatible communication interfaces.
- Establish direct telemetry communication.
- Capture and validate actual DUML frames.
- Decode verified telemetry data.
- Integrate verified communication functionality with the main application.
- Continue development of the remaining assigned GitHub tickets.

## Related Repository

Additional USB diagnostic development and automated tests are maintained in the dji-firmware-tools repository.

https://github.com/bjjohnson6/dji-firmware-tools/tree/brittney/ticket72-usb-telemetry

## Original Project Repository

https://github.com/Avanznow/Tellekynezix

Original upstream licensing and copyright notices are retained.

## Project Team

- Brittney Johnson
- Kayden Denne-Brown
- Logan Blesi
- Simfany Steele

**Course:** SE 490 – Fall 2026

**Instructor:** Professor Omar Al-Azzam