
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

## Example
![Example result](screenshots/example.png)

## Evaluation
20 of 20 equations matched the expected LaTeX (ignoring formatting differences), using `gpt-6.3-astra`.

| Level | Description | Score |
|---|---|---|
| Easy | Fractions, powers, roots | 8/8 |
| Medium | Integrals, sums, matrices | 8/8 |
| Hard | Blurred, tilted, noisy | 4/4 |

Reproduce: `python eval/evaluate.py`

## Limitations
- Tested only on single typeset equations
- Handwriting is not formally measured; one informal test missed a term
- Processes one PDF page at a time
## Deployment
Hosted using Streamlit Community Cloud.
