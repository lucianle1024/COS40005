# API Key Setup Guide

This guide explains how to configure an API key for **Condition B (AI-only)** when running the COS40005 application locally with `run_dev.py`.

> **Note:** You do **not** need an API key for **Condition A** (human-only), **Condition C** (human + AI fixed-rule advice), local case archives, or the phishing demo.

## Security Rules

- **Never** put API keys in `.env`, `.env.example`, source code, or frontend environment variables.
- Always set the API key as an environment variable in the **same terminal session** where you run `python run_dev.py` from the repository root.

---

## Option 1: Google Gemini (Default)

1. Copy `src/backend/.env.example` to `src/backend/.env` and set:
   ```env
   SOC_CONDITION_B_PROVIDER=gemini
   SOC_CONDITION_B_MODEL=gemini-3.5-flash-lite
   ```

2. Ensure the Google GenAI SDK is installed in your backend virtual environment (from `src/backend`):
   ```bash
   python -m pip install -e ".[evaluation]" -c constraints.txt
   ```

3. Set `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) in your terminal and start the app from the repository root:

   **Linux / macOS (Bash/Zsh):**
   ```bash
   export GEMINI_API_KEY="your-gemini-api-key"
   python run_dev.py
   ```

   **Windows (PowerShell):**
   ```powershell
   $env:GEMINI_API_KEY="your-gemini-api-key"
   python run_dev.py
   ```

---

## Option 2: OpenRouter

1. Set `SOC_CONDITION_B_PROVIDER=openrouter` in `src/backend/.env` (or leave it unset if using the repository default).
2. Set `OPENROUTER_API_KEY` in your terminal and start the app from the repository root:

   **Linux / macOS (Bash/Zsh):**
   ```bash
   export OPENROUTER_API_KEY="your-openrouter-api-key"
   python run_dev.py
   ```

   **Windows (PowerShell):**
   ```powershell
   $env:OPENROUTER_API_KEY="your-openrouter-api-key"
   python run_dev.py
   ```

---

## Verifying Your Setup

1. Open the frontend at `http://127.0.0.1:5173`.
2. Select **Case 1** and choose **Run one-record Condition B smoke test** to verify the provider connection before running a full case.

---

## Unsetting an API Key

To clear the key from your current terminal session (or simply close the terminal):

- **Linux / macOS (Bash/Zsh):**
  ```bash
  unset OPENROUTER_API_KEY
  unset GEMINI_API_KEY
  ```
- **Windows (PowerShell):**
  ```powershell
  Remove-Item Env:OPENROUTER_API_KEY -ErrorAction SilentlyContinue
  Remove-Item Env:GEMINI_API_KEY -ErrorAction SilentlyContinue
  ```
