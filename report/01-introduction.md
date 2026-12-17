# 1. Introduction

## 1.1 Problem

Biology teaching labs share a few expensive devices: centrifuges, PCR thermocyclers, biosafety cabinets, autoclaves and microscopes. Paper sign-up sheets and printed binders of Standard Operating Procedures (SOPs) cause overlapping reservations, outdated safety documents with no single current copy, and no record that a student read the **current** procedure before using a device. BioLab Portal replaces both: students book devices online, technicians publish versioned SOPs, and a booking is accepted only once the student has acknowledged the SOP version in force.

## 1.2 Users and scope

| User | Main actions |
|---|---|
| Student | Browse devices, read and acknowledge the active SOP, book and cancel slots |
| Lab technician | Manage devices and opening hours, publish SOP versions, view the whole schedule, cancel bookings with a reason |

The MVP covers the proposal's two workflows: **booking a slot** (overlaps rejected, SOP acknowledgement required) and **publishing and acknowledging versioned SOPs**. Third-party sign-in, notifications, payments and HTTPS for the web app are out of scope (only the optional bonus MCP endpoint uses HTTPS). All accounts, bookings and documents are synthetic.

## 1.3 Requirements

| ID | Functional requirement | Task | Verified by |
|---|---|---|---|
| FR-1 | Users sign in as *student* or *technician* | 2.7 | T1 |
| FR-2 | Students see each active device, its schedule, opening hours and their SOP status | 1.6 | page tests |
| FR-3 | A booking is in the future, on 15-minute steps, inside opening hours, within the device's maximum length, and overlaps no confirmed booking | 1.4 | rule and concurrency tests |
| FR-4 | A booking needs an acknowledgement of the device's **active** SOP version; a new version makes older acknowledgements stale for new bookings only | 1.5 | SOP-gate tests |
| FR-5 | Students list and cancel their upcoming bookings | 1.6 | page tests |
| FR-6 | Technicians upload new SOP versions; earlier versions stay retrievable | 3.7 | T4 |
| FR-7 | Students open the active SOP through a short-lived link | 3.6 | T4 |
| FR-8 | Technicians see all bookings by day or week and cancel with a reason the student sees | 1.7 | page tests |
| FR-9 | Technicians manage devices and weekly opening hours | 5.7 | T1 |

Non-functional requirements: the database is never reachable from the internet and no credentials are in code or Git; data survives container recreation and instance stop/start and can be restored from a snapshot; a fresh instance can be deployed from the README; costs stay within the Learner Lab credit.
