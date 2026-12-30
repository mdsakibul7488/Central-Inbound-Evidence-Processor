
CENTRAL INBOUND - TICKET EVIDENCE PROCESSOR
===========================================

STEP 4 LOCAL PROCESSOR

This version:
1. Selects a folder containing WhatsApp-downloaded videos.
2. Accepts Consignment IDs, one per line.
3. Scans the first 3.5 seconds of each video.
4. Uses local Tesseract OCR only.
5. Looks for Pathao-style 14-character IDs:
   2 letters + 6 digits + 6 alphanumeric characters.
6. Verifies a video only when exactly one OCR candidate exactly matches
   one unused ID from the supplied list.
7. Copies verified videos into the selected local Google Drive VERIFIED folder.
8. Creates a CSV result under ./results/.

NO WhatsApp API.
NO Pathao Panel API.
NO paid AI/OCR API.

REQUIREMENTS
------------
Windows
Python 3.12
FFmpeg in PATH
Tesseract in PATH

INSTALL
-------
Open CMD in this folder:

    python -m pip install -r requirements.txt

RUN
---
    python main.py

GOOGLE DRIVE
------------
Google Drive for Desktop must be installed and the target VERIFIED
folder must be available as a local Windows folder. In the app, click
Browse beside "VERIFIED folder" and select it.

IMPORTANT
---------
A REVIEW result is intentional. The processor does not guess a similar ID.
This protects against attaching the wrong parcel evidence.

The Google Sheet synchronization is added in the next step.
