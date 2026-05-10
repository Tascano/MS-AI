# Getting Started on Windows (no coding experience needed)

This guide walks you from a fresh Windows machine to running the Fee Benchmark
app, in plain English. You will not write any code. You will type a few things
into a terminal once during setup, and then double-click an icon every time
after that.

Total time: about 20 minutes the first time.

---

## What this app does (in one paragraph)

It opens the Flipkart seller portal in a normal Chrome window so you can log
in like you always do. While you click around the **Rate Card** pages, it
quietly records the fee data. Afterwards it turns those recordings into a
clean Excel/CSV file you can compare against Amazon and Meesho. **It never
sees or stores your password** — you type it into the real Flipkart login
page, not into this app.

What you need before you start:

- A Windows 10 or Windows 11 PC.
- An internet connection.
- A **Flipkart Seller account** (the one you log into at
  https://seller.flipkart.com). If you don't have one, sign up there first.
- The phone or email used for OTP on that account.

---

## Step 1 — Install Python (one time, ~5 minutes)

Python is the engine the app runs on. Skip this step if you already have
Python 3.11 or newer.

1. Open Microsoft Edge (or Chrome) and go to:
   **https://www.python.org/downloads/windows/**

2. Click the big yellow button **Download Python 3.12.x** (any 3.11 or newer
   is fine).

3. When the file finishes downloading, **double-click** it to start the
   installer.

4. **VERY IMPORTANT** — at the bottom of the first installer screen, **tick
   the box** that says **"Add python.exe to PATH"**. If you miss this, the
   app will not find Python later.

5. Click **Install Now**. Wait for it to finish, then click **Close**.

6. To verify the install worked:
   - Press the **Windows key**, type **`cmd`**, and press **Enter**. A black
     window (Command Prompt) opens.
   - Type exactly: `python --version` and press **Enter**.
   - You should see something like `Python 3.12.5`. If you see "not
     recognized", you missed the **Add to PATH** tick — uninstall Python from
     the Start menu and reinstall, this time with the box ticked.
   - Close the black window.

---

## Step 2 — Download this project (one time, ~2 minutes)

Pick **one** of the two ways below.

### Option A — easiest, no Git needed

1. Go to the project page on GitHub in your browser:
   `https://github.com/Tascano/MS-AI`
2. Switch to the branch **`claude/flipkart-fee-benchmarking-SukBi`** using
   the branch dropdown near the top-left.
3. Click the green **Code** button → **Download ZIP**.
4. Open the downloaded ZIP file. Drag the folder inside it to a place you'll
   remember, for example **`C:\fee-benchmark`**.
5. Open `C:\fee-benchmark` in File Explorer. You should see files like
   `setup.bat`, `run.bat`, `streamlit_app.py`, and a `src` folder.

### Option B — using Git (only if you already have Git)

```
git clone https://github.com/Tascano/MS-AI.git C:\fee-benchmark
cd C:\fee-benchmark
git checkout claude/flipkart-fee-benchmarking-SukBi
```

---

## Step 3 — One-time setup (~5 minutes)

In the project folder (e.g. `C:\fee-benchmark`):

1. **Double-click `setup.bat`**.
2. A black window opens and starts installing things. You'll see progress
   messages. This downloads:
   - All the Python libraries the app needs.
   - A copy of the Chromium browser (used to open Flipkart). This is the
     biggest download — about 150 MB.
3. When you see **"Setup complete!"** and "Press any key to continue", press
   any key. The window closes.

If it says **"Python is not installed or not on PATH"**, go back to **Step 1**
and reinstall Python with the **Add to PATH** box ticked.

If it stops with a network error, check your internet and double-click
`setup.bat` again — it picks up where it left off.

---

## Step 4 — Launch the app (every time)

1. **Double-click `run.bat`**.
2. A black window opens with messages — leave it open.
3. After a few seconds, your default web browser opens at
   `http://localhost:8501` showing the **Marketplace Fee Benchmark** app.
4. If the browser doesn't open by itself, manually open Chrome or Edge and
   type that address.

To stop the app, close the black window. To start it again later,
double-click `run.bat` again.

---

## Step 5 — Capture Flipkart rate cards

Inside the app, in the left sidebar:

1. Click **"1. Capture rate cards"**.
2. Leave the marketplace dropdown on **flipkart**.
3. Click the blue **"Open browser & start capture"** button.

A new **Chromium window** opens (it looks like Chrome). Inside that window:

4. The Flipkart seller login page loads. **Type your seller email/phone and
   password into the Flipkart page**, just like you normally would. Solve
   the OTP if Flipkart asks.

   *(This is the only place you ever type your password. The app cannot read
   it — Flipkart receives it directly.)*

5. Once you're logged in, navigate to the **Rate Card** page. Usually:
   - Look for **"Growth"** in the top menu → **"Rate Card"**, OR
   - Look for **"Rate Card"** in your left sidebar.
   - If you can't find it, search "rate card" in the portal's search box.

6. **Click through every category and sub-category** whose fees you want.
   Each click loads new fee data which the app silently records in the
   background. Be patient — take 30 seconds per category to let it load.

7. When you've covered everything you need, **close the Chromium window**
   (click the X in its corner). The app's data has been saved.

8. Back in the Streamlit app, the new run shows up in the table at the
   bottom of the page.

**Next time** you click *Open browser*, you stay logged in — Flipkart
remembers you, no OTP needed (until your session expires, usually a few
days/weeks).

---

## Step 6 — Turn captures into a clean table

1. In the sidebar, click **"2. Parse captures"**.
2. Marketplace = **flipkart**.
3. Pick the run you just captured (the most recent one is at the top).
4. Leave snapshot date as today.
5. Click **"Parse this run"**.

If it says **"Extracted N fee rows"** — great, you have data. Move to step 7.

If it says **"No fee rows extracted"** — Flipkart's rate-card page format
doesn't match the parser yet. This is normal on the very first run because
the format isn't publicly documented and may have changed. Send the contents
of `data/raw/flipkart/<run_id>/` (zip the folder) to whoever set this up so
the parser can be tightened. Until then, you can still see the raw captures.

---

## Step 7 — View and download the data

1. Sidebar → **"3. View & download data"**.
2. Pick the dataset (e.g. `flipkart_fees`).
3. Use the filters at the top to narrow down by category, fee type, etc.
4. Click any of the three download buttons:
   - **CSV** — for opening in Excel / Google Sheets.
   - **Excel** — pre-formatted with one sheet per fee type.
   - **Parquet** — for advanced analytics (you can ignore this).

---

## Step 8 — Compare with Amazon / Meesho (optional)

Repeat **Step 5** and **Step 6** for Amazon and Meesho:

- For Amazon, choose **amazon** in the marketplace dropdown. The browser
  will open at `sellercentral.amazon.in`. Log in with your Amazon Seller
  Central account.
- For Meesho, choose **meesho**. The browser opens at
  `supplier.meesho.com`. Log in with your supplier account.

> Note: parsers for Amazon and Meesho are placeholders right now. The
> capture step will work, but you'll need someone to add a parser for those
> portals before step 6 produces rows.

Once you have parsed datasets for two or more marketplaces:

1. Sidebar → **"4. Benchmark across marketplaces"**.
2. Tick the datasets you want to compare.
3. Choose a fee type (commission, shipping_forward, …).
4. The pivot table shows, for each (category, slab) combination, the fee
   each marketplace charges side by side.
5. Click **"Download comparison as CSV"** to save it.

---

## About logins — what to update where

You asked "where do I update login details". Short answer: **nowhere in this
app**. Long answer:

| What you might want to do | Where to do it |
|---|---|
| Log into Flipkart for the first time | In the Chromium window the app opens (Step 5). Type your password into the Flipkart page itself. |
| Switch to a different Flipkart account | Inside the Chromium window, click your profile → log out → log in with the other account. Then close and re-open. |
| Force a fresh login (e.g. session got weird) | Close the app. Delete the folder `.playwright\flipkart` inside the project folder. Next capture will require login + OTP again. |
| Stop the app from remembering you at all | Same as above — delete the `.playwright` folder periodically. |

The app stores **no** passwords, API keys, or tokens. The only thing it keeps
between runs is the Chromium browser's own cookie/session file inside
`.playwright\<marketplace>\` (gitignored, never uploaded anywhere).

---

## Common problems

**The black window flashes and disappears when I double-click setup.bat**
You're probably double-clicking the wrong file. Right-click `setup.bat` →
**Edit** to confirm it's the file you expect, then close that and double-click
it normally. If it still flashes, open Command Prompt manually, navigate to
the project folder with `cd C:\fee-benchmark`, and run `setup.bat` from there
— the error message will stay on screen.

**`run.bat` says "the project hasn't been set up yet"**
You skipped Step 3. Double-click `setup.bat` first.

**The Chromium window opens but Flipkart shows a "browser not supported" or
captcha loop**
Flipkart sometimes flags automated browsers. Wait a few minutes, then try
again. If it persists, capture during off-peak hours.

**I closed the Chromium window too early — did I lose my work?**
No. Every JSON the portal returned while it was open is saved. You can
parse what you have, then capture again to add more.

**Antivirus is blocking setup.bat**
Right-click → **Run as administrator**. If still blocked, your IT policy may
require an exception — show them this guide and the source code (everything
is open and readable in the project folder).

**Streamlit page is blank or won't load**
Wait 10 seconds — first load is slow. If still blank, refresh the browser.
If still blank, close the black `run.bat` window and double-click it again.

---

## Where things live on your computer

```
C:\fee-benchmark\
├── setup.bat                   ← run once
├── run.bat                     ← run every time
├── streamlit_app.py            ← the UI (don't edit)
├── .venv\                      ← Python and libraries (created by setup.bat)
├── .playwright\                ← saved logins (delete to log out)
├── data\
│   ├── raw\flipkart\<run_id>\  ← what was captured during step 5
│   └── processed\              ← clean CSV/Excel/Parquet from step 6
└── src\fee_benchmark\          ← the code (don't edit)
```

Anything under `data\processed\` is yours to copy, share, or open in Excel.
