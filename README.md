# ⚡ Base64 Studio

![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)
![CustomTkinter](https://img.shields.io/badge/GUI-CustomTkinter-success.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

**Base64 Studio** is a premium, high-performance desktop application built with Python and `customtkinter`. It allows you to seamlessly convert any file format into Base64 strings and decode Base64 data back into its original file format with **real live previews** and zero GUI lag.

---

## ✨ Features

### 🔒 File ➔ Base64 (Encoding)
* **Universal Format Support**: Convert images (`.png`, `.jpg`, `.webp`), PDFs, audio, video, documents, and archives into Base64.
* **Rich Metadata**: Automatically detects and displays file name, exact formatted file size (B, KB, MB, GB), and MIME type.
* **Data URI Scheme Header**: Option to prepend standard headers (e.g., `data:image/png;base64,...`) for flawless automated format detection across the web.
* **Instant Export**: One-click actions to copy output directly to your clipboard or save it as a `.b64` or `.txt` file.

### 🔓 Base64 ➔ File (Decoding & Preview)
* **Smart Auto-Sniffing**: Decodes Base64 data and auto-detects the original file type from Data URI headers or magic byte signatures (PNG, JPEG, GIF, PDF, ZIP, JSON, XML).
* **Real Live Previews**:
  * 🖼️ **Images**: View high-quality rendered image previews directly inside the application window using Pillow (`PIL`).
  * 📜 **Text / Code / JSON**: Read formatted text and code previews in a scrollable container.
  * 📦 **Binary Files**: Clean format badges indicating readiness for export.
* **Save Real Format**: Export the decoded binary stream straight back to disk with pre-populated, correct file extensions.

### ⚡ High-Performance Architecture
* **Zero UI Freezing**: All heavy file I/O, Base64 processing, and image thumbnail generation execute asynchronously on background threads.
* **Intelligent Truncation**: Strings exceeding 50 KB are cleanly truncated in the UI textboxes to keep rendering lightning fast, while the complete full string is securely preserved in memory for copying and saving.

---

## 🛠️ Installation & Setup

### Prerequisites
Make sure you have Python 3.8 or higher installed on your system.

### 1. Clone the Repository
```bash
git clone https://github.com/lakshitha1992/Base64-Studio.git
cd Base64-Studio
```

### 2. Create a Virtual Environment (Optional but recommended)
```bash
python -m venv venv
venv\Scripts\activate  # On Windows
# source venv/bin/activate  # On macOS/Linux
```

### 3. Install Dependencies
```bash
pip install customtkinter pillow
```

---

## 🚀 Usage

Launch the application using Python:

```bash
python main.py
```

### Workflow Guide
1. **To Encode a File**: Go to the **File ➔ Base64** tab, click **Browse File**, select your file, and copy or save the generated Base64 output.
2. **To Decode & Preview**: Go to the **Base64 ➔ File** tab, click **Paste** or **Load File**, then click **Decode & Show Preview**. Finally, click **Save Real Format File** to download the original file.

---

## 🤝 Contributing & Issues
Feel free to open issues or submit pull requests on the [GitHub Repository](https://github.com/lakshitha1992/Base64-Studio).

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
