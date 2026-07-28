# AeroPoint Gesture-Driven Cursor Control System

## Team

| Name | Email | Role |
|------|-------|------|
| Preksha Sharda | psharda3@myseneca.ca | UI/UX & Documentation Developer |
| Kunal | k63@myseneca.ca | Backend & Gesture Recognition Developer |
| Aditi | aditi2@myseneca.ca | Testing & Integration Developer |
| Victoria Bukreev | vbukreev@myseneca.ca | Project Lead & System Integration Developer |

## Project Description

This repository contains the Capstone II implementation work for **AeroPoint**, a gesture-driven cursor control system designed to allow users to interact with a computer using hand gestures captured through a standard webcam.

AeroPoint uses computer vision and real-time hand tracking to translate hand movement into cursor actions such as movement, clicking, and scrolling. The system is designed with accessibility, usability, privacy, and maintainability in mind. The project builds on the Capstone I design phase and focuses on moving the system from a design specification into a functional, testable, and user-friendly prototype.

Within this repository, you will find project artifacts and implementation resources, including:

- Source code for the AeroPoint application
- Gesture recognition logic
- Hand-tracking and calibration modules
- Cursor control functionality
- Planned PySide6 graphical user interface components
- Project documentation
- Issues and development tasks
- Milestones for organizing Capstone II work
- Changelog updates
- Testing and validation materials

## Project Overview

AeroPoint is intended to support hands-free or reduced-contact computer interaction by using a webcam to detect hand landmarks and interpret gestures. The system relies on a modular architecture so that individual components can be developed, tested, and improved independently.

The major system components include:

- **Camera Stream Module** – captures webcam frames and handles visual display.
- **Hand Tracking Module** – uses MediaPipe to detect hand landmarks.
- **Gesture Recognition Module** – identifies gestures such as pinch, scroll, and finger-state actions.
- **Calibration Module** – maps the user’s hand movement range to screen coordinates.
- **Cursor Controller** – performs operating system cursor actions using PyAutoGUI.
- **Application Orchestration Module** – coordinates the full real-time processing loop.
- **User Interface Layer** – planned PySide6 interface for calibration, settings, and user feedback.

## Planned Capstone II Enhancements

During Capstone II, the project will focus on refining the prototype and improving the user experience. Planned enhancements include:

- Building a dedicated **PySide6 graphical user interface**
- Adding visual indicators for camera status, hand detection, and gesture recognition
- Improving the calibration workflow
- Refining cursor movement smoothing
- Stabilizing pinch-click detection
- Tuning two-finger scroll behavior
- Adding user-configurable settings for sensitivity and scrolling speed
- Improving system safety when hand tracking is lost
- Preparing the system for future gesture expansion

## Data Handling & Privacy

AeroPoint processes webcam video and hand-landmark data **locally and in-memory only**. No frame data, landmark coordinates, or calibration values are written to disk, logged, or transmitted over a network by default. The application has no server component and makes no network calls. This is treated as a contract: any future feature that adds persistence, telemetry, or network transmission must revisit this statement and the corresponding sections of [`docs/security-plan.md`](docs/security-plan.md) before merging.

## Technology Stack

The project is planned around the following technologies:

- **Python 3.12**
- **OpenCV** for camera access and frame processing
- **MediaPipe Hands** for hand landmark detection
- **PyAutoGUI** for cursor movement, clicking, and scrolling
- **PySide6** for the planned desktop user interface
- **Git/GitHub or Azure DevOps** for version control and project tracking
