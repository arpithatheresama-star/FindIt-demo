# FindIt – Intelligent Lost & Found Dashboard

## Run in VS Code (Windows)
1. Extract the ZIP and open the `FindIt` folder in VS Code.
2. Open Terminal.
3. (Recommended) Create a virtual environment:
   `py -m venv .venv`
   `.venv\Scripts\activate`
4. Install packages:
   `pip install -r requirements.txt`
5. Start the application:
   `streamlit run app.py`

The SQLite database is created automatically on first launch.

## Demo administrator password
`FindItAdmin2026!`

For local testing only. Before deployment, set a private password in `.streamlit/secrets.toml`:
```toml
admin_password = "your-long-unique-password"
```
Never commit secrets, the database or real uploaded personal photos to a public GitHub repository.

## What is implemented
- CHRIST-inspired navy, blue, gold and ivory styling with Playfair Display and Lato.
- Lost reports for students, faculty, non-teaching staff and other campus personnel.
- Optional old photo for a lost item.
- Found reports with required photo and found location.
- Candidate matching by category, TF-IDF text similarity, location similarity and optional perceptual image hash.
- Campus location analytics, report lookup, and admin-mediated contact requests.
- Admin review of owner/finder details and status updates.

## Important prototype limitations
This is an academic prototype, not an approved university service. The My Reports ID lookup is not authentication. The admin password is basic prototype access. The match score is an indicative ranking, not a probability or proof of ownership. Perceptual image hashes may not reliably match different camera angles or significantly changed images. Campus location labels are not live GPS. Before using real data or deploying publicly, obtain university approval and implement institutional login, secure role-based access, protected file storage, HTTPS and a privacy/retention policy.


## Add your own CHRIST campus background photos
Put your own images in the `assets` folder using these exact filenames:
- `assets/campus_bg.jpg` — subtle background behind all pages.
- `assets/home_hero.jpg` — background image for the large homepage banner.

Use landscape images (recommended 1600 x 900). The application automatically adds readable overlays. If these files are absent, the original navy gradient is used.

## Readability update
The app now forces Streamlit to use a light theme, dark readable body text, navy headings, visible labels and white Plotly charts.

## Style & Appearance
Open **Style & Appearance** in the sidebar to switch between the coordinated palettes and tune the campus and homepage image overlays. Settings apply throughout the app for the current session.

