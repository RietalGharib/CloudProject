# 1. Introduction

## 1.1 Problem

University biology teaching labs share a few expensive devices: centrifuges, PCR thermocyclers, biosafety cabinets, autoclaves and microscopes. Paper sign-up sheets and printed binders of Standard Operating Procedures (SOPs) cause three recurring problems: overlapping reservations with no real-time view of the schedule; outdated safety documents with no single current copy; and no record that a student read the **current** procedure before using a device.

BioLab Portal replaces the sheet and the binder. Students book devices online, technicians publish versioned SOPs, and a booking is accepted only once the student has acknowledged the exact SOP version in force.

## 1.2 Users and scope

| User | Main actions |
|---|---|
| Student | Browse devices, read and acknowledge the active SOP, book and cancel slots |
| Lab technician | Manage devices and opening hours, publish new SOP versions, view the whole schedule, cancel bookings with a reason |

The MVP covers the two workflows from our proposal: **booking a slot** (overlaps rejected, SOP acknowledgement required) and **publishing and acknowledging versioned SOPs** (earlier versions kept; earlier acknowledgements stop counting for new bookings). Third-party sign-in, notifications, payments and HTTPS are out of scope. All accounts, bookings and documents are synthetic.

## 1.3 Requirements

| ID | Functional requirement | Task | Verified by |
|---|---|---|---|
| FR-1 | Users sign in as *student* or *technician* | 2.7 | T1 |
| FR-2 | Students see each active device, its day schedule, opening hours and their SOP status | 1.6 | page tests |
| FR-3 | A booking is in the future, on 15-minute steps, inside opening hours, within the device's maximum length, and overlaps no confirmed booking | 1.4 | rule and concurrency tests |
| FR-4 | A booking needs an acknowledgement of the device's **active** SOP version. A new version makes older acknowledgements stale for new bookings; existing bookings stay valid. | 1.5 | SOP-gate tests |
| FR-5 | Students list and cancel their upcoming bookings | 1.6 | page tests |
| FR-6 | Technicians upload new SOP versions; earlier versions stay retrievable | 3.7 | T4 |
| FR-7 | Students open the active SOP through a short-lived link | 3.6 | T4 |
| FR-8 | Technicians see all bookings by day or week and cancel with a reason the student sees | 1.7 | page tests |
| FR-9 | Technicians manage devices and weekly opening hours | 5.7 | T1 |

Non-functional requirements: the database is never reachable from the internet and no credentials are stored in code or Git (security); data survives container recreation and instance stop/start, and can be restored from a snapshot (persistence and recovery); a fresh instance can be deployed from the README (reproducibility); and everything stays within the Learner Lab credit (cost).
