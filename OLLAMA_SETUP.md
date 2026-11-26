# INDUSIQ: Ollama local AI setup

## 1. Install Ollama

Install the Ollama desktop application from https://ollama.com/download.
Open Ollama and keep it running.

## 2. Download the vision model

In Windows Command Prompt or PowerShell, run:

```bash
ollama pull qwen3-vl:4b
```

Verify it is installed:

```bash
ollama list
```

You can test it interactively with:

```bash
ollama run qwen3-vl:4b
```

## 3. Install INDUSIQ Python dependencies

Activate your project's virtual environment, then run:

```bash
pip install -r requirements.txt
```

## 4. Configure the model

Copy `.env.example` to `.env` if you want to override the defaults.
The default configuration is:

```env
OLLAMA_HOST=http://127.0.0.1:11434
OLLAMA_MODEL=qwen3-vl:4b
```

Do not put an API key in this file. Ollama runs locally.

## 5. Start INDUSIQ

From the project folder:

```bash
streamlit run apppp.py
```

## 6. Optional connection test

With Ollama running and the model downloaded:

```bash
python -m tests.test_ollama
```

## Notes

- CSV, XLSX, JSON, XML and supported text sources continue to use the existing
  deterministic parsers first.
- Image uploads use Qwen3-VL to transcribe visible product/nameplate text.
  The existing pipeline then converts that text into product records.
- PDFs continue to use PyMuPDF text extraction. Scanned PDFs may need a later
  page-rendering + vision OCR enhancement; this integration does not silently
  claim that scanned PDF OCR is supported.
- The model runs on your computer. Speed and maximum image/document size depend
  on available RAM/VRAM and the model's context requirements.
- If Ollama is not running, INDUSIQ displays an actionable error. Existing
  deterministic processing remains available for supported structured inputs.
