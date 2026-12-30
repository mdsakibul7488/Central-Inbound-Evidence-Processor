Central Inbound Evidence Processor

An automated local OCR processing tool built with Python that extracts Consignment IDs (CID) from ticket evidence videos, organizes the files into Google Drive, and logs the verified records directly into Google Sheets.

Key Features

• Automated Video OCR: Scans frames from evidence videos to accurately detect and extract Consignment IDs.
• Smart File Matching: Automatically matches video files with corresponding ticket records.
• Google Drive Integration: Uploads and organizes processed evidence videos into designated Google Drive folders.
• Automated Google Sheets Logging: Updates tracking sheets in real time with timestamps, matched IDs, and Drive file links.
• Configurable Setup: Uses a clean config.json file to manage paths, OCR parameters, and API credentials easily.

Tech Stack

• Language: Python 3.x
• OCR & Video Processing: OpenCV, Tesseract OCR / EasyOCR
• Cloud & Automation: Google Drive API, Google Sheets API
• Configuration: JSON

Project Structure

See Code
Diagram SVG Download

Setup & Installation


1. Clone the Repository

bash
git clone https://github.com/mdsakibul7488/Central-Inbound-Evidence-Processor.git
cd Central-Inbound-Evidence-Processor

2. Install Dependencies

bash
pip install -r requirements.txt

3. Configure Settings

Update config.json with your local input/output folder paths, Google Sheet ID, and Google Drive Folder ID, and place your Google Service Account credentials.json in the project root directory.

4. Run the Processor

bash
python main.py


Author

Md. Sakibul Islam
• GitHub: @mdsakibul7488
