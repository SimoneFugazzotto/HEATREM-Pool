# Working with Git on HEATREM

The current implementation is on `main`. The last Italian version is preserved
by the `italian-before-english` tag, with its complete Git history. The remote
is https://github.com/SimoneFugazzotto/HEATREM.git.

Open this folder or `HEATREM.code-workspace` in VS Code. Use `git status` and
`git diff` to review local changes before committing.

Historical sources stay in `archivio/`. Python environments, generated
results, caches and logs are excluded from version control (see `.gitignore`).
Run and verify the model as described in the [project README](../README.md).
Update the manual and the related tests in the same pull request as any change
to the numerical model ([Section 8.6](model/08-operation-and-verification.md#86-scientific-versioning)).
