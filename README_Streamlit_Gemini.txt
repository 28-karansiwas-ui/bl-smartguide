# B+L SmartGuide — Gemini + Streamlit

## Included
- `streamlit_app.py` — Gemini-powered Streamlit website
- `bausch_lomb_chatbot_knowledge_base.xlsx` — supplied Excel workbook
- `requirements.txt` — Python dependencies
- `.streamlit/config.toml` — theme configuration
- `.gitignore` — excludes secrets and local files

## 1. Get a Gemini API key
1. Visit https://aistudio.google.com/
2. Create an API key.
3. The app defaults to `gemini-3.8-flash`. If that model is not enabled for your key or region, set `GEMINI_MODEL` to a model shown in your AI Studio/API model list.

Google's Gemini API free tier has model-specific quotas and rate limits. Free-tier prompts and responses may be used by Google to improve its products. Do not upload real customer prescriptions, identifiable health data or confidential information.

## 2. Run locally
Keep the Excel file in the same folder as `streamlit_app.py`.

```bash
pip install -r requirements.txt
```

PowerShell:
```powershell
$env:GEMINI_API_KEY="paste-your-key-here"
streamlit run streamlit_app.py
```

macOS/Linux:
```bash
export GEMINI_API_KEY="paste-your-key-here"
streamlit run streamlit_app.py
```

## 3. Deploy online for a shareable link
1. Create a GitHub repository.
2. Upload `streamlit_app.py`, `requirements.txt`, and `bausch_lomb_chatbot_knowledge_base.xlsx`.
3. Do NOT upload your API key or `.streamlit/secrets.toml`.
4. Go to https://share.streamlit.io/ and connect GitHub.
5. Choose the repository, branch `main`, and main file `streamlit_app.py`.
6. Open Advanced settings → Secrets and paste:

```toml
GEMINI_API_KEY = "paste-your-key-here"
GEMINI_MODEL = "gemini-3.8-flash"
```

7. Deploy. Streamlit Community Cloud will provide a `*.streamlit.app` shareable URL.

## 4. Store locator
- Enter a six-digit Indian PIN code, city or area.
- For PIN codes, the app attempts to resolve the post-office, district and state.
- It then opens Google Maps with a search for Bausch + Lomb optical stores in that area.
- The basic Maps search link does not require a Google Maps API key.
- This prototype does not scrape Google Maps or claim that a result is an authorised B+L retailer. Users should call the store to confirm products and authorisation.

To show Google Places results directly inside the app, add a Google Maps Platform Places API key as `GOOGLE_MAPS_API_KEY` in Streamlit Secrets and enable Places API (New). The app then lists matching business names, addresses, ratings (when supplied), phone numbers (when supplied) and Maps links. Google Maps Platform may require billing and usage charges. The zero-API-key Maps link remains available without this integration.

## 5. What the AI does
- Retrieves relevant product, FAQ and intent-routing rows from the uploaded workbook.
- Sends those retrieved rows and the customer question to Gemini.
- Gemini generates a fresh answer grounded in the retrieved workbook context.
- Relevant database products and their official links are displayed separately.
- Symptom and urgent-eye-problem prompts trigger safety guidance and suppress product suggestions.
- Prescription image upload accepts JPG/JPEG/PNG and provides an educational explanation of legible terminology only.

## 6. Database notes
The workbook's README explicitly describes it as prototype data, not official Bausch + Lomb data/API. The app preserves that qualification. The workbook also says direct product image URLs are not extracted/verified, so the app does not fabricate product images.

## 7. Safety / privacy
This is a student concept prototype, not a medical device. It does not diagnose, prescribe, choose lens parameters or confirm fit. Use fictional/sample prescription images only. Never put API keys in source code or a public GitHub repository.
