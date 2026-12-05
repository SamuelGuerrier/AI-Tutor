# Start PyGuide on your Mac

This project implements the five required Python tutoring modules. A completed
manual evaluation and its measured results are included in docs/evaluation.
Publish the source and record your demonstration before submitting the project.

## 1. Create your API key

Open https://platform.openai.com/api-keys and sign in. Create a secret key named
AI Tutor. The Default project is sufficient for a personal class project. Choose
an expiration after your deadline. A small monthly hard limit, such as $5, can
limit spending for this key. Keep the generated key private.

If the API returns a quota/billing error, check your API account's available
credits and limits. The app cannot activate billing or grant model access.

Official setup references:
- https://help.openai.com/en/articles/4936850-where-do-i-find-my-openai-api-key
- https://help.openai.com/en/articles/9186755-managing-projects-in-the-api-platform

## 2. Open the project folder in Terminal

Download and unzip the project package if it has been supplied in this chat.
Open Terminal, type `cd ` (including the space), drag the extracted project
folder into Terminal, and press Return. The correct folder contains app.py.

Then run:

```bash
bash start_mac.sh
```

This creates a virtual environment, installs the project's dependencies, asks
for the API key using hidden input, and starts the tutor. When pasting the key,
no dots or characters appear. Paste once and press Return. The key stays in the
local .env file; it is excluded from Git.

Python 3.11 or newer is required. If your Mac needs Python, use the macOS
installer from https://www.python.org/downloads/macos/ and reopen Terminal.

## 3. Open the tutor

Visit http://localhost:8501 in your browser. The API status should say that the
key is configured. A successful tutoring response confirms model/account access.

Start in Auto mode and ask:

> Explain the difference between a for loop and a while loop.

The default model is gpt-6-luna. If your API account does not have access to that
model, change OPENAI_MODEL in .env to a supported text model with structured
outputs, and set its current input/output rates. Restart the app after changes.

## 4. Check each required function

Follow DEMO_GUIDE.md. It contains exact prompts for concept explanation,
annotated examples, syntax/logic debugging, exercise creation, and feedback on
both incorrect and correct answers. Keep the same session for an exercise and
its feedback, so the tutor knows what task it is evaluating.

## 5. Review the recorded evaluation and run additional checks

The completed pilot contains nine requests, seven accepted responses, and seven
saved author reviews. It includes the initial billing error and a hint-validation
failure, followed by a successful hint retry after the fix. Open docs/evaluation
to see the session export, requests.csv, reviews.csv, and summary.json. The report
uses this manual pilot. The saved ratings were entered with AI-assistant guidance;
they are not independent evidence of model accuracy or learning gains.

Open a second Terminal window in the project folder:

```bash
source .venv/bin/activate
python -m unittest discover -s tests -v
python evaluate.py --summarize docs/evaluation/reviews.csv
```

For additional evaluation, `python evaluate.py --live` makes up to 13 real API
requests. This batch is optional and was not used for the reported manual pilot.
Its results go to a new
evaluation/results/RUN folder. Read responses.json, then fill in the three
1-5 rating columns and notes in reviews.csv. Do not give scores to a response
you have not read. In the command below, replace RUN with the folder name:

```bash
python evaluate.py --summarize evaluation/results/RUN/reviews.csv
```

If you perform a new batch, describe it separately and use its actual results.
The final demo should use real API responses and show the recorded evaluation
evidence. DEMO_GUIDE.md includes the measured pilot numbers and suggested narration.

## 6. Put the project in your repository

Your repository is https://github.com/SamuelGuerrier/AI-Tutor. Follow GITHUB_SETUP.md.
The .env file and evaluation/results folder are intentionally ignored. Share
only reviewed, sanitized evaluation evidence and never upload your key.
