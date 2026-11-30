# repo-template

Starting point for new repositories under lightechstack.

## Contents

- `.gitignore`: secrets, Terraform state and variables, build output, Python and Node artifacts, editor folders.
- `.editorconfig`: UTF-8, LF line endings, trailing whitespace trimmed, final newline.
- `.gitleaks.toml`: gitleaks default rules.
- `.pre-commit-config.yaml`: runs gitleaks before every commit.
- `.github/workflows/secrets-scan.yml`: calls the shared gitleaks workflow in lightechstack/.github on push and pull request.
- `LICENSE`: MIT.
- `CLAUDE.md`: headings for repository notes for AI coding assistants. Fill them in for the new repository.
- `README.template.md`: README with headings only.

## Create a new repository

```sh
gh repo create lightechstack/NEW_REPO --template lightechstack/repo-template --private --clone
```

Then, inside the new repository:

```sh
mv README.template.md README.md
pre-commit install
```
