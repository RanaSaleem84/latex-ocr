"""Run the app's OCR prompt on the test set and report a score.

Usage (from the project folder):  python eval/evaluate.py
"""
import ast
import base64
import csv
import io
import os
import re
from pathlib import Path

from openai import OpenAI
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / "eval" / "test_images"


def load_settings():
    """Read the key and model from the environment or Streamlit secrets."""
    secrets = {}
    path = ROOT / ".streamlit" / "secrets.toml"
    if path.exists():
        import tomllib  # Python 3.11+
        secrets = tomllib.loads(path.read_text(encoding="utf-8"))
    key = os.getenv("OPENAI_API_KEY") or secrets.get("OPENAI_API_KEY")
    model = (os.getenv("OPENAI_MODEL") or secrets.get("OPENAI_MODEL")
             or "gpt-6-luna")  # same default as app.py
    if not key:
        raise SystemExit("OPENAI_API_KEY not found.")
    return key, model


def load_prompt():
    """Take the prompt straight from app.py, so both always match."""
    tree = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if (isinstance(node, ast.Assign)
                and getattr(node.targets[0], "id", None) == "prompt"):
            return ast.literal_eval(node.value)
    raise SystemExit("No prompt found in app.py.")


def normalize(latex):
    """Ignore differences that do not change how the equation looks."""
    text = latex.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1].rsplit("```", 1)[0]
    text = text.replace(r"\operatorname", r"\mathrm")
    text = re.sub(r"\\(left|right|displaystyle)(?![a-zA-Z])", "", text)
    text = re.sub(r"\\[,;:!]", "", text)
    text = re.sub(r"\s+", "", text)
    text = re.sub(r"([_^])\{(\w)\}", r"\1\2", text)  # x^{2} -> x^2
    return text.rstrip(".,")


def extract(client, model, prompt, path):
    buffer = io.BytesIO()
    Image.open(path).convert("RGB").save(buffer, format="PNG")
    data = base64.b64encode(buffer.getvalue()).decode("utf-8")
    response = client.responses.create(
        model=model,
        input=[{"role": "user", "content": [
            {"type": "input_text", "text": prompt},
            {"type": "input_image",
             "image_url": "data:image/png;base64," + data,
             "detail": "high"},
        ]}],
    )
    return response.output_text.strip()


def main():
    key, model = load_settings()
    client, prompt = OpenAI(api_key=key), load_prompt()

    with open(TESTS / "answers.csv", newline="", encoding="utf-8") as f:
        tests = list(csv.DictReader(f))

    results, score = [], {}
    for test in tests:
        try:
            output = extract(client, model, prompt, TESTS / test["file"])
            status = ("match" if normalize(output) == normalize(test["latex"])
                      else "check")
        except Exception as error:
            output, status = str(error), "error"
        level = test["level"]
        matched, total = score.get(level, (0, 0))
        score[level] = (matched + (status == "match"), total + 1)
        print(test["file"], status)
        results.append({**test, "output": output, "status": status})

    with open(ROOT / "eval" / "results.csv", "w", newline="",
              encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    print(f"\nModel: {model}")
    for level, (matched, total) in score.items():
        print(f"{level}: {matched}/{total} automatic matches")
    print("Now review the 'check' rows in eval/results.csv by eye.")


if __name__ == "__main__":
    main()
