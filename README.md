# Interactive Network Rack Builder

A desktop PySide6 application for designing and documenting 19-inch server and network racks with procedurally rendered hardware faceplates.

## Features

- **Interactive Rack Canvas**: Drag and drop equipment from the library onto a 19-inch rack (4U–60U), reposition units with automatic collision checking, and toggle bottom-up or top-down U numbering.
- **Built-in Hardware Catalog**:
  - **MikroTik**: CCR2216, CCR2004, CRS518, CRS326, CRS510
  - **Switches**: UniFi Standard 16 PoE (USW-16-POE), 24-Port Gigabit, 48-Port PoE+, 10G/25G SFP+ Core (1U/2U)
  - **Routers & Firewalls**: UniFi Dream Machine Pro (UDM-Pro), Fortinet FortiGate 100F & 600F, Netgate 8300, Enterprise Router, NGFW (1U/2U)
  - **Voice & Telephony**: Grandstream UCM6300 IP PBX (PABX)
  - **Security & CCTV**: Dahua 2U NVR, Dahua 1.5U NVR
  - **Patch Panels & Cable Mgmt**: 24-Port Cat6, 48-Port Keystone, 12-Port Duplex LC ODF, 24-Port LC ODF, 1U Brush/Finger Cable Manager
  - **Servers & Storage**: Dell PowerEdge R360 & R760, HPE ProLiant DL380 & DL20, Synology 16-Bay RackStation NAS, generic 1U/2U servers & 4U storage array
  - **Power & Accessories**: 1U Horizontal PDU, 2U Rackmount UPS, 1U Vented Shelf, 1U/2U Blanking Panels
- **Custom Equipment**: Create reusable custom hardware templates with custom U-height, wattage, weight, depth, port count, color, and faceplate style.
- **Live Telemetry & Undo/Redo**: Tracks used/available U, total power (W), thermal output (BTU/hr), and total weight (kg/lbs), with full undo/redo history.
- **Save & Export**: Save/load rack layouts as JSON, export high-resolution PNG rack diagrams, and generate PDF spec sheets.

## Run from Source

Requires Python 3.10+.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Build Windows Executable

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller
.\.venv\Scripts\pyinstaller.exe --noconfirm --clean NetworkRackBuilder.spec
```

The standalone executable will be generated at `dist\NetworkRackBuilder.exe`.
