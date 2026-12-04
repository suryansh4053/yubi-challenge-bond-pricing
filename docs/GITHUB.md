# Publish the project to GitHub

These are commands for you to run. No repository has been created or pushed by the assistant. Use a new repository name for the first workflow. If you choose a public repository, every committed file, including the submission header, becomes publicly visible; a private repository needs explicit reviewer access.

Prepared for **Suryansh Kumar**, **VIT Bhopal University**. The intended repository is `suryansh4053/yubi-challenge-bond-pricing`, at `https://github.com/suryansh4053/yubi-challenge-bond-pricing` once it has been created.

## First upload from Windows PowerShell

1. Open PowerShell in the project directory. For the current workspace:

```powershell
Set-Location 'C:\Users\suryansh\Documents\Codex\2026-12-03\ch\outputs\yubi-challenge-bond-pricing'
```

2. Review SUBMISSION.md before the final commit. Your name, university, registration number 23BCE11409 and intended repository URL are filled in. Review the freeze-reference discussion in DEFENSE.md; the exact final checkout SHA is supplied externally to the coordinator.

3. Verify the project with the native runner or the Docker command in README.md:

```powershell
.\run-demo.cmd
```

4. Sign in to GitHub and configure HTTPS Git authentication. The GitHub CLI was already installed on this computer, but its existing login failed validation during the authoring session:

```powershell
gh auth login --hostname github.com --git-protocol https --web
gh auth setup-git
gh auth status
```

Confirm that `gh auth status` shows the account **suryansh4053**.

5. Create the local repository and first commit. Git user.name and user.email are already configured on this computer; inspect them and change them only if you want a different commit identity:

```powershell
git config --get user.name
git config --get user.email
git init -b main
git add .
git status --short
git commit -m "Build PrecisionBond pricing engine with tests and Docker support"
```

If Git reports a missing identity on another computer, use repository-local configuration after `git init`:

```powershell
git config user.name "Suryansh Kumar"
git config user.email "YOUR GITHUB COMMIT EMAIL OR NOREPLY ADDRESS"
```

Then repeat the commit command. Use an email you own; no invented identity is needed. `artifacts`, caches and `.env` files are excluded by .gitignore.

6. Create the requested remote repository and push the commit. This creates a **public** repository owned by **suryansh4053**. Use `--private` instead if reviewers will receive access:

```powershell
gh repo create suryansh4053/yubi-challenge-bond-pricing --public --source=. --remote=origin --push
git rev-parse HEAD
gh repo view --json url --jq .url
```

The final two commands print the exact commit SHA and repository URL to give the coordinator. `gh repo create --source --remote --push` creates the remote and pushes existing local commits, as documented in the [GitHub CLI manual](https://cli.github.com/manual/gh_repo_create).

## If you already created an empty GitHub repository

Use this instead of `gh repo create` after the local commit if you already created the requested repository:

```powershell
git remote add origin https://github.com/suryansh4053/yubi-challenge-bond-pricing.git
git push -u origin main
git rev-parse HEAD
```

When creating it on GitHub, leave README, license and .gitignore initialization unchecked so its history is empty. If `origin` already exists, inspect `git remote -v` before changing anything. Do not force-push over an existing repository just to solve a history mismatch.

## Later changes, before the deadline

```powershell
git add .
git diff --cached --stat
git commit -m "Update submission details"
git push
git rev-parse HEAD
```

After confirming that the repository is accessible, remove the publication-pending note from SUBMISSION.md and commit that documentation update before the deadline. Always report the SHA that actually contains the final version. Do not push post-deadline changes to the submitted branch. The packaged MANIFEST.sha256 is an integrity snapshot of the delivered files; your own source/document edits will intentionally change those hashes. It does not replace Git's commit identity.
