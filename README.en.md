<img src="docs/images/icon.png" alt="" width="72" align="right">

# Claude Motionreel Generator (CMG)

🇩🇪 [Deutsche Version](README.md)

**Your own studio for AI-made motion design videos, set up with a double-click.**

You describe the video you want in plain words. Claude turns that into an animation, checks the frames and saves the finished video as an MP4 file.

This package installs everything you need for that. You don't need any technical knowledge.

<sub>Like the project? A ⭐ on GitHub (top right) or a [coffee](https://buymeacoffee.com/normanschou) helps a lot – more under [Support the project](#support-the-project).</sub>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/studio-dunkel.png">
  <img src="docs/images/studio-hell.png" alt="Motion Studio: chat with Claude on the left, the finished video and preview frames on the right" width="100%">
</picture>

<sub>Motion Studio in the browser: your request and Claude's work steps on the left, the finished video on the right.</sub>

> **Note:** The installer, the studio interface and the example prompts are in German. Claude understands English just as well, so you can write all your requests in English.

---

## What you need

- A computer running **Windows 10/11**, **macOS** or **Linux** (Ubuntu, Debian, Fedora, Arch)
- An **internet connection** and about **3 GB of free disk space**
- A **Claude account with access to Claude Code**, for example Claude Pro or Max, **or** a **ChatGPT account with Codex access**, for example ChatGPT Plus or Pro
- About **15–30 minutes**. Most of it runs on its own.

---

## Installation

### Windows

1. At the top of this page, click the green **"Code"** button, then **"Download ZIP"**.
2. Open your Downloads folder. Right-click the ZIP file and choose **"Extract All"**.
3. Open the extracted folder and double-click **`Windows-Installation.bat`**.
4. If Windows shows a warning ("Windows protected your PC"), click **"More info"**, then **"Run anyway"**.
5. If Windows asks "Do you want to allow this app to make changes…", click **"Yes"**.

<details>
<summary>Alternative: one-line install (for advanced users)</summary>

Open **PowerShell** from the Start menu, paste this line and press Enter:

```powershell
irm https://raw.githubusercontent.com/normannormalmann/Claude-Motionreel-Generator-CMG/main/install.ps1 -OutFile "$env:TEMP\cmg.ps1"; powershell -ExecutionPolicy Bypass -File "$env:TEMP\cmg.ps1"
```
</details>

### Mac

1. Open the **Terminal** app: press `⌘ Cmd` + `Space`, type `Terminal` and press Enter.
2. Copy this line, paste it into Terminal (`⌘ Cmd` + `V`) and press Enter:

```bash
curl -fsSL https://raw.githubusercontent.com/normannormalmann/Claude-Motionreel-Generator-CMG/main/install.sh | bash
```

3. When asked for your **password**, type your Mac password and press Enter. **Nothing appears while you type.** That's normal.
4. If your Mac offers to install the "command line developer tools", click **"Install"**.
5. If your Mac asks whether "Terminal" may access your **Documents** folder, click **"Allow"**.

<details>
<summary>Alternative: double-click instead of Terminal</summary>

Download the ZIP file as described for Windows and double-click **`Mac-Installation.command`**.
If macOS says the file can't be opened, go to **System Settings → Privacy & Security**, scroll down and click **"Open Anyway"**.
</details>

### Linux

Open a terminal, paste this line and press Enter:

```bash
curl -fsSL https://raw.githubusercontent.com/normannormalmann/Claude-Motionreel-Generator-CMG/main/install.sh | bash
```

When asked for your password, type it and press Enter. Nothing appears while you type.

---

## Your first video

1. Double-click **"Motion Studio"** on your desktop. On a Mac you'll also find it in Finder under **Applications**. The studio opens in your browser.
2. The first time, click **"Sign in now"** and sign in with your Claude account.
3. Pick a template at the bottom, such as **"Showreel"**, or describe your video in your own words. Then click **"Send"**.
4. Claude plans, renders and checks the video. The left side shows what Claude is working on. First you always get a quick low-resolution **preview**. It appears on the right and plays right there.
5. To make changes, just keep writing, for example "Make the second scene slower".
6. Happy with the preview? Click **"Create final version"** on the right. Only then is the video rendered at full resolution.

<img src="docs/images/anmeldung.png" alt="Sign-in dialog in Motion Studio" width="640">

<sub>The first time, you sign in to Claude right inside the studio.</sub>

Drag your own music, logos or images into the **"Your files"** box on the right. **"New conversation"** starts a new project. Your videos are kept.

**Earlier conversations:** **"Conversations"** at the top lists all your earlier conversations. The search box looks through titles and every message, including the AI's answers. **"Open"** picks up exactly where you left off, with that conversation's history and videos.

<img src="docs/images/gespraeche.png" alt="Searching and reopening earlier conversations" width="640">

> **Good to know:** So you don't have to confirm every step, Claude may create files and run commands (for example to render) on its own in the studio. The studio can only be reached from your own computer, via the "Motion Studio" icon. Claude basically has the same permissions as you, so only give it files and web pages you trust. The same applies to ChatGPT (Codex): in the studio it runs without its own security sandbox, with web search and extensions turned off.

The template buttons are in German. Here's an English request you can paste instead:

```
Create a 15-second motion design showreel for a fictional design studio.
Format: 1920 × 1080 pixels, 30 fps. Style: editorial, precise, large typography,
cream background, black text and orange accents. Plan five scenes with different
motion ideas. No audio for now. Create a contact sheet, check the frames, and render
a 960 × 540 preview. We'll do the full-resolution version once I like the preview.
```

More example requests (in German) are in **`BEISPIEL-PROMPTS.md`** in your studio folder.

**Where is my studio folder?**

| System | Folder |
|---|---|
| Windows | **Documents** → `Claude-Motion-Studio` |
| Mac | **Documents** → `Claude-Motion-Studio` |
| Linux | **Documents** → `Claude-Motion-Studio` |

Inside you'll find:

- `exports`: your videos, with a subfolder for each conversation. The studio only shows the current conversation's videos on the right.
- `projekte`: the source files of the animations, also one folder per conversation
- `assets`: put your own music, logos or images here
- `BEISPIEL-PROMPTS.md`: more example requests
- `presets.json`: your own templates
- `CLAUDE.md`: the AI's working rules. They apply to both Claude and ChatGPT. You can edit them.

---

## Using ChatGPT instead of Claude

Under **"Model"** at the top right, you choose who builds your video:

| Choice | Service | Sign-in |
|---|---|---|
| Opus, Sonnet | Claude (Claude Code) | Claude account, e.g. Pro or Max |
| GPT-6.3-Astra, GPT-6.2-Sol | ChatGPT (via OpenAI Codex) | ChatGPT account, e.g. Plus or Pro |

<img src="docs/images/modell-auswahl.png" alt="Model selection with Claude (Opus, Sonnet) and ChatGPT (GPT-6.3-Astra, GPT-6.2-Sol)" width="420">

The first time you pick a GPT model, the studio asks you to sign in with ChatGPT. You don't need an API key. Usage counts against your ChatGPT plan's limits.

<img src="docs/images/anmeldung-chatgpt.png" alt="ChatGPT sign-in dialog in the Motion Studio" width="640">

You can also switch in the middle of a conversation. The new service doesn't know the conversation so far, though. Briefly tell it what you're working on, or start a **"New conversation"**.

---

## Explainer videos with a narrator voice

The studio can create explainer videos with narration and subtitles. Pick the template **"Explainer video"**, **"Explainer from material"** or **"Step-by-step guide"**.

1. The AI first shows you a **plan** with the complete narration text.
2. **"Approve plan"** starts the work. If something should change, just write it in the input field.
3. The AI generates the narration, times the visuals to the voice and saves a subtitle file (`.srt`) next to the video.

You choose the voice under **"Settings" → "Narrator voice"**:

| Service | Cost | Note |
|---|---|---|
| **Microsoft** (default) | free | No sign-in needed. Uses an unofficial route to Microsoft's speech service, which may change or disappear. |
| **Google Gemini** | Google bills usage through your account | Needs an API key from [Google AI Studio](https://aistudio.google.com/apikey). You enter it in the studio. |

> **Good to know:** The narration text is sent to the selected service. The Google key stays on your computer. The AI in the studio can use it, just as it works with your permissions otherwise.

In the same place you choose the **language** of the voice: German, English or "Same as the narration text" (default). Under **"Voice"** you pick a specific voice, and **"Play sample"** lets it speak a short sentence. With Google, the sample is billed through your key as well.

If you change a sentence, only that section is spoken again.

### Choose a style

Below the input field, **"Choose a style"** opens an overview of 38 styles, each with a small preview image: from flat design, Bauhaus and neon through comic, manga, watercolour and pixel art to whiteboard, blueprint and infographic. You can search and filter by kind. One click writes the style into your request; another style replaces it.

### Proposal pictures and characters

Before a new video is made, the AI draws 4–5 still pictures of the most important moment. If you chose a style, they are variations in that style; otherwise different styles. The pictures appear below its answer, each with a **“Choose option …”** button. Only after your choice does it build the film, exactly in that look. If a picture is almost right, just write what should change. To start without proposals, write “without proposals” or “start right away” in your request.

The AI draws characters by fixed rules: adult proportions, hands with fingers, light and shadow from one direction, varying line weight, details in hair and clothing. If your own characters or illustrations are in `assets`, it uses them instead of drawing new ones. That gives the best quality.

### Internet access

By default the AI gets no tools for the internet and is instructed not to fetch anything. Under **"Settings"** you can allow it to open links and search the web, for example to look at a website as a reference. The switch is not a technical barrier: the AI works with a console on your computer. Only open pages you trust: the AI reads foreign content there and works on your computer with your rights.

### Brands and projects

If you work for several companies or clients, create a brand for each one at the top under **“Brand”** with **“New brand …”**. Each brand has its own folder in the studio folder:

```
Marken/Cosona/
  Dateien/               logos, pictures, music and the brand profile
  Investment-Reel/       the finished videos of this project
    quellen/             the AI’s working files
```

“Your files”, the conversation list and the brand profile always show only what belongs to the chosen brand. Above the input field you give the **project** a name. An existing name continues that project; without a name the studio picks one with the date. Under **“General”** everything stays as before in `assets`, `exports` and `projekte`.

### Brand profile

To make every video match your brand, the AI can create a brand profile: a few colours with fixed roles (background, surface, text, accent). Ask it, for example: “Create a brand profile from my logo in assets.” It measures the colours, suggests the roles and checks that text stays readable. The profile is stored as `assets/marke.json` in the studio folder and then applies to all new videos. With internet access switched on, the AI can also read the colours from a web page.

### 3D

In **“Settings”** you can allow the AI to build real 3D scenes: three-dimensional objects, rotations, camera moves. For this the installer downloads the free library [three.js](https://threejs.org) (MIT licence) in a checked version. No graphics card is needed. 3D videos take longer to render: a 30-second video takes a few minutes, more at full resolution. 3D is off by default.

### Progress and feedback

While the AI works, a bar above the input field shows where it is: **Plan → Voice → Build → Check → Render**. During rendering you see how many frames are done.

If something should change at a certain moment, pause the video there and click **"Change here"**. The studio writes the moment into your request (e.g. "At 0:12 in intro_vorschau.mp4:"), and you only add what should be different. A click on a frame of the contact sheet below the video does the same.

The **timeline** below the video is even more precise: it shows the scenes of the video. A click on a scene jumps there and shows what is spoken in it and which texts are on screen. **"Change this scene"** or a click on a sentence or text puts exactly that spot into your request.

---

## Language

The studio is available in **German** and **English**. It follows your browser's language. You can change it in the studio under **"Settings" → "Language"**. The AI then answers in that language too.

---

## Updates

Once a day, the studio checks whether a new version is available. If there is one, an **"Update available"** button appears at the top. Click it to see what changes, then **"Update now"** installs the update:

- The update is blocked while a job is running, so no render is lost.
- The studio closes briefly, updates in the background and then reopens on its own in a new tab.
- Your videos, files, templates, conversations and your `CLAUDE.md` are kept.
- If the update fails, the studio starts with the previous version and shows where the log is.

Every new version is tested automatically on Windows, macOS and Linux first. For the check, the studio only downloads the file `versions.json` from GitHub; no data about you or your projects is sent. Claude Code keeps updating itself as usual.

> **Good to know:** the studio update doesn't update system programs such as FFmpeg, Python and Node.js. Your system keeps those up to date, for example via winget, Homebrew or your Linux package manager. On Linux the installer needs your password for them, so run it by hand now and then.

---

## Templates

Below the input field you'll find ready-made templates such as **"Showreel"**, **"Product film"**, **"Explainer video"**, **"Data story"** and **"Instagram Reel"**. You can also create your own:

- **Save:** write a request and click **"＋ Save as template"**.
- **Placeholders:** words in square brackets such as `[Product]` or `[Audience]` are asked for in a small form when you use the template.
- **Brand settings:** set the format (e.g. 9:16 for Reels), length, colors, fonts, logo and other notes. The studio automatically adds them to every request made with that template. Templates with brand settings show an orange dot.
- **Manage:** under **"Manage templates"** you can edit, copy, delete, export and import templates, for example to share them with your team.

<img src="docs/images/vorlage-bearbeiten.png" alt="Editing a template with placeholders and brand settings" width="640">

<img src="docs/images/vorlage-ausfuellen.png" alt="Using a template: filling in placeholders" width="640">

Your own templates are stored as `presets.json` in the studio folder, so they're included in your backups.

---

## What gets installed

| Program | What it's for |
|---|---|
| **Claude Code** | The AI that plans and builds your videos |
| **Codex** (optional) | Lets you use ChatGPT instead of Claude. Installed via Node.js. |
| **Motion Studio** | The browser interface you use to work with the AI |
| **Python** with Playwright, Pillow and NumPy | Drives the rendering of individual frames |
| **edge-tts** and **google-genai** (Python packages) | Narrator voice for explainer videos (Microsoft or Google) |
| **Chromium** (via Playwright) | An invisible browser that captures the animation frame by frame |
| **FFmpeg** | Combines the frames into an MP4 file |
| **three.js** | Library for 3D scenes (only used when you switch 3D on) |
| **Node.js** | Helper tool for Claude (optional) |
| **Git** (Windows only) | Needed by Claude Code on Windows |
| **Homebrew** (Mac only) | Package manager used to install Python and FFmpeg |

The Python environment is deliberately kept out of your Documents folder, in the hidden application data folder. That way it doesn't slow down OneDrive or iCloud sync.

Programs you already have are detected and not installed twice. You can safely run the installation again. It won't overwrite your own `CLAUDE.md`.

At the end, the installer renders a short test animation to confirm that everything works.

---

## Troubleshooting

| Problem | Solution |
|---|---|
| The installation stops with "FEHLER" (error) | Just run it again. If that doesn't help, send the file `cmg-install.log` from your temp folder to support. The error message shows its path. |
| The studio doesn't open | Wait a few seconds and double-click "Motion Studio" again. Restarting your computer also helps. |
| "Lost connection to the studio" | The studio shuts down a few minutes after you close its browser tab. Just start it again via "Motion Studio". |
| Windows: "winget ist nicht verfügbar" (winget not available) | Install **"App Installer"** from the Microsoft Store and run the installation again. |
| Windows: Python is not found | Install Python 3.13 from [python.org](https://www.python.org/downloads/), tick **"Add python.exe to PATH"**, then run the installation again. |
| The video shows blank or wrong frames | Ask Claude to check `window.seek()`, image and font loading, and the capture timing. |
| The video feels hectic | Ask Claude for fewer scenes, longer holds and calmer transitions. |
| Fedora: the self-test reports missing H.264 | Enable [RPM Fusion](https://rpmfusion.org/Configuration) and install `ffmpeg` from it. |
| "Codex was not found" | Run the installer again. It sets up Codex too. Codex needs Node.js. |
| ChatGPT reports a usage limit | Your ChatGPT plan has used up its Codex allowance. Wait until it resets, or switch to Claude at the top. |

---

## For advanced users

- **Different studio folder:** set the environment variable `CMG_STUDIO_DIR` before installing.
- **Install without prompts:** `CMG_NONINTERACTIVE=1`
- **Turn off the update check:** set the environment variable `CMG_NO_UPDATE_CHECK=1`.
- **Tested versions:** `versions.json` sets the studio version and the tested versions of Codex, Playwright, Pillow, NumPy, edge-tts and google-genai. A weekly GitHub workflow (**Versions-Check**) looks for new versions, tests them with the installer and then proposes them as a pull request. To let it create PRs, enable "Allow GitHub Actions to create and approve pull requests" under **Settings → Actions → General**; otherwise it opens an issue instead. If you change the studio, raise `cmg` in `versions.json`. Only then do installed studios offer the update.
- **Use Claude Code directly in a terminal:** run `studio-im-terminal.ps1` (Windows) or `studio-im-terminal.sh` (Mac/Linux) in the studio folder.
- **Studio app log:** `studio-app.log` in the app data folder (`%LOCALAPPDATA%\Claude-Motion-Studio` or `~/.local/share/claude-motion-studio`).
- Every change is tested automatically on Windows, macOS and Ubuntu. See the **Actions** tab for the current status.

---

## Support the project

I build the studio in my spare time and share it for free. If it saves you work, I'd appreciate your support:

- **Star on GitHub:** Click **⭐ Star** at the top right of this page. It's free, takes a second and helps others find the project.
- **Buy me a coffee:** You can buy me a coffee via [Buy Me a Coffee](https://buymeacoffee.com/normanschou). Every coffee keeps the project going.

You'll also find both links in the studio under **"Info"**. After your first finished video, the studio reminds you once – and never again.

<a href="https://buymeacoffee.com/normanschou"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="44"></a>

---

## Contact

Made by **Norman Schönherr**. Questions, ideas or feedback? Get in touch.

- Website: [normanschoenherr.de](https://normanschoenherr.de)
- Email: [hey@normanschoenherr.de](mailto:hey@normanschoenherr.de)
- Instagram: [@normanschonherr](https://www.instagram.com/normanschonherr/)

You'll also find these details in the studio under the **"Info"** button.

---

## Disclaimer

You use this project at your own risk. The software is provided as is, without warranty (see [License](LICENSE)).

- **Third-party software:** The installer downloads and installs software from other providers, including Claude Code, Python, Playwright with Chromium, FFmpeg, Node.js, Git and Homebrew. Their own licenses and terms apply. I take no responsibility for how they work, their security or their availability.
- **AI that acts on its own:** In the studio, Claude creates and changes files and runs commands on your computer on its own. AI results can be wrong or unexpected. Back up important data regularly and only give Claude files and web pages you trust.
- **Costs and account:** Claude requires your own account with a suitable plan or API billing. Any resulting costs and usage limits are your responsibility.
- **Data transfer:** Your requests, and the content the AI reads to fulfil them, are sent to Anthropic for processing, or to OpenAI if you choose a GPT model. The provider's privacy policy and terms of use apply. Don't process confidential data or other people's personal data without permission.
- **Rights to content:** You are responsible for holding the rights to any content you use, such as music, logos, images and fonts. The same applies to how you use the videos you create.
- **Not affiliated with Anthropic or OpenAI:** Claude and Claude Code are trademarks or products of Anthropic; ChatGPT and Codex are products of OpenAI. This project is independent and is not endorsed or reviewed by either company.

To the extent permitted by law, liability for damages arising from use is excluded. This does not affect liability for intent and gross negligence, for injury to life, body or health, or under mandatory statutory provisions such as product liability law.

---

## License

[MIT](LICENSE) © 2026 Norman Schönherr
