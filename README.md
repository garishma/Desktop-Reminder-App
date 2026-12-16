<div align="center">
 
<img src="assets/hello_120.png" alt="Desk buddy cat" width="110">
 
# Desktop Reminder App
 
**Desk Break Reminder: your little desk buddy that nudges you to drink water, stand up and rest your eyes.**
 
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?logo=windows&logoColor=white)
![Dependencies](https://img.shields.io/badge/Dependencies-none-34B85C)
![License](https://img.shields.io/badge/License-MIT-F5832B)
 
</div>
 
---
 
Long hours at a screen make it easy to forget the basics. This lightweight desktop app runs quietly beside your work and, on a schedule you choose, slides in a friendly notification with a cat mascot, so you take that sip of water, stretch or eye break.
 
## Screenshots
 
| Your reminders | Notifications |
|---|---|
| <img src="screenshots/main-light.png" alt="Main window" width="380"> | <img src="screenshots/notifications.png" alt="Reminder notifications" width="380"><br><br>Each notification has the cat in the pose for that break, your message, **Done** and **Snooze 5m** buttons, and a countdown bar before it closes by itself. Several reminders due at once stack neatly. |
 
| Add or edit a reminder | Dark mode |
|---|---|
| <img src="screenshots/add-reminder.png" alt="Add reminder dialog" width="380"> | <img src="screenshots/main-dark.png" alt="Dark theme" width="380"> |
 
## Features
 
- **Ready-made reminders:** Drink water (every 1 h), Stand up (every 2 h) and Eye break (every 20 min) are set up on first launch.
- **Unlimited custom reminders:** each has its own name, message, interval (hours and minutes), cat pose and colour.
- **Independent timers:** every reminder counts down on its own, with a live "next in …" timer on each row and a status line showing which one is next.
- **Friendly notifications:** they slide in at the lower right with a gently bobbing cat, auto-close after 15 seconds, and stack up to three at a time.
- **Snooze:** "not now" brings the reminder back in 5 minutes.
- **Quick controls:** switch any reminder **On** or off, **Test** its notification, **Edit** it, or delete it.
- **Gentle sound:** an optional Windows notification chime.
- **Auto-start:** optionally begin reminding as soon as the app opens.
- **Light and dark themes:** follows your Windows app theme automatically.
- **Windows 11 polish:** notifications get rounded corners.
- **Private and lightweight:** pure Python and Tkinter, no internet, no accounts, no third-party packages. Settings stay in a local JSON file.
 
### Cat poses
 
| <img src="assets/water_56.png" width="56"> | <img src="assets/stand_56.png" width="56"> | <img src="assets/eye_56.png" width="56"> | <img src="assets/hello_56.png" width="56"> |
|:---:|:---:|:---:|:---:|
| Water | Stretch | Eyes | Hello |
 
Colours: 🔵 Blue · 🟢 Green · 🟣 Purple · 🟠 Orange · 🩷 Pink
 
## Getting started
 
**Requirements:** Python 3.10 or newer. Tkinter is included with the standard Python installer for Windows.
 
```bash
git clone https://github.com/garishma/Desktop-Reminder-App.git
cd Desktop-Reminder-App
python main.py
```
 
No `pip install` is needed to run the app.
 
## How to use
 
1. **Review your reminders.** The three built-in reminders appear on first launch. Use **Edit** to change an interval or message, or **+ Add reminder** to create your own.
2. **Press Start Reminders.** Each enabled reminder starts counting down, and the status line shows the next one due.
3. **Keep the app open or minimised.** Closing the window stops the reminders.
4. **When a notification appears,** click **Done** when you've taken the break, or **Snooze 5m** to be reminded again shortly.
 
Tips:
- Use **Test** on any reminder to preview its notification without waiting.
- Turn a reminder **On** or off to pause it without losing its settings.
- Tick **Start reminding automatically when the app opens**, then add the app to Windows startup (below), and your reminders run every day with no clicks.
 
### Launch automatically with Windows
 
1. Press `Win + R`, type `shell:startup` and press Enter.
2. In that folder, create a shortcut with this target, adjusting the path to where you cloned the project:
   ```
   pythonw.exe "C:\path\to\Desktop-Reminder-App\main.py"
   ```
   `pythonw` starts the app without a console window.
 
## Settings file
 
Your reminders and options are saved automatically to `config.json` next to `main.py`. It's created on first run and kept out of Git, so your personal reminders stay on your machine. See [`config.example.json`](config.example.json) for the format:
 
```json
{
  "sound_enabled": true,
  "auto_start": false,
  "reminders": [
    { "id": "water01", "name": "Drink water", "message": "Time to drink some water.",
      "hours": 1, "minutes": 0, "pose": "water", "color": "Blue", "enabled": true }
  ]
}
```
 
| Field | Values |
|---|---|
| `hours`, `minutes` | Interval, from 1 minute up to 23 h 59 m |
| `pose` | `water`, `stand`, `eye`, `hello` |
| `color` | `Blue`, `Green`, `Purple`, `Orange`, `Pink` |
| `enabled` | `true` or `false` |
 
Invalid or missing values are repaired automatically when the file is loaded.
 
## Customising the cat
 
The artwork is drawn by `tools/generate_pet.py`. To change it, run:
 
```bash
pip install pillow        # only needed for regenerating the artwork
python tools/generate_pet.py
```
 
Or drop in your own transparent PNGs in `assets/`, named `<pose>_120.png`, `<pose>_84.png` and `<pose>_56.png` for each pose (`water`, `stand`, `eye`, `hello`). `icon.png` is the window icon.
 
Other constants at the top of `main.py` you can change: `SNOOZE_MINUTES` (default 5), `TOAST_LIFETIME_MS` (default 15000) and `MAX_TOAST_SLOTS` (default 3).
 
## Project structure
 
```text
Desktop-Reminder-App/
├── main.py                  # The app: main window, reminder dialog, notifications, timers
├── assets/                  # Cat artwork (3 sizes per pose) and the window icon
├── tools/
│   └── generate_pet.py      # Regenerates the cat artwork (needs Pillow)
├── screenshots/             # Images used in this README
├── config.example.json      # Example settings file
├── LICENSE
└── README.md
```
 
## Tech stack
 
Python 3 · Tkinter / ttk (interface) · `winsound` (chime) · Windows DWM API via `ctypes` (rounded corners) · JSON (settings)
 
## Roadmap ideas
 
- System tray icon, so reminders keep running when the window is closed
- Working-hours schedule, such as weekdays 9 to 6 only
- Daily break statistics
- Packaged `.exe` installer
 
## Author
 
Created and maintained by **Garishma**.
 
## License
 
Released under the [MIT License](LICENSE).
 