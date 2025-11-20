# Fathom Transcript Exporter

An interactive, user-friendly tool for exporting **Fathom meeting transcripts** based on:

- Date range  
- Specific attendees  
- Optional “only these attendees” restrictions  
- Automatic individual transcript files  
- Optional combined transcript files  

Designed for **non-developers**. No coding experience required.

---

## 🚀 Features

### ✓ Interactive workflow  
The script guides you through every step — date selection, attendee filters, save location, and more.

### ✓ Fetches all transcripts automatically  
Uses Fathom’s External API to retrieve meetings and transcripts for your chosen date range.

### ✓ Attendee-based filtering  
- Displays all attendees across selected meetings  
- Sorts them from **least → most frequent**  
- Allows filtering by one or multiple attendee emails  
- Optional: restrict to *only* the attendees you specify

### ✓ Clean per-meeting transcript files  
Each transcript is saved as:

[Meeting Name] + [YYYY-MM-DD].txt

Includes:
- Meeting title  
- Date  
- Fathom meeting URL  
- Timestamped speaker-labeled transcript entries  

### ✓ Optional combined transcript output  
Generate a single file that merges all transcripts chronologically, separated by headers.

### ✓ Secure API key storage  
Your Fathom API key is stored in the **macOS Keychain**, not in plain text.

### ✓ Automatic configuration  
The script remembers your preferred output directory across runs.

---

## 📁 Project Structure

/your-folder/
setup_fathom_env.sh              # First-time setup script
fathom_transcript_exporter.py    # Main interactive tool
.venv/                           # Virtual environment (auto-created)
~/.fathom_transcript_exporter.json   # Config file (auto-created)

---

## 🔧 Installation (macOS)

### 1. Place both scripts in a folder  
Create a new folder, for example:

/Users/yourname/FathomTranscriptExporter/

Copy these into it:

- `setup_fathom_env.sh`
- `fathom_transcript_exporter.py`

### 2. Open Terminal and navigate to the folder

```bash
cd /Users/yourname/FathomTranscriptExporter/
```
(Tip: you can drag the folder into the Terminal window.)

3. Make the setup script executable
```bash
chmod +x setup_fathom_env.sh
```
4. Run the setup script
```bash
./setup_fathom_env.sh
```
This will:
	•	Create a .venv virtual environment
	•	Install the required Python packages:
	•	requests
	•	keyring

⸻

▶️ Running the Exporter

Each time you want to use the tool:

1. Activate the virtual environment
```bash
source .venv/bin/activate
```
2. Run the exporter script
```bash
python fathom_transcript_exporter.py
```

⸻

📝 What the Script Will Ask You

A. Your Fathom API key (first run only)

The script will:
	1.	Prompt you to enter your API key
	2.	Offer to store it in the macOS Keychain
	3.	Retrieve it automatically on future runs

B. Output directory (first run only)

You’ll be prompted to choose where exported transcripts should be saved.
Default:
```bash
./fathom_transcripts
```
C. Date range selection

You specify:

Start date (YYYY-MM-DD, optional)
End date   (YYYY-MM-DD, optional)

Blank = no limit.

D. Attendee filtering

The script will:
	1.	Show all attendees across the selected date range
	2.	Display them sorted by frequency
	3.	Ask:

Enter one or more attendee email addresses to filter by
(comma-separated, leave blank for no filter):

	4.	Then ask:

Exclude meetings that include attendees NOT in this list? [y/N]:

	•	N → allow extra attendees
	•	Y → restrict to only the attendees you listed

E. Transcript saving

All matching meetings are saved as:

[Meeting Name] + [YYYY-MM-DD].txt

If a name already exists, the script appends _1, _2, etc.

F. Optional combined transcript

At the end you’ll see:

Would you like to generate a single combined transcript file as well? [y/N]:

If yes:
	•	Meetings are sorted chronologically
	•	A header divides each section
	•	Everything is saved to one .txt file

⸻

🧹 Deactivating the Environment

When finished, run:

deactivate


⸻

❗ Troubleshooting

“Permission denied” when running the setup script

Run:
```bash
chmod +x setup_fathom_env.sh
```
“bad interpreter” or line ending problems

Run:
```bash
sed -i '' $'s/\r$//' setup_fathom_env.sh
```
macOS asking for Keychain access

This is normal — approve the prompt so the script can store/retrieve your API key.

Python not found

Install via Homebrew:
```bash
brew install python
```

⸻

🛠 Maintenance & Updates

To update:
	•	Replace the .py and .sh files with newer versions
	•	Keep .venv unless dependencies change (in which case re-run the setup script)

⸻

💡 Future improvement ideas

Possible upgrades:
	•	Markdown or CSV export
	•	Speaker-only transcript subsets
	•	Cron-friendly non-interactive mode
	•	Highlighting or tagging functionality
	•	Automatic meeting summaries
