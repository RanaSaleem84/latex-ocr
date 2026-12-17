
# EquationAI: LaTeX OCR

Turn equations in images or PDF pages into editable LaTeX.

**Live demo:** https://latex-ocr-jmdhf6ymwq7c54aocxw7ll.streamlit.app/

## Features
- Upload PNG, JPG or PDF (choose the page)
- Extract LaTeX with an OpenAI vision model
- Preview the rendered equation
- Download the result as a `.tex` file

## How it works
Image or PDF page → PNG → OpenAI Responses API → LaTeX → preview

## Run locally
1. `pip install -r requirements.txt`
2. Create `.streamlit/secrets.toml` containing `OPENAI_API_KEY = "your-key"`
3. `streamlit run app.py`

## Limitations
- Accuracy has not been measured yet
- Processes one PDF page at a time
## Deployment
Hosted using Streamlit Community Cloud.
