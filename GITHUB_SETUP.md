# Publish to SamuelGuerrier/AI-Tutor

Target: https://github.com/SamuelGuerrier/AI-Tutor.git

The source, five-page report, and completed manual evaluation are prepared.
Publishing requires authenticated Git access that can write to this repository.

## Publish through the GitHub website

Use the freshly extracted final package for this route. It contains the source,
report, evaluation, and tests, without your locally configured API key.

1. Open https://github.com/SamuelGuerrier/AI-Tutor while signed in to your account.
2. For an empty repository, choose "uploading an existing file" in Quick setup.
   For a repository with files, choose Add file, then Upload files.
3. In Finder, open the extracted AI-Tutor folder. Press Command-Shift-Period to
   show hidden files. Select its contents, including .gitignore, .env.example,
   and the .streamlit folder. Drag those contents into GitHub's upload area.
   The upload should put app.py at the repository root.
4. Enter "Build PyGuide tutor with recorded evaluation and report" as the commit
   message, then use GitHub's commit/propose control to finish the upload.
5. Confirm app.py, tutor, tests, docs/evaluation, and the report appear in the
   repository. If GitHub created a pull request, merge it after reviewing the files.

These instructions apply to the clean final package, not the running setup
folder on your Mac, which also contains your local .env and virtual environment.

## If you downloaded the prepared project ZIP

Extract it and open Terminal in the folder containing app.py, then run:

```bash
git init -b main
git add .
git status --short
```

Review the filenames listed. The .env file should not appear because it is
ignored. Confirm that .streamlit/config.toml and .env.example are included.

If Git asks for your identity, configure it for this repository only, using
your GitHub email address:

```bash
git config user.name "Samuel Guerrier"
git config user.email "YOUR_GITHUB_EMAIL"
```

Then:

```bash
git commit -m "Build introductory Python AI tutor"
git remote add origin https://github.com/SamuelGuerrier/AI-Tutor.git
git push -u origin main
```

Complete the GitHub authentication requested by your configured credential
manager. GitHub account passwords are not accepted for Git HTTPS pushes. If
you use GitHub CLI, `gh auth login` can configure the authentication. Do not put
an access token inside the remote URL or paste one in this chat.

## If you already cloned the repository on your Mac

Copy the prepared project files into that clone, including .gitignore,
.env.example, and .streamlit/config.toml. Do not copy a .git directory from a
different checkout. Then run git add, git status, git commit, and git push from
that clone. Its existing origin remote should already point to this repository.

## Final evidence

The completed manual pilot is already included in docs/evaluation, with the
original session export, request table, seven saved reviews, and measured summary.
The report is docs/AI_Tutor_Project_Report.docx. The optional batch runner's raw
evaluation/results folder remains ignored. Verify the repository is accessible
to the instructor and include its URL in your submission. Record the video using
DEMO_GUIDE.md and submit it as a separate file/link according to the course instructions.

Official GitHub guides:
- https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github
- https://docs.github.com/en/get-started/git-basics/about-remote-repositories
